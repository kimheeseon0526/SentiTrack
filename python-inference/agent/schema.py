from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SentimentLabel = Literal["POSITIVE", "NEGATIVE", "MIXED", "NEUTRAL"]
DecisionSource = Literal["KOELECTRA", "GEMINI", "KOELECTRA_FALLBACK"]


class ReviewInput(BaseModel):
    text: str
    koelectra_label: str
    koelectra_confidence: float


class AgentDecision(BaseModel):
    label: SentimentLabel
    reasoning: str = Field(max_length=1000)
