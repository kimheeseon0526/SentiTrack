import Link from "next/link";
import { notFound } from "next/navigation";
import { ProductDetail } from "@/lib/types";
import { getScentGradient } from "@/lib/scentColor";
import ProductReviewSection from "@/components/ProductReviewSection";

async function getProductDetail(id: string): Promise<ProductDetail | null> {
  const gatewayUrl = process.env.GATEWAY_URL ?? "http://gateway:4000";

  try {
    const response = await fetch(`${gatewayUrl}/api/products/${id}`, { cache: "no-store" });
    if (!response.ok) return null;
    return response.json();
  } catch {
    return null;
  }
}

export default async function ProductDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const detail = await getProductDetail(id);

  if (!detail) {
    notFound();
  }

  const { product, reviews } = detail;
  const profile = product.profile;
  const scentGradient = getScentGradient(profile?.families[0]?.code ?? product.origin);

  return (
    <main style={{ maxWidth: "880px", margin: "0 auto", padding: "48px 24px" }}>
      <Link
        href="/"
        style={{
          color: "var(--color-text-secondary)",
          fontSize: "13px",
          textDecoration: "none",
          letterSpacing: "0.04em",
        }}
      >
        ← 목록으로
      </Link>

      <div
        className="fragrance-detail-grid"
        style={{
          gap: "40px",
          marginTop: "20px",
          alignItems: "start",
        }}
      >
        <div
          style={{
            aspectRatio: "4 / 5",
            background: scentGradient,
            display: "flex",
            alignItems: "flex-end",
            padding: "20px",
          }}
        >
          <span
            style={{
              color: "rgba(255,255,255,0.9)",
              fontSize: "12px",
              letterSpacing: "0.12em",
              textTransform: "uppercase",
            }}
          >
            {profile?.families.map(f => f.label).join(" · ") ?? product.origin}
          </span>
        </div>

        <header style={{ paddingTop: "8px" }}>
          <p className="fragrance-eyebrow">{profile?.brand ?? "기존 샘플 · 출처 미확인"}</p>
          <h1
            style={{
              fontSize: "26px",
              margin: 0,
              letterSpacing: "0.03em",
              textTransform: "uppercase",
              fontWeight: 700,
            }}
          >
            {profile?.nameKo ?? product.name}
          </h1>
          <p className="fragrance-english-name">{product.name}</p>
          {profile && <p className="fragrance-concentration">{profile.concentration}</p>}
          <p
            style={{
              color: "var(--color-text-secondary)",
              marginTop: "12px",
              fontSize: "14px",
              lineHeight: 1.6,
            }}
          >
            {product.description}
          </p>
          {profile ? <>
            <h2 className="fragrance-section-title">향의 특징</h2>
            <div className="fragrance-tags">
              {profile.traits.length ? profile.traits.map(t => <span key={t.code}>{t.label}</span>) : <p>확인된 특징 태그가 아직 없어요.</p>}
            </div>
            <h2 className="fragrance-section-title">공식 설명의 주요 노트</h2>
            <p className="fragrance-description">{profile.notes.join(" · ")}</p>
            <div className="fragrance-source">
              <a href={profile.sourceUrl} target="_blank" rel="noopener noreferrer">브랜드 공식 설명 보기 ↗</a>
              <p>출처 확인: {profile.sourceCheckedAt}</p>
              <p>향 계열과 특징은 공식 설명을 바탕으로 SentiTrack이 정리했습니다. 강도·지속력은 수치화하지 않습니다.</p>
              <details><summary>분류 근거</summary><p>{profile.classificationBasis}</p></details>
            </div>
          </> : <p className="fragrance-source">기존 리뷰 기록을 위한 샘플입니다. 실제 제품의 공식 출처는 확인되지 않았습니다.</p>}
        </header>
      </div>

      <div style={{ marginTop: "40px" }}>
        <ProductReviewSection productId={product.id} initialReviews={reviews ?? []} />
      </div>
    </main>
  );
}
