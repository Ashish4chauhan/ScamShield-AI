from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class IndicatorResponse(BaseModel):
    type: str
    description: str
    evidence: str | None = None
    severity: str | None = None


class ScanResponse(BaseModel):
    id: str
    prediction: str
    confidence: float | None
    risk_score: int
    risk_level: str
    indicators: list[IndicatorResponse]
    recommendations: list[str]
    explanation: str
    model_version: str
    created_at: datetime
    features: dict[str, Any] | None = None
    visited: bool | None = None
    extracted_text: str | None = None
    ocr_quality: str | None = None


class ScanHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    scan_type: str
    status: str
    risk_score: int
    risk_level: str
    model_prediction: str
    created_at: datetime


class ScanDetailResponse(ScanHistoryItem):
    model_confidence: float | None
    model_version: str
    indicators: list[IndicatorResponse]


class FeedbackRequest(BaseModel):
    verdict: Literal["safe", "suspicious", "scam"]
    comments: str | None = Field(default=None, max_length=1000)
