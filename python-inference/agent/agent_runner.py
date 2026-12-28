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
    "전체적으로 긍정이면 POSITIVE, 전체적으로 부정이면 NEGATIVE를 선택하세요. "
    "MIXED는 긍정적인 점과 부정적인 점이 뚜렷하게 구분되어 함께 있을 때만 "
    "선택하세요(예: 향은 좋지만 지속력이 약함). "
    "뚜렷한 긍정이나 부정 평가 없이 사실만 적었거나, 보통이라고 평가했거나, "
    "판단을 미룬 리뷰이면 NEUTRAL을 선택하세요. "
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
