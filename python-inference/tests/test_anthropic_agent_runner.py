import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from agent.anthropic_agent_runner import CLASSIFY_TOOL, DEFAULT_MAX_RETRIES, MODEL_NAME, run_agent  # noqa: E402
from agent.schema import ReviewInput  # noqa: E402


REVIEW = ReviewInput(
    text="향은 좋은데 지속력이 별로예요.",
    koelectra_label="POSITIVE",
    koelectra_confidence=0.55,
)


def _mock_client_with_tool_use(label: str, reasoning: str) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = "classify_sentiment"
    block.input = {"label": label, "reasoning": reasoning}

    response = MagicMock()
    response.content = [block]

    client = MagicMock()
    client.messages.create.return_value = response
    return client


def test_run_agent_skips_when_api_key_missing(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    result = run_agent(REVIEW)

    assert result is None


def test_run_agent_returns_decision_from_tool_use():
    client = _mock_client_with_tool_use("MIXED", "Scent liked but longevity poor.")

    result = run_agent(REVIEW, client=client)

    assert result is not None
    assert result.label == "MIXED"
    assert result.reasoning == "Scent liked but longevity poor."


def test_run_agent_forces_the_classify_tool_and_uses_expected_model():
    client = _mock_client_with_tool_use("NEGATIVE", "Longevity complaint dominates.")

    run_agent(REVIEW, client=client)

    call_kwargs = client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == MODEL_NAME
    assert call_kwargs["tool_choice"] == {"type": "tool", "name": "classify_sentiment"}
    assert call_kwargs["tools"] == [CLASSIFY_TOOL]
    assert REVIEW.text in call_kwargs["messages"][0]["content"]


def test_run_agent_returns_none_when_api_call_raises():
    client = MagicMock()
    client.messages.create.side_effect = RuntimeError("provider error")

    result = run_agent(REVIEW, client=client)

    assert result is None


def test_run_agent_returns_none_when_no_tool_use_block():
    text_block = MagicMock()
    text_block.type = "text"
    text_block.text = "I cannot decide."

    response = MagicMock()
    response.content = [text_block]

    client = MagicMock()
    client.messages.create.return_value = response

    result = run_agent(REVIEW, client=client)

    assert result is None


def test_run_agent_returns_none_when_tool_input_fails_validation():
    client = _mock_client_with_tool_use("NOT_A_REAL_LABEL", "reasoning")

    result = run_agent(REVIEW, client=client)

    assert result is None


def test_default_max_retries_is_three():
    assert DEFAULT_MAX_RETRIES == 3
