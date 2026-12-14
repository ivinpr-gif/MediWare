"""Pydantic v2 schemas for ML forecasting, anomaly alerts, shortage risk scores, and model metrics."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.enums import AlertSeverity, ReviewStatus, RiskLevel


class ForecastPoint(BaseModel):
    """Single historical or predicted weekly demand point."""

    week_start: date
    units: float
    is_prediction: bool


class MedicineForecastResponse(BaseModel):
    """Demand forecast for a pharmacy + medicine pair."""

    pharmacy_id: int
    medicine_id: int
    brand_name: str
    generic_name: Optional[str] = None
    model_name: str
    history: List[ForecastPoint]
    predictions: List[ForecastPoint]
    is_prediction: bool = True
    disclaimer: str = "AI demand prediction — estimate only, not a guarantee of future demand."


class AnomalyAlertResponse(BaseModel):
    """Detected stock anomaly alert flagged for pharmacy review."""

    id: int
    pharmacy_id: int
    pharmacy_name: str
    medicine_id: int
    brand_name: str
    event_date: date
    anomaly_score: float
    rule_flags: Optional[str] = None
    severity: AlertSeverity
    review_status: ReviewStatus
    notes: Optional[str] = None
    created_at: datetime


class AnomalyReviewRequest(BaseModel):
    """Pharmacy/admin review decision on an anomaly alert."""

    review_status: ReviewStatus
    notes: Optional[str] = Field(default=None, max_length=500)


class ShortageRiskItem(BaseModel):
    """Per-region, per-molecule shortage risk indicator (never a guarantee)."""

    id: int
    week_start: date
    region: str
    molecule: str
    category: Optional[str] = None
    risk_score: float
    risk_level: RiskLevel
    avg_days_of_cover: Optional[float] = None
    sku_stockout_share: Optional[float] = None
    unavailable_search_share: Optional[float] = None
    is_prediction: bool = True


class ShortageListResponse(BaseModel):
    """Shortage risk list with mandatory prediction/risk-indicator label."""

    items: List[ShortageRiskItem]
    total: int
    is_prediction: bool = True
    disclaimer: str = (
        "Shortage risk indicator only — reflects elevated supply/demand pressure, not confirmed unavailability."
    )


class MlMetricsResponse(BaseModel):
    """Aggregated offline evaluation metrics from /ml/reports/*.json."""

    forecast: Optional[Dict[str, Any]] = None
    anomaly: Optional[Dict[str, Any]] = None
    shortage: Optional[Dict[str, Any]] = None
    search: Optional[Dict[str, Any]] = None
