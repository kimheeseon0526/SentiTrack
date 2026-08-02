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
    "You are a sentiment re-classification specialist for a perfume/cosmetics review "
    "platform. A fast local classifier (KoELECTRA) already produced a label for this "
    "Korean-language review, but its confidence was below the 70% threshold, so its "
    "judgment is not trusted as-is. Read the review yourself and report your own "
    "classification. Use POSITIVE for reviews that are net positive, NEGATIVE for "
    "reviews that are net negative, and MIXED only when the review contains clearly "
    "separable positive and negative aspects (e.g. good scent but poor longevity). "
    "Give a short, concrete reason grounded in the review text."
)


def _build_user_prompt(review: ReviewInput) -> str:
    return (
        f"Review text:\n{review.text}\n\n"
        f"KoELECTRA prediction (untrusted, confidence below threshold): "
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
