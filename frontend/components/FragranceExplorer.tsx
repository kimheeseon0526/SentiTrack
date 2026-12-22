"use client";

import { useState } from "react";
import { Product } from "@/lib/types";
import { filterFragrances } from "@/lib/fragranceFilter";
import ProductCard from "./ProductCard";

export default function FragranceExplorer({ products }: { products: Product[] }) {
  const [query, setQuery] = useState("");
  const [family, setFamily] = useState("");
  const [trait, setTrait] = useState("");
  const families = [...new Map(products.flatMap(p => p.profile?.families ?? []).map(f => [f.code, f])).values()];
  const traits = [...new Map(products.flatMap(p => p.profile?.traits ?? []).map(t => [t.code, t])).values()];
  const visible = filterFragrances(products, query, family, trait);
  function reset() { setQuery(""); setFamily(""); setTrait(""); }

  return (
    <section aria-labelledby="explorer-title">
      <header className="explorer-heading">
        <p className="fragrance-eyebrow">FIND YOUR SCENT</p>
        <h2 id="explorer-title">어떤 향이 끌리나요?</h2>
        <p>향 계열과 느낌으로 살펴보고, 직접 경험한 향을 기록해 보세요.</p>
      </header>
      <div className="explorer-filters">
        <label>이름·브랜드·노트 검색
          <input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="예: 장미, 우드 세이지, Diptyque" />
        </label>
        <label>향 계열
          <select value={family} onChange={e => setFamily(e.target.value)}>
            <option value="">모든 계열</option>
            {families.map(f => <option key={f.code} value={f.code}>{f.label}</option>)}
          </select>
        </label>
        <label>향의 특징
          <select value={trait} onChange={e => setTrait(e.target.value)}>
            <option value="">모든 특징</option>
            {traits.map(t => <option key={t.code} value={t.code}>{t.label}</option>)}
          </select>
        </label>
      </div>
      <div className="explorer-results">
        <p role="status">전체 {products.length}종 중 {visible.length}종</p>
        {(query || family || trait) && <button onClick={reset}>조건 초기화</button>}
      </div>
      <p className="explorer-disclosure">브랜드 공식 설명을 참고했습니다. 향 태그는 SentiTrack이 정리한 분류이며, 개인의 시향 경험과 다를 수 있어요.</p>
      {visible.length ? <div className="fragrance-grid">
        {visible.map(p => <ProductCard key={p.id} product={p} />)}
      </div> : <div className="explorer-empty">
        <p>이 조건에 맞는 향수가 아직 없어요.</p>
        <button onClick={reset}>전체 향수 보기</button>
      </div>}
    </section>
  );
}
