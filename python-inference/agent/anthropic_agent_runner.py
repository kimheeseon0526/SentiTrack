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
    "당신은 향수·화장품 리뷰의 감성을 다시 판정하는 전문가입니다. "
    "빠른 로컬 분류 모델(KoELECTRA)이 이 한국어 리뷰에 라벨을 붙였지만, "
    "확신도가 70% 기준보다 낮아 그 판정을 그대로 신뢰하지 않습니다. "
    "리뷰를 직접 읽고 classify_sentiment 도구로 판정 결과를 제출하세요. "
    "전체적으로 긍정이면 POSITIVE, 전체적으로 부정이면 NEGATIVE를 선택하세요. "
    "MIXED는 긍정적인 점과 부정적인 점이 뚜렷하게 구분되어 함께 있을 때만 "
    "선택하세요(예: 향은 좋지만 지속력이 약함). "
    "판정 이유는 리뷰 내용을 근거로 짧고 구체적으로 한국어로 작성하세요."
)

CLASSIFY_TOOL = {
    "name": "classify_sentiment",
    "description": "고객 리뷰의 감성 판정 결과를 제출합니다.",
    "input_schema": {
        "type": "object",
        "properties": {
            "label": {
                "type": "string",
                "enum": ["POSITIVE", "NEGATIVE", "MIXED"],
                "description": "리뷰 전체의 감성.",
            },
            "reasoning": {
                "type": "string",
                "description": "리뷰 내용을 근거로 한 판정 이유. 한국어 한두 문장.",
            },
        },
        "required": ["label", "reasoning"],
        "additionalProperties": False,
    },
    "strict": True,
}


def _build_user_prompt(review: ReviewInput) -> str:
    return (
        f"리뷰 원문:\n{review.text}\n\n"
        f"KoELECTRA 판정(확신도가 기준 미만이므로 참고만 할 것): "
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
