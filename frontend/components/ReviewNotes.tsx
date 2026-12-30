import { Review } from "@/lib/types";

const LOW_CONFIDENCE_THRESHOLD = 0.95;

function decisionNote(review: Review): string | null {
  if (review.decisionSource === "GEMINI") {
    const change =
      review.initialLabel === review.sentimentLabel
        ? `${review.sentimentLabel} 유지`
        : `${review.initialLabel}에서 ${review.sentimentLabel}(으)로 변경`;
    return `Gemini 재판정: ${change}. ${review.decisionReason ?? ""}`;
  }
  if (review.decisionSource === "KOELECTRA_FALLBACK") {
    return "⚠ Gemini 재판정에 실패해 KoELECTRA 결과를 표시합니다.";
  }
  if (Number(review.confidenceScore) < LOW_CONFIDENCE_THRESHOLD) {
    return "⚠ 분석 신뢰도가 낮습니다.";
  }
  return null;
}

export function AiNotice() {
  return (
    <p className="review-note" style={{ margin: "0 0 12px" }}>
      감성 라벨은 AI가 분석한 결과이며, 실제 의미와 다를 수 있습니다.
    </p>
  );
}

export default function ReviewNotes({ review }: { review: Review }) {
  const notes = [
    decisionNote(review),
    review.inputTruncated ? "⚠ 리뷰가 길어 KoELECTRA는 앞부분만 분석했습니다." : null,
  ];

  return notes.map((note) => note && <p key={note} className="review-note">{note}</p>);
}
