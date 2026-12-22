"""Active provider for the low-confidence re-analysis agent (Gemini-based).

The Anthropic-based implementation this replaced is preserved, fully functional and
tested, in agent.anthropic_agent_runner for future provider comparison experiments."""

from __future__ import annotations

import os
import time

from google import genai
from google.genai import types
from google.genai.errors import APIError

from .schema import AgentDecision, ReviewInput

MODEL_NAME = "gemini-2.5-flash"
MAX_OUTPUT_TOKENS = 1024
DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT_MS = 20_000
RETRY_BACKOFF_BASE_SECONDS = 2.0

SYSTEM_PROMPT = (
    "당신은 향수·화장품 리뷰의 감성을 다시 판정하는 전문가입니다. "
    "빠른 로컬 분류 모델(KoELECTRA)이 이 한국어 리뷰에 라벨을 붙였지만, "
    "확신도가 70% 기준보다 낮아 그 판정을 그대로 신뢰하지 않습니다. "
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


def _is_rate_limited(exc: Exception) -> bool:
    if getattr(exc, "code", None) == 429:
        return True
    status = getattr(exc, "status", None)
    if isinstance(status, str) and "RESOURCE_EXHAUSTED" in status.upper():
        return True
    return "429" in str(exc)


def _generate_with_retry(client: genai.Client, review: ReviewInput):
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=AgentDecision,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        temperature=0,
    )
    for attempt in range(DEFAULT_MAX_RETRIES + 1):
        try:
            return client.models.generate_content(
                model=MODEL_NAME,
                contents=_build_user_prompt(review),
                config=config,
            )
        except APIError as exc:
            if _is_rate_limited(exc) and attempt < DEFAULT_MAX_RETRIES:
                # Free-tier RPM limits make 429s the expected failure mode, not the
                # exceptional one -- back off and retry rather than giving up immediately.
                time.sleep(RETRY_BACKOFF_BASE_SECONDS * (2**attempt))
                continue
            return None
        except Exception:
            return None
    return None


def _parse_decision(response) -> AgentDecision | None:
    # The SDK itself validates response.text against response_schema and populates
    # .parsed only on success (silently leaving it None on any parse/validation
    # failure) -- no need to re-parse response.text ourselves.
    try:
        parsed = getattr(response, "parsed", None)
    except Exception:
        return None
    return parsed if isinstance(parsed, AgentDecision) else None


def run_agent(
    review: ReviewInput, client: genai.Client | None = None
) -> AgentDecision | None:
    """Re-classify a low-confidence review via the Gemini API.

    Returns None (never raises) whenever the agent path can't produce a trustworthy
    decision -- no API key configured, a network/API failure, retries exhausted, or a
    response that doesn't parse. Callers fall back to the existing KoELECTRA label.
    """
    if client is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=DEFAULT_TIMEOUT_MS),
        )

    response = _generate_with_retry(client, review)
    if response is None:
        return None

    return _parse_decision(response)
