import { test } from 'node:test';
import assert from 'node:assert/strict';
import { catalog, validateCatalog, buildSeed } from '../scripts/catalog.mjs';
import { toProductDto } from '../src/productDto.ts';
import { filterFragrances } from '../../frontend/lib/fragranceFilter.ts';
import { splitMigration } from '../scripts/migrate-catalog.mjs';
import { readFileSync } from 'node:fs';

test('migration parser keeps stored procedure body together and splits seed safely', () => {
  const schema = splitMigration(readFileSync(new URL('../migrations/004_add_fragrance_catalog.sql', import.meta.url), 'utf8'));
  const procedures = schema.filter(s => s.startsWith('CREATE PROCEDURE'));
  assert.equal(procedures.length, 1);
  assert.match(procedures[0], /END IF;/);
  assert.ok(schema.some(s => s.startsWith('CALL migrate_fragrance_catalog')));
  assert.equal(splitMigration(buildSeed(catalog)).length, 33);
  assert.throws(() => splitMigration('SELECT 1'), /Unterminated/);
});

const products = catalog.products.map((p: any, index: number) => ({
  id: index + 11, name: p.name, origin: p.families[0], description: p.description,
  imageUrl: null, profile: { ...p, families: p.families.map((code: string) => ({ code, label: catalog.taxonomy.families[code] })), traits: p.traits.map((code: string) => ({ code, label: catalog.taxonomy.traits[code] })) },
}));

test('catalog has unique real products and supported provenance', () => {
  validateCatalog(catalog);
  const broken = structuredClone(catalog);
  broken.products[1].slug = broken.products[0].slug;
  assert.throws(() => validateCatalog(broken), /duplicate/);
  broken.products[1].slug = 'unique';
  broken.products[0].sourceUrl = 'https://example.com';
  assert.throws(() => validateCatalog(broken), /Unofficial/);
});
test('unknown tags and invented intensity cannot enter the catalog', () => {
  const broken = structuredClone(catalog);
  broken.products[0].traits.push('MADE_UP');
  assert.throws(() => validateCatalog(broken), /Unknown/);
  broken.products[0].traits.pop();
  broken.products[0].longevity = 5;
  assert.throws(() => validateCatalog(broken), /Unmeasured/);
});

test('editorial tags cannot be silently promoted to official classifications', () => {
  for (const method of [undefined, 'OFFICIAL']) {
    const broken = structuredClone(catalog);
    broken.products[0].classificationMethod = method;
    assert.throws(() => validateCatalog(broken), /Invalid classification method/);
  }
});
test('seed updates by stable key and never deletes reviews/products or assigns numeric IDs', () => {
  const sql = buildSeed(catalog);
  assert.equal((sql.match(/INSERT INTO sentitrack_products/g) ?? []).length, 30);
  assert.equal((sql.match(/ON DUPLICATE KEY UPDATE/g) ?? []).length, 30);
  assert.doesNotMatch(sql, /DELETE FROM|TRUNCATE|REPLACE INTO|UPDATE sentitrack_reviews|SET id\s*=/i);
});
test('DTO supports mysql JSON objects, serialized JSON and legacy rows, without prices', () => {
  const row = { id: 2, name: 'Legacy', origin: 'Floral', description: 'test', image_url: null, created_at: '2026-12-17', fragrance_profile: null };
  assert.equal(toProductDto(row).profile, null);
  assert.equal('priceWon' in toProductDto(row), false);
  const profile = products[0].profile;
  assert.deepEqual(toProductDto({ ...row, fragrance_profile: JSON.stringify(profile) }).profile, profile);
  assert.deepEqual(toProductDto({ ...row, fragrance_profile: profile }).profile, profile);
});
test('filters intersect family and trait rather than broadening the results', () => {
  const found = filterFragrances(products, '', 'WOODY', 'SMOKY');
  assert.ok(found.length >= 2);
  assert.ok(found.every(p => p.profile.families.some((f: any) => f.code === 'WOODY') && p.profile.traits.some((t: any) => t.code === 'SMOKY')));
  assert.equal(filterFragrances(products, '', 'AQUATIC', 'POWDERY').length, 0);
});
test('search covers Korean names, case-insensitive brands and notes; reset restores all', () => {
  assert.equal(filterFragrances(products, ' 우드 세이지 ', '', '').length, 1);
  assert.equal(filterFragrances(products, 'DIPTYQUE', '', '').length, 10);
  assert.ok(filterFragrances(products, '코리앤더', '', '').length > 1);
  assert.equal(filterFragrances(products, '', '', '').length, 30);
  assert.equal(filterFragrances(products, 'no-match-at-all', '', '').length, 0);
});
test('legacy rows never match an unverified feature', () => {
  const legacy = [{ id: 1, name: 'Legacy', origin: 'Woody', description: '', imageUrl: null }];
  assert.equal(filterFragrances(legacy, '', 'WOODY', '').length, 0);
});
