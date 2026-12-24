import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Any

import mlflow
import mlflow.sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from transformers import pipeline

from agent.agent_runner import is_agent_configured, run_agent
from agent.schema import DecisionSource, ReviewInput, SentimentLabel
from experiments.clause_normalization import SIMPLE_DECLARATIVE, normalize_clause
from experiments.clause_sentiment import DEFAULT_CONFIDENCE_THRESHOLD, analyze_clause_sentiment

MODEL_NAME = "jaehyeong/koelectra-base-v3-generalized-sentiment-analysis"
MODEL_REVISION = "370f325ce11aabd837b89bfb3ffdc26fde354689"
MAX_INPUT_TOKENS = 512

logger = logging.getLogger(__name__)

sentiment_pipeline = None


def normalize_label(raw_label: str) -> str:
    label = raw_label.strip().upper()
    if label in ("1", "LABEL_1", "POSITIVE"):
        return "POSITIVE"
    if label in ("0", "LABEL_0", "NEGATIVE"):
        return "NEGATIVE"
    raise ValueError(f"Unexpected label from model: {raw_label!r}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global sentiment_pipeline
    sentiment_pipeline = pipeline(
        "sentiment-analysis",
        model=MODEL_NAME,
        revision=MODEL_REVISION,
    )
    yield
    sentiment_pipeline = None


app = FastAPI(title="SentiTrack Inference API", lifespan=lifespan)

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "file:///app/mlruns"))
mlflow.set_experiment("review-sentiment-analysis")


class PredictRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class PredictResponse(BaseModel):
    label: SentimentLabel
    koelectra_label: SentimentLabel
    decision_source: DecisionSource
    score: float
    is_low_confidence: bool
    model_version: str
    latency_ms: float
    input_truncated: bool
    agent_reasoning: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": sentiment_pipeline is not None}


def _predict_clause(text: str) -> dict[str, Any]:
    raw_result = sentiment_pipeline(text, truncation=True, max_length=MAX_INPUT_TOKENS)[0]
    return {
        "raw_label": raw_result["label"],
        "score": float(raw_result["score"]),
        "normalized_label": normalize_label(raw_result["label"]),
    }


def _exceeds_token_limit(text: str) -> bool:
    return len(sentiment_pipeline.tokenizer(text)["input_ids"]) > MAX_INPUT_TOKENS


def _normalize_clause_text(clause: str) -> str:
    return normalize_clause(clause, SIMPLE_DECLARATIVE).normalized_text


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest):
    if sentiment_pipeline is None:
        raise HTTPException(status_code=503, detail="Model is not loaded yet")

    start = time.perf_counter()
    try:
        input_truncated = _exceeds_token_limit(request.text)
        analysis = analyze_clause_sentiment(
            request.text, _predict_clause, clause_normalizer=_normalize_clause_text
        )
    except Exception as exc:
        logger.exception("sentiment inference failed")
        raise HTTPException(status_code=500, detail="Sentiment inference failed") from exc
    latency_ms = (time.perf_counter() - start) * 1000

    if input_truncated:
        logger.warning(
            "input truncated: chars=%d max_tokens=%d", len(request.text), MAX_INPUT_TOKENS
        )

    koelectra_label = analysis["experimental_label"]
    # MIXED일 때도 baseline_confidence를 그대로 씀: 원문 전체를 단일 라벨로 봤을 때의 확신도이며, MIXED 판정 자체나 clause별 확신도가 아님.
    confidence_score = float(analysis["baseline_confidence"])
    # 경로(단일 라벨/MIXED)와 무관하게 응답에 실리는 confidence_score 하나만 기준으로 일관 계산.
    is_low_confidence = confidence_score < DEFAULT_CONFIDENCE_THRESHOLD

    label = koelectra_label
    decision_source: DecisionSource = "KOELECTRA"
    agent_reasoning = None
    agent_latency_ms = None
    if is_low_confidence and is_agent_configured():
        agent_start = time.perf_counter()
        agent_decision = run_agent(
            ReviewInput(
                text=request.text,
                koelectra_label=koelectra_label,
                koelectra_confidence=confidence_score,
            )
        )
        agent_latency_ms = (time.perf_counter() - agent_start) * 1000
        if agent_decision is None:
            decision_source = "KOELECTRA_FALLBACK"
        else:
            decision_source = "GEMINI"
            label = agent_decision.label
            agent_reasoning = agent_decision.reasoning

    with mlflow.start_run():
        mlflow.log_param("model_name", MODEL_NAME)
        mlflow.log_param("input_text", request.text[:500])
        mlflow.log_metric("confidence_score", confidence_score)
        mlflow.log_metric("latency_ms", latency_ms)
        mlflow.set_tag("predicted_label", label)
        mlflow.set_tag("koelectra_label", koelectra_label)
        mlflow.set_tag("decision_source", decision_source)
        mlflow.set_tag("input_truncated", input_truncated)
        mlflow.set_tag("contrast_detected", analysis["contrast_detected"])
        mlflow.set_tag("is_low_confidence", is_low_confidence)
        if agent_latency_ms is not None:
            mlflow.log_metric("agent_latency_ms", agent_latency_ms)
        if agent_reasoning is not None:
            mlflow.log_param("agent_reasoning", agent_reasoning)
        if analysis["clauses"]:
            raw_override_applied = any(
                clause.get("prediction_source") == "RAW_OVERRIDE" for clause in analysis["clauses"]
            )
            mlflow.set_tag("raw_override_applied", raw_override_applied)
            mlflow.log_dict(analysis["clauses"], "clause_predictions.json")

    return PredictResponse(
        label=label,
        koelectra_label=koelectra_label,
        decision_source=decision_source,
        score=confidence_score,
        is_low_confidence=is_low_confidence,
        model_version=MODEL_NAME,
        latency_ms=latency_ms,
        input_truncated=input_truncated,
        agent_reasoning=agent_reasoning,
    )
