"""Active provider for the low-confidence re-analysis agent (Gemini-based).

The Anthropic-based implementation this replaced is preserved, fully functional and
tested, in agent.anthropic_agent_runner for future provider comparison experiments."""

from __future__ import annotations

import logging
import os
import time

from google import genai
from google.genai import types

from .schema import AgentDecision, ReviewInput

MODEL_NAME = "gemini-3.5-flash-lite"
MAX_OUTPUT_TOKENS = 1024
# The user waits for this call while submitting a review, so only 503 is retried, once.
# The SDK's own retry_options would also repeat timeouts, doubling the longest wait.
TIMEOUT_MS = 10_000
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 1.0

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "당신은 향수·화장품 리뷰의 감성을 다시 판정하는 전문가입니다. "
    "빠른 로컬 분류 모델(KoELECTRA)이 이 한국어 리뷰에 라벨을 붙였지만, "
    "확신도가 기준보다 낮아 그 판정을 그대로 신뢰하지 않습니다. "
    "리뷰를 직접 읽고 스스로 판정하세요. "
    "아래 순서로 판정하고, 먼저 해당하는 단계에서 멈추세요.\n"
    "1. 좋다거나 나쁘다는 평가 없이 사실, 향의 특징, 사용 상황만 적었거나, "
    "보통이라고 했거나, 판단을 미뤘으면 NEUTRAL. "
    "좋은 특징처럼 보여도 작성자가 좋다고 표현하지 않았으면 추측하지 마세요.\n"
    "2. 작성자 본인의 최종 결론이 글에 직접 적혀 있으면 반대되는 내용이 함께 있어도 결론을 따라 "
    "POSITIVE 또는 NEGATIVE. 만족, 재구매, 추천, 후회뿐 아니라 "
    "본인에게 맞지 않는다는 말, 처음의 단점이 사라지고 만족했다는 말도 결론입니다. "
    "다른 사람의 의견보다 작성자의 의견을 따르세요"
    "(예: 병은 투박하지만 매일 손이 가요 → POSITIVE, "
    "가격은 저렴하지만 산 걸 후회해요 → NEGATIVE).\n"
    "단점이 크거나 뒤에 나온다는 이유로 결론을 추측하지 말고, 적힌 결론이 없으면 3번으로 넘어가세요.\n"
    "3. 결론 없이 장점과 단점이 모두 중요하게 나오면 MIXED"
    "(예: 향은 좋지만 지속력이 약함).\n"
    "4. 한쪽 평가만 있으면 그쪽을 따라 POSITIVE 또는 NEGATIVE.\n"
    "판정 이유는 리뷰 내용을 근거로 짧고 구체적으로 한국어로 작성하세요."
)


def _build_user_prompt(review: ReviewInput) -> str:
    return (
        f"리뷰 원문:\n{review.text}\n\n"
        f"KoELECTRA 판정(확신도가 기준 미만이므로 참고만 할 것): "
        f"{review.koelectra_label} ({review.koelectra_confidence:.2%})"
    )


def is_agent_configured() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def run_agent(
    review: ReviewInput, client: genai.Client | None = None
) -> AgentDecision | None:
    """Re-classify a low-confidence review via the Gemini API.

    Returns None (never raises) whenever the agent path can't produce a trustworthy
    decision -- no API key configured, a network/API failure, or a response that
    doesn't parse. Callers fall back to the existing KoELECTRA label.
    """
    if client is None and not is_agent_configured():
        return None

    for attempt in range(MAX_ATTEMPTS):
        try:
            if client is None:
                client = genai.Client(
                    api_key=os.environ["GEMINI_API_KEY"],
                    http_options=types.HttpOptions(timeout=TIMEOUT_MS),
                )
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=_build_user_prompt(review),
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=AgentDecision,
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                ),
            )
            # The SDK validates against response_schema and leaves .parsed as None on failure.
            if isinstance(response.parsed, AgentDecision):
                return response.parsed
            logger.warning("gemini call failed: type=UnparsableResponse")
            return None
        except Exception as exc:
            code = getattr(exc, "code", None)
            # Only the type and status code: exception messages can carry request details.
            logger.warning(
                "gemini call failed: type=%s code=%s attempt=%d",
                type(exc).__name__, code, attempt + 1,
            )
            if code != 503:
                return None
            if attempt + 1 < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
    return None
