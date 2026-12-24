export interface PredictResult {
  label: string;
  koelectra_label: string;
  decision_source: string;
  agent_reasoning: string | null;
  input_truncated: boolean;
  score: number;
  model_version: string;
  latency_ms: number;
}

export interface ReviewData {
  id: number;
  product_id: number;
  user_id: number;
  review_text: string;
  sentiment_label: string;
  initial_label: string | null;
  decision_source: string | null;
  decision_reason: string | null;
  input_truncated: number | boolean | null;
  confidence_score: number | string;
  model_version: string;
  latency_ms: number | string;
  created_at?: string;
}

export function toReviewColumns(prediction: PredictResult) {
  return {
    sentiment_label: prediction.label,
    initial_label: prediction.koelectra_label,
    decision_source: prediction.decision_source,
    decision_reason: prediction.agent_reasoning,
    input_truncated: prediction.input_truncated,
    confidence_score: prediction.score,
    model_version: prediction.model_version,
    latency_ms: prediction.latency_ms,
  };
}

export function toReviewDto(row: ReviewData) {
  return {
    id: row.id,
    productId: row.product_id,
    userId: row.user_id,
    reviewText: row.review_text,
    sentimentLabel: row.sentiment_label,
    initialLabel: row.initial_label,
    decisionSource: row.decision_source,
    decisionReason: row.decision_reason,
    inputTruncated: row.input_truncated === null ? null : Boolean(row.input_truncated),
    confidenceScore: Number(row.confidence_score),
    modelVersion: row.model_version,
    latencyMs: Number(row.latency_ms),
    createdAt: row.created_at,
  };
}
