import sys
from pathlib import Path
from typing import get_args
from unittest.mock import MagicMock

import pytest
from google.genai.errors import APIError

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import agent.agent_runner as agent_runner  # noqa: E402
from agent.agent_runner import MODEL_NAME, SYSTEM_PROMPT, run_agent  # noqa: E402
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


@pytest.mark.parametrize("error", [_rate_limit_error(), RuntimeError("network down")])
def test_run_agent_failure_is_logged_without_retry_or_message(error, caplog):
    client = MagicMock()
    client.models.generate_content.side_effect = error

    assert run_agent(REVIEW, client=client) is None
    assert client.models.generate_content.call_count == 1
    assert type(error).__name__ in caplog.text
    assert "network down" not in caplog.text


def _unavailable_error() -> APIError:
    return APIError(503, {"error": {"status": "UNAVAILABLE", "message": "overloaded"}})


def test_run_agent_retries_503_once_then_succeeds(monkeypatch):
    sleep = MagicMock()
    monkeypatch.setattr(agent_runner.time, "sleep", sleep)
    decision = AgentDecision(label="NEUTRAL", reasoning="사실만 적음")
    client = _client_returning(decision)
    client.models.generate_content.side_effect = [
        _unavailable_error(),
        client.models.generate_content.return_value,
    ]

    assert run_agent(REVIEW, client=client) is decision
    sleep.assert_called_once_with(agent_runner.RETRY_DELAY_SECONDS)


def test_run_agent_gives_up_after_second_503(monkeypatch):
    sleep = MagicMock()
    monkeypatch.setattr(agent_runner.time, "sleep", sleep)
    client = MagicMock()
    client.models.generate_content.side_effect = _unavailable_error()

    assert run_agent(REVIEW, client=client) is None
    assert client.models.generate_content.call_count == 2
    sleep.assert_called_once()


def test_run_agent_limits_waiting_time(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    client_class = MagicMock()
    monkeypatch.setattr(agent_runner.genai, "Client", client_class)

    run_agent(REVIEW)

    http_options = client_class.call_args.kwargs["http_options"]
    assert http_options.timeout == 10_000
    assert http_options.retry_options is None


def test_run_agent_returns_none_when_response_not_parsed():
    client = _client_returning(None)

    result = run_agent(REVIEW, client=client)

    assert result is None
