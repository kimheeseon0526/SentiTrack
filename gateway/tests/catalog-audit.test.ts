import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeCatalog } from '../scripts/audit-catalog.mjs';

test('coverage counts products once per tag, preserves zero combinations and distinguishes unknown traits', () => {
  const data = {
    taxonomy: { families: { WOODY: '우디', FLORAL: '플로럴', AQUATIC: '아쿠아틱' }, traits: { SWEET: '달콤한', SPICY: '스파이시한' } },
    products: [
      { slug: 'a', brand: 'A', name: 'One', concentration: 'EDP', families: ['WOODY', 'FLORAL'], traits: ['SWEET'], notes: ['rose'], sourceUrl: 'https://a.test/1' },
      { slug: 'b', brand: 'B', name: 'Two', concentration: 'EDP', families: ['WOODY'], traits: ['SPICY'], notes: ['wood', 'pepper'], sourceUrl: 'https://b.test/2' },
      { slug: 'c', brand: 'B', name: 'Three', concentration: 'EDP', families: ['FLORAL'], traits: [], notes: ['flower'], sourceUrl: 'https://b.test/3' },
    ],
  };
  const before = structuredClone(data);
  const result = analyzeCatalog(data);
  assert.deepEqual(result.families.map(f => f.count), [2, 2, 0]);
  assert.deepEqual(result.traits.map(t => t.count), [1, 1]);
  assert.deepEqual(result.pairs.map(p => p.count), [1, 1, 1, 0, 0, 0]);
  assert.deepEqual(result.noTraits, ['c']);
  assert.deepEqual(result.families[0].brands, ['A', 'B']);
  assert.equal(result.provenanceComplete, 0);
  assert.deepEqual(data, before);
});

test('identity duplicates normalize formatting but keep different concentrations separate', () => {
  const base = { brand: 'Brand', name: 'Perfume', concentration: 'EDP', families: [], traits: [], notes: [], sourceUrl: 'https://brand.test/product' };
  const result = analyzeCatalog({ taxonomy: { families: {}, traits: {} }, products: [
    { ...base, slug: 'one' },
    { ...base, slug: 'two', name: '  PERFUME  ', brand: 'brand' },
    { ...base, slug: 'three', concentration: 'EDT', sourceUrl: 'https://brand.test/edt' },
  ] });
  assert.deepEqual(result.duplicateIdentities, [['one', 'two']]);
  assert.deepEqual(result.duplicateSources, [['one', 'two']]);
});
