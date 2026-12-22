import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { catalog, validateCatalog } from './catalog.mjs';

// This measures stored tags, not perfume properties or recommendation accuracy.
export function analyzeCatalog(data) {
  const products = data.products;
  const countTags = field => Object.entries(data.taxonomy[field]).map(([code, label]) => {
    const matches = products.filter(p => p[field].includes(code));
    return { code, label, count: matches.length, brands: [...new Set(matches.map(p => p.brand))].sort() };
  });
  const families = countTags('families');
  const traits = countTags('traits');
  const pairs = families.flatMap(f => traits.map(t => ({
    family: f.code, trait: t.code,
    count: products.filter(p => p.families.includes(f.code) && p.traits.includes(t.code)).length,
  })));
  const duplicatesBy = key => {
    const groups = new Map();
    for (const p of products) {
      const value = key(p);
      groups.set(value, [...(groups.get(value) ?? []), p.slug]);
    }
    return [...groups.values()].filter(group => group.length > 1);
  };
  const normalize = value => value.normalize('NFKC').trim().toLowerCase().replace(/\s+/g, ' ');
  return {
    total: products.length,
    brands: [...new Set(products.map(p => p.brand))].sort().map(brand => ({
      brand, count: products.filter(p => p.brand === brand).length,
    })),
    families, traits, pairs,
    noTraits: products.filter(p => p.traits.length === 0).map(p => p.slug),
    shortNotes: products.filter(p => p.notes.length === 1).map(p => p.slug),
    duplicateIdentities: duplicatesBy(p => JSON.stringify([p.brand, p.name, p.concentration].map(normalize))),
    duplicateSources: duplicatesBy(p => p.sourceUrl),
    provenanceComplete: products.filter(p => p.sourceUrl && p.sourceCheckedAt && p.classificationBasis?.trim()
      && p.classificationMethod === 'EDITORIAL_FROM_OFFICIAL').length,
    unknownLongevity: products.filter(p => p.longevity === null).length,
    unknownSillage: products.filter(p => p.sillage === null).length,
  };
}

export function renderAudit(data) {
  const a = analyzeCatalog(data);
  const lines = [
    '# 카탈로그 분포 자동 점검', '',
    '생성: `node gateway/scripts/audit-catalog.mjs --write`. 원본: `gateway/catalog/fragrances.json`.', '',
    '저장된 태그의 분포다. 공식 페이지의 현재 내용·태그의 의미적 정확성·실제 추천 만족도는 이 검사로 검증하지 않는다.', '',
    `- 제품: ${a.total}종`,
    `- 출처 URL·확인일·편집 근거·분류 방식 기록: ${a.provenanceComplete}/${a.total}`,
    `- 동일 브랜드+제품명+농도 중복 그룹: ${a.duplicateIdentities.length}`,
    `- 동일 출처 URL 중복 그룹: ${a.duplicateSources.length}`,
    `- 특징 태그 미부여: ${a.noTraits.length}종 (특징이 없다는 뜻이 아님)`,
    `- 주요 노트 1개만 기록: ${a.shortNotes.length}종 (누락 확정이 아닌 재검토 대상)`,
    `- 지속력 미상: ${a.unknownLongevity}종 / 발향 미상: ${a.unknownSillage}종`, '',
    '## 브랜드', '', '| 브랜드 | 제품 수 |', '| --- | ---: |',
    ...a.brands.map(b => `| ${b.brand} | ${b.count} |`), '',
  ];
  for (const [title, rows] of [['계열', a.families], ['특징', a.traits]]) {
    lines.push(`## ${title}`, '', '| 코드 | 표시명 | 제품 수 | 브랜드 수 |', '| --- | --- | ---: | ---: |',
      ...rows.map(r => `| ${r.code} | ${r.label} | ${r.count} | ${r.brands.length} |`), '');
  }
  lines.push('복수 태그를 허용하므로 각 열의 제품 수 합계는 전체 제품 수와 다를 수 있다.', '',
    '## 계열 AND 특징 교차 후보 수', '',
    `| 계열 | ${a.traits.map(t => t.label).join(' | ')} |`,
    `| --- | ${a.traits.map(() => '---:').join(' | ')} |`,
    ...a.families.map(f => `| ${f.label} | ${a.traits.map(t => a.pairs.find(p => p.family === f.code && p.trait === t.code).count).join(' | ')} |`), '',
    `총 ${a.pairs.length}개 조합 중 0종인 조합 ${a.pairs.filter(p => p.count === 0).length}개, 1종인 조합 ${a.pairs.filter(p => p.count === 1).length}개.`, '',
    '0은 이 카탈로그에서 두 태그가 함께 기록된 제품이 없다는 뜻이다. 현실에서 해당 조합의 향수가 없다는 뜻은 아니다.', '',
    '## 특징 태그 미부여 제품', '', ...a.noTraits.map(slug => `- ${slug}`), '',
    '## 주요 노트 1개 기록 제품', '', ...a.shortNotes.map(slug => `- ${slug}`), '',
    '## 중복 후보', '',
    ...a.duplicateIdentities.map(group => `- 동일 제품 후보: ${group.join(', ')}`),
    ...a.duplicateSources.map(group => `- 동일 URL: ${group.join(', ')}`),
    ...(a.duplicateIdentities.length || a.duplicateSources.length ? [] : ['해당 없음. 다른 표기·URL로 기록된 동일 제품까지 탐지하는 것은 아니다.']), '',
  );
  return lines.join('\n');
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  validateCatalog(catalog);
  const report = renderAudit(catalog);
  const target = new URL('../../docs/FRAGRANCE_COVERAGE.md', import.meta.url);
  if (process.argv.includes('--write')) {
    writeFileSync(target, report, 'utf8');
    console.log('Wrote docs/FRAGRANCE_COVERAGE.md');
  } else if (process.argv.includes('--check')) {
    if (readFileSync(target, 'utf8') !== report) throw new Error('Coverage report is stale; run with --write');
    console.log('Coverage report matches catalog.');
  } else console.log(report);
}
