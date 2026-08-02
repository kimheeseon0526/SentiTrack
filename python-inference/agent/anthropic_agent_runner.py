"""Preserved Anthropic-based implementation of the low-confidence re-analysis agent.

Not currently wired into main.py -- agent.agent_runner (Gemini-based) is the active
implementation as of 2026-08-02. Kept here, fully functional and tested, for future
provider comparison experiments. Not commented out or deleted."""

from __future__ import annotations

import os

import anthropic
from pydantic import ValidationError

from .schema import AgentDecision, ReviewInput

MODEL_NAME = "claude-sonnet-5"
MAX_TOKENS = 1024
DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT_SECONDS = 20.0

SYSTEM_PROMPT = (
    "You are a sentiment re-classification specialist for a perfume/cosmetics review "
    "platform. A fast local classifier (KoELECTRA) already produced a label for this "
    "Korean-language review, but its confidence was below the 70% threshold, so its "
    "judgment is not trusted as-is. Read the review yourself and report your own "
    "classification via the classify_sentiment tool. Use POSITIVE for reviews that are "
    "net positive, NEGATIVE for reviews that are net negative, and MIXED only when the "
    "review contains clearly separable positive and negative aspects (e.g. good scent "
    "but poor longevity). Give a short, concrete reason grounded in the review text."
)

CLASSIFY_TOOL = {
    "name": "classify_sentiment",
    "description": "Report the sentiment classification decision for a customer review.",
    "input_schema": {
        "type": "object",
        "properties": {
            "label": {
                "type": "string",
                "enum": ["POSITIVE", "NEGATIVE", "MIXED"],
                "description": "Overall sentiment of the review.",
            },
            "reasoning": {
                "type": "string",
                "description": "One or two sentences explaining the decision, grounded in the review text.",
            },
        },
        "required": ["label", "reasoning"],
        "additionalProperties": False,
    },
    "strict": True,
}


def _build_user_prompt(review: ReviewInput) -> str:
    return (
        f"Review text:\n{review.text}\n\n"
        f"KoELECTRA prediction (untrusted, confidence below threshold): "
        f"{review.koelectra_label} ({review.koelectra_confidence:.2%})"
    )


def run_agent(
    review: ReviewInput, client: anthropic.Anthropic | None = None
) -> AgentDecision | None:
    """Re-classify a low-confidence review via the Anthropic API.

    Returns None (never raises) whenever the agent path can't produce a trustworthy
    decision -- no API key configured, a network/API failure, retries exhausted, or a
    response that doesn't parse. Callers fall back to the existing KoELECTRA label.
    """
    if client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None
        client = anthropic.Anthropic(
            max_retries=DEFAULT_MAX_RETRIES, timeout=DEFAULT_TIMEOUT_SECONDS
        )

    try:
        response = client.messages.create(
            model=MODEL_NAME,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=[CLASSIFY_TOOL],
            tool_choice={"type": "tool", "name": "classify_sentiment"},
            messages=[{"role": "user", "content": _build_user_prompt(review)}],
        )
    except Exception:
        return None

    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "classify_sentiment":
            try:
                return AgentDecision.model_validate(block.input)
            except ValidationError:
                return None

    return None
