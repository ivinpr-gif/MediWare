"""ML inference and evaluation API routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import ReviewStatus, RiskLevel, UserRole
from app.models.user import User
from app.schemas.ml import (
    AnomalyAlertResponse,
    AnomalyReviewRequest,
    MedicineForecastResponse,
    MlMetricsResponse,
    ShortageListResponse,
)
from app.services.ml_service import MlService

router = APIRouter(prefix="/ml", tags=["ml"])


@router.get("/forecast", response_model=List[MedicineForecastResponse])
def get_demand_forecast(
    pharmacy_id: Optional[int] = Query(default=None, gt=0),
    medicine_id: Optional[int] = Query(default=None, gt=0),
    horizon_weeks: int = Query(default=2, ge=1, le=4),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> List[MedicineForecastResponse]:
    """Return weekly demand predictions (labelled as estimates) for a pharmacy's medicines."""
    return MlService(db).get_forecast(
        user=current_user,
        pharmacy_id=pharmacy_id,
        medicine_id=medicine_id,
        horizon_weeks=horizon_weeks,
    )


@router.get("/anomalies", response_model=List[AnomalyAlertResponse])
def list_anomaly_alerts(
    pharmacy_id: Optional[int] = Query(default=None, gt=0),
    review_status: Optional[ReviewStatus] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> List[AnomalyAlertResponse]:
    """List stock anomaly alerts flagged for pharmacy or admin review."""
    return MlService(db).list_anomalies(
        user=current_user,
        pharmacy_id=pharmacy_id,
        review_status=review_status,
        limit=limit,
    )


@router.post("/anomalies/scan")
def scan_anomalies(
    pharmacy_id: Optional[int] = Query(default=None, gt=0),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Trigger IsolationForest + rule-based anomaly scan over recent stock movements."""
    target_pid = pharmacy_id
    if current_user.role == UserRole.PHARMACY_OWNER:
        pharm = MlService(db).pharmacies.get_by_owner(current_user.id)
        target_pid = pharm.id if pharm else None
    created = MlService(db).scan_and_persist_anomalies(pharmacy_id=target_pid)
    return {"alerts_created": created}


@router.patch("/anomalies/{alert_id}/review", response_model=AnomalyAlertResponse)
def review_anomaly_alert(
    alert_id: int,
    payload: AnomalyReviewRequest,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AnomalyAlertResponse:
    """Confirm or dismiss a flagged stock anomaly alert."""
    return MlService(db).review_anomaly(current_user, alert_id, payload)


@router.get("/shortages", response_model=ShortageListResponse)
def get_shortage_risk_indicators(
    region: Optional[str] = Query(default=None, max_length=100),
    risk_level: Optional[RiskLevel] = Query(default=None),
    molecule: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> ShortageListResponse:
    """Get per-region, per-molecule predicted shortage risk indicators (low/medium/high)."""
    return MlService(db).list_shortage_risks(
        region=region,
        risk_level=risk_level,
        molecule=molecule,
        limit=limit,
    )


@router.get("/metrics", response_model=MlMetricsResponse)
def get_ml_metrics(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> MlMetricsResponse:
    """Admin endpoint returning offline training & evaluation metrics."""
    return MlService(db).get_metrics()
