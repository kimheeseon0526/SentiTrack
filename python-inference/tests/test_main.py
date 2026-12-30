from unittest.mock import patch

import pytest

from agent.schema import AgentDecision


def test_health_check_model_loaded(client_with_model):
    response = client_with_model.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True}
 

def test_predict_positive_review(client_with_model):
    response = client_with_model.post(
        "/predict", json={"text": "이 제품 정말 마음에 들어요!"}
    )
    body = response.json()

    assert response.status_code == 200
    assert body["label"] == "POSITIVE"
    assert 0.0 <= body["score"] <= 1.0
    assert body["model_version"] == "jaehyeong/koelectra-base-v3-generalized-sentiment-analysis"
    assert "latency_ms" in body
    assert body["is_low_confidence"] is False
    assert body["koelectra_label"] == "POSITIVE"
    assert body["decision_source"] == "KOELECTRA"
    assert body["input_truncated"] is False
    assert body["agent_reasoning"] is None


def test_predict_low_confidence_review_is_flagged(client_with_model, monkeypatch):
    import main

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    main.sentiment_pipeline.return_value = [{"label": "POSITIVE", "score": 0.55}]

    response = client_with_model.post("/predict", json={"text": "그냥 그런 향이에요."})
    body = response.json()

    assert response.status_code == 200
    assert body["score"] == pytest.approx(0.55)
    assert body["is_low_confidence"] is True


def test_predict_low_confidence_without_api_key_skips_agent(client_with_model, monkeypatch):
    """No GEMINI_API_KEY configured -- the agent path must skip safely and the
    existing response fields must be completely unaffected, not raise."""
    import main

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    main.sentiment_pipeline.return_value = [{"label": "NEGATIVE", "score": 0.6}]

    response = client_with_model.post("/predict", json={"text": "향이 좀 약한 것 같아요."})
    body = response.json()

    assert response.status_code == 200
    assert body["is_low_confidence"] is True
    assert body["label"] == "NEGATIVE"
    assert body["decision_source"] == "KOELECTRA"
    assert body["agent_reasoning"] is None


@pytest.mark.parametrize("agent_label", ["MIXED", "NEUTRAL"])
def test_predict_uses_agent_label_as_final_label(client_with_model, monkeypatch, agent_label):
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    main.sentiment_pipeline.return_value = [{"label": "POSITIVE", "score": 0.55}]

    with patch(
        "main.run_agent",
        return_value=AgentDecision(label=agent_label, reasoning="Scent liked, longevity criticized."),
    ) as mock_run_agent:
        response = client_with_model.post("/predict", json={"text": "향은 좋은데 지속력이 별로예요."})

    body = response.json()

    assert response.status_code == 200
    assert body["is_low_confidence"] is True
    assert body["label"] == agent_label
    assert body["koelectra_label"] == "POSITIVE"
    assert body["decision_source"] == "GEMINI"
    assert body["agent_reasoning"] == "Scent liked, longevity criticized."
    assert body["score"] == pytest.approx(0.55)
    mock_run_agent.assert_called_once()


def test_predict_high_confidence_never_invokes_agent(client_with_model, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    with patch("main.run_agent") as mock_run_agent:
        response = client_with_model.post(
            "/predict", json={"text": "이 제품 정말 마음에 들어요!"}
        )

    assert response.status_code == 200
    mock_run_agent.assert_not_called()


def test_predict_agent_failure_falls_back_to_koelectra_label(client_with_model, monkeypatch):
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    main.sentiment_pipeline.return_value = [{"label": "POSITIVE", "score": 0.55}]

    with patch("main.run_agent", return_value=None):
        response = client_with_model.post("/predict", json={"text": "향은 좋은데 지속력이 별로예요."})

    body = response.json()

    assert response.status_code == 200
    assert body["label"] == "POSITIVE"
    assert body["koelectra_label"] == "POSITIVE"
    assert body["decision_source"] == "KOELECTRA_FALLBACK"
    assert body["agent_reasoning"] is None


@pytest.mark.parametrize(("token_count", "truncated"), [(512, False), (513, True)])
def test_predict_truncates_long_input_and_reports_it(client_with_model, token_count, truncated):
    import main

    main.sentiment_pipeline.tokenizer.return_value = {"input_ids": [0] * token_count}

    response = client_with_model.post("/predict", json={"text": "향은 좋은데 지속력이 별로예요."})

    assert response.json()["input_truncated"] is truncated
    assert main.sentiment_pipeline.call_args.kwargs == {"truncation": True, "max_length": 512}


def test_predict_inference_error_returns_500_without_label(client_with_model, monkeypatch):
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    main.sentiment_pipeline.side_effect = RuntimeError("tensor size mismatch")

    with patch("main.run_agent") as mock_run_agent:
        response = client_with_model.post("/predict", json={"text": "향은 좋은데 지속력이 별로예요."})

    assert response.status_code == 500
    assert response.json() == {"detail": "Sentiment inference failed"}
    mock_run_agent.assert_not_called()


@pytest.mark.parametrize(("score", "invoked"), [(0.949, True), (0.95, False)])
def test_predict_invokes_agent_only_below_threshold(client_with_model, monkeypatch, score, invoked):
    import main

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    main.sentiment_pipeline.return_value = [{"label": "POSITIVE", "score": score}]

    with patch("main.run_agent", return_value=None) as mock_run_agent:
        response = client_with_model.post("/predict", json={"text": "그냥 그런 향이에요."})

    assert response.json()["is_low_confidence"] is invoked
    assert mock_run_agent.called is invoked


def test_predict_classifies_contrast_review_as_a_whole(client_with_model):
    import main

    response = client_with_model.post(
        "/predict", json={"text": "향은 금방 날아가는데 그 짧은 시간이 너무 행복해요"}
    )

    assert response.json()["koelectra_label"] == "POSITIVE"
    main.sentiment_pipeline.assert_called_once()


def test_predict_empty_text_returns_422(client_with_model):
    response = client_with_model.post("/predict", json={"text": ""})

    assert response.status_code == 422


def test_predict_text_too_long_returns_422(client_with_model):
    response = client_with_model.post("/predict", json={"text": "a" * 2001})

    assert response.status_code == 422


def test_predict_model_not_loaded_returns_503(client_without_model):
    response = client_without_model.post(
        "/predict", json={"text": "Will this fail gracefully?"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Model is not loaded yet"


def test_predict_logs_to_mlflow(client_with_model):
    client_with_model.post("/predict", json={"text": "배송이 빠르고 품질이 좋아요."})

    logged_keys = [call.args[0] for call in client_with_model.mock_log_metric.call_args_list]

    assert "confidence_score" in logged_keys
    assert "latency_ms" in logged_keys


def test_predict_survives_mlflow_failure(client_with_model):
    with patch("main.mlflow.start_run", side_effect=OSError("No space left on device")):
        response = client_with_model.post("/predict", json={"text": "향이 정말 좋아요."})

    assert response.status_code == 200
    assert response.json()["label"] == "POSITIVE"


def test_normalize_label_handles_numeric_strings(client_with_model, monkeypatch):
    import main

    assert main.normalize_label("1") == "POSITIVE"
    assert main.normalize_label("0") == "NEGATIVE"
    assert main.normalize_label("LABEL_1") == "POSITIVE"
    assert main.normalize_label("LABEL_0") == "NEGATIVE"
    assert main.normalize_label("POSITIVE") == "POSITIVE"
    assert main.normalize_label("NEGATIVE") == "NEGATIVE"
