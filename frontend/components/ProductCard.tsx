import Link from "next/link";
import { Product } from "@/lib/types";
import { getScentGradient } from "@/lib/scentColor";

export default function ProductCard({ product }: { product: Product }) {
  const profile = product.profile;
  return (
    <Link href={`/products/${product.id}`} className="fragrance-card">
      <div className="fragrance-card-swatch" style={{ background: getScentGradient(profile?.families[0]?.code ?? product.origin) }}>
        <span>{profile?.families.map(f => f.label).join(" · ") ?? product.origin}</span>
      </div>
      <div className="fragrance-card-body">
        <p className="fragrance-eyebrow">{profile?.brand ?? "기존 샘플 · 출처 미확인"}</p>
        <h3>{profile?.nameKo ?? product.name}</h3>
        <p className="fragrance-english-name">{product.name}</p>
        {profile && <p className="fragrance-concentration">{profile.concentration}</p>}
        <p className="fragrance-description">{product.description}</p>
        {profile && <>
          <div className="fragrance-tags" aria-label="향의 특징">
            {profile.traits.map(t => <span key={t.code}>{t.label}</span>)}
          </div>
          <p className="fragrance-notes"><span>주요 노트</span>{profile.notes.slice(0, 3).join(" · ")}</p>
        </>}
        <span className="fragrance-card-link">향 알아보기 <span aria-hidden="true">↗</span></span>
      </div>
    </Link>
  );
}
