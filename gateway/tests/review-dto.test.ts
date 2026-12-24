import { test } from 'node:test';
import assert from 'node:assert/strict';
import { toReviewColumns, toReviewDto } from '../src/reviewDto.ts';

const base = { id: 1, product_id: 2, user_id: 3, review_text: '향은 좋은데 지속력이 별로예요.' };

test('Gemini decision survives inference response to screen data', () => {
  const columns = toReviewColumns({
    label: 'NEUTRAL', koelectra_label: 'NEGATIVE', decision_source: 'GEMINI',
    agent_reasoning: '사실만 적은 리뷰', input_truncated: true,
    score: 0.55, model_version: 'koelectra', latency_ms: 12.5,
  });
  const dto = toReviewDto({ ...base, ...columns });
  assert.equal(dto.sentimentLabel, 'NEUTRAL');
  assert.equal(dto.initialLabel, 'NEGATIVE');
  assert.equal(dto.decisionSource, 'GEMINI');
  assert.equal(dto.decisionReason, '사실만 적은 리뷰');
  assert.equal(dto.inputTruncated, true);
  assert.equal(dto.confidenceScore, 0.55);
});

test('reviews saved before migration 006 stay unknown instead of guessed', () => {
  const dto = toReviewDto({
    ...base, sentiment_label: 'POSITIVE', initial_label: null, decision_source: null,
    decision_reason: null, input_truncated: null,
    confidence_score: '0.9000', model_version: 'koelectra', latency_ms: '10.00',
  });
  assert.equal(dto.decisionSource, null);
  assert.equal(dto.inputTruncated, null);
  assert.equal(toReviewDto({ ...base, ...dto, sentiment_label: 'POSITIVE', initial_label: null,
    decision_source: null, decision_reason: null, input_truncated: 0,
    confidence_score: 1, model_version: 'm', latency_ms: 1 }).inputTruncated, false);
});
