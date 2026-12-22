import sys
from pathlib import Path
from typing import get_args
from unittest.mock import MagicMock

import pytest
from google.genai.errors import APIError

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import agent.agent_runner as agent_runner  # noqa: E402
from agent.agent_runner import DEFAULT_MAX_RETRIES, MODEL_NAME, SYSTEM_PROMPT, run_agent  # noqa: E402
from agent.schema import AgentDecision, ReviewInput, SentimentLabel  # noqa: E402


REVIEW = ReviewInput(
    text="향은 좋은데 지속력이 별로예요.",
    koelectra_label="POSITIVE",
    koelectra_confidence=0.55,
)


def _rate_limit_error() -> APIError:
    return APIError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "rate limited"}})


def _client_returning(decision: AgentDecision | None) -> MagicMock:
    response = MagicMock()
    response.parsed = decision
    client = MagicMock()
    client.models.generate_content.return_value = response
    return client


def test_run_agent_skips_when_api_key_missing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = run_agent(REVIEW)

    assert result is None


def test_run_agent_returns_decision_from_parsed_response():
    decision = AgentDecision(label="MIXED", reasoning="Scent liked but longevity poor.")
    client = _client_returning(decision)

    result = run_agent(REVIEW, client=client)

    assert result is decision


def test_schema_accepts_neutral_decision():
    decision = AgentDecision.model_validate_json(
        '{"label": "NEUTRAL", "reasoning": "The reviewer withholds judgment."}'
    )

    assert run_agent(REVIEW, client=_client_returning(decision)).label == "NEUTRAL"


@pytest.mark.parametrize("label", get_args(SentimentLabel))
def test_prompt_defines_every_allowed_label(label):
    assert label in SYSTEM_PROMPT


def test_run_agent_uses_expected_model_and_schema_config():
    client = _client_returning(AgentDecision(label="NEGATIVE", reasoning="Longevity complaint dominates."))

    run_agent(REVIEW, client=client)

    call_kwargs = client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == MODEL_NAME
    assert REVIEW.text in call_kwargs["contents"]
    config = call_kwargs["config"]
    assert config.response_schema is AgentDecision
    assert config.response_mime_type == "application/json"


def test_run_agent_retries_on_429_then_succeeds(monkeypatch):
    monkeypatch.setattr(agent_runner.time, "sleep", lambda seconds: None)
    decision = AgentDecision(label="MIXED", reasoning="Recovered after retry.")
    success_response = MagicMock()
    success_response.parsed = decision

    client = MagicMock()
    client.models.generate_content.side_effect = [
        _rate_limit_error(),
        _rate_limit_error(),
        success_response,
    ]

    result = run_agent(REVIEW, client=client)

    assert result is decision
    assert client.models.generate_content.call_count == 3


def test_run_agent_returns_none_after_exhausting_retries_on_429(monkeypatch):
    monkeypatch.setattr(agent_runner.time, "sleep", lambda seconds: None)
    client = MagicMock()
    client.models.generate_content.side_effect = _rate_limit_error()

    result = run_agent(REVIEW, client=client)

    assert result is None
    assert client.models.generate_content.call_count == DEFAULT_MAX_RETRIES + 1


def test_run_agent_does_not_retry_on_non_rate_limit_api_error():
    client = MagicMock()
    client.models.generate_content.side_effect = APIError(
        400, {"error": {"status": "INVALID_ARGUMENT", "message": "bad request"}}
    )

    result = run_agent(REVIEW, client=client)

    assert result is None
    assert client.models.generate_content.call_count == 1


def test_run_agent_returns_none_on_unexpected_exception():
    client = MagicMock()
    client.models.generate_content.side_effect = RuntimeError("network down")

    result = run_agent(REVIEW, client=client)

    assert result is None
    assert client.models.generate_content.call_count == 1


def test_run_agent_returns_none_when_response_not_parsed():
    client = _client_returning(None)

    result = run_agent(REVIEW, client=client)

    assert result is None


def test_default_max_retries_is_three():
    assert DEFAULT_MAX_RETRIES == 3
