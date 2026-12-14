"""ML inference and evaluation reporting service."""

import json
import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.models.analytics import AnomalyAlert, ShortageRiskScore
from app.models.enums import AlertSeverity, ReviewStatus, RiskLevel, UserRole
from app.models.inventory import InventoryItem, StockMovement
from app.models.medicine import Medicine
from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.repositories.pharmacy_repository import PharmacyRepository
from app.schemas.ml import (
    AnomalyAlertResponse,
    AnomalyReviewRequest,
    ForecastPoint,
    MedicineForecastResponse,
    MlMetricsResponse,
    ShortageListResponse,
    ShortageRiskItem,
)

logger = logging.getLogger(__name__)

ML_ROOT = Path(__file__).resolve().parents[3] / "ml"
MODEL_DIR = ML_ROOT / "models"
REPORT_DIR = ML_ROOT / "reports"


class MlService:
    """Serves demand forecasts, anomaly alerts, shortage risk indicators, and model metrics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.pharmacies = PharmacyRepository(db)

    @staticmethod
    def _load_joblib_safe(filename: str) -> Optional[Dict[str, Any]]:
        path = MODEL_DIR / filename
        if not path.exists():
            return None
        try:
            return joblib.load(path)
        except Exception as exc:
            logger.warning("Failed loading ML artifact %s: %s", path, exc)
            return None

    @staticmethod
    def _load_json_safe(filename: str) -> Optional[Dict[str, Any]]:
        path = REPORT_DIR / filename
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def get_forecast(
        self,
        user: User,
        pharmacy_id: Optional[int] = None,
        medicine_id: Optional[int] = None,
        horizon_weeks: int = 2,
    ) -> List[MedicineForecastResponse]:
        """Generate weekly demand predictions for a pharmacy's top or selected medicine."""
        if user.role == UserRole.PHARMACY_OWNER:
            pharm = self.pharmacies.get_by_owner(user.id)
            if pharm is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found for owner.")
        elif pharmacy_id is not None:
            pharm = self.pharmacies.get_by_id(pharmacy_id)
            if pharm is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found.")
        else:
            pharm = self.db.execute(select(Pharmacy).order_by(Pharmacy.id).limit(1)).scalar_one_or_none()
            if pharm is None:
                return []

        med_ids: List[int]
        if medicine_id is not None:
            med_ids = [medicine_id]
        else:
            med_ids = list(
                self.db.execute(
                    select(InventoryItem.medicine_id)
                    .where(InventoryItem.pharmacy_id == pharm.id)
                    .order_by(InventoryItem.quantity.desc())
                    .limit(5)
                )
                .scalars()
                .all()
            )
        if not med_ids:
            return []

        bundle = self._load_joblib_safe("forecast_best_v1.joblib")
        model_name = bundle["model_name"] if bundle else "MovingAverageFallback"

        forecasts: List[MedicineForecastResponse] = []
        for mid in med_ids:
            med = self.db.execute(select(Medicine).where(Medicine.id == mid)).scalar_one_or_none()
            if med is None:
                continue

            movs = list(
                self.db.execute(
                    select(StockMovement)
                    .where(StockMovement.pharmacy_id == pharm.id, StockMovement.medicine_id == mid)
                    .order_by(StockMovement.recorded_at.asc())
                )
                .scalars()
                .all()
            )

            weekly_usage: Dict[date, float] = {}
            for m in movs:
                dt = m.recorded_at.date()
                wk = dt - timedelta(days=dt.weekday())
                used = float(abs(m.quantity_delta)) if m.quantity_delta < 0 else 0.0
                weekly_usage[wk] = weekly_usage.get(wk, 0.0) + used

            sorted_weeks = sorted(weekly_usage.keys())
            if not sorted_weeks:
                today_wk = date.today() - timedelta(days=date.today().weekday())
                sorted_weeks = [today_wk - timedelta(days=7 * i) for i in range(4, 0, -1)]
                for w in sorted_weeks:
                    weekly_usage[w] = 4.0

            history_pts = [
                ForecastPoint(week_start=w, units=round(weekly_usage[w], 2), is_prediction=False)
                for w in sorted_weeks[-8:]
            ]

            series = [weekly_usage[w] for w in sorted_weeks]
            last_week = sorted_weeks[-1]
            pred_pts: List[ForecastPoint] = []
            rolling = list(series)

            for step in range(1, horizon_weeks + 1):
                target_wk = last_week + timedelta(days=7 * step)
                if bundle is not None:
                    lag1 = rolling[-1] if len(rolling) >= 1 else 2.0
                    lag2 = rolling[-2] if len(rolling) >= 2 else lag1
                    lag4 = rolling[-4] if len(rolling) >= 4 else lag2
                    win = rolling[-4:]
                    rmean = float(np.mean(win))
                    rstd = float(np.std(win)) if len(win) > 1 else 0.0
                    city_code = bundle["city_map"].get(pharm.city, 0)
                    size_code = bundle["size_map"].get(pharm.size_tier.value, 1)
                    cat_code = bundle["cat_map"].get(med.category or "General / Other", 0)
                    mrp = float(med.mrp_inr or 100.0)
                    x_vec = np.array(
                        [[
                            lag1,
                            lag2,
                            lag4,
                            rmean,
                            rstd,
                            7.0,
                            float(target_wk.month),
                            float(target_wk.isocalendar().week),
                            float(city_code),
                            float(size_code),
                            float(cat_code),
                            mrp,
                        ]],
                        dtype=float,
                    )
                    yhat = float(max(0.0, bundle["model"].predict(x_vec)[0]))
                else:
                    yhat = float(np.mean(rolling[-4:]))

                rolling.append(yhat)
                pred_pts.append(ForecastPoint(week_start=target_wk, units=round(yhat, 2), is_prediction=True))

            forecasts.append(
                MedicineForecastResponse(
                    pharmacy_id=pharm.id,
                    medicine_id=med.id,
                    brand_name=med.brand_name,
                    generic_name=med.generic_name,
                    model_name=model_name,
                    history=history_pts,
                    predictions=pred_pts,
                )
            )
        return forecasts

    def scan_and_persist_anomalies(self, pharmacy_id: Optional[int] = None, limit_days: int = 30) -> int:
        """Run IsolationForest + observable rule checks over recent StockMovements and save AnomalyAlerts."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=limit_days)
        stmt = (
            select(StockMovement)
            .where(StockMovement.recorded_at >= cutoff)
            .order_by(StockMovement.pharmacy_id, StockMovement.medicine_id, StockMovement.recorded_at)
        )
        if pharmacy_id is not None:
            stmt = stmt.where(StockMovement.pharmacy_id == pharmacy_id)

        movs = list(self.db.execute(stmt).scalars().all())
        if not movs:
            return 0

        bundle = self._load_joblib_safe("anomaly_iforest_v1.joblib")
        created = 0

        existing_keys = set(
            self.db.execute(select(AnomalyAlert.pharmacy_id, AnomalyAlert.medicine_id, AnomalyAlert.event_date)).all()
        )

        # Group by (pharmacy_id, medicine_id) to compute observable rolling sales z-scores
        grouped: Dict[tuple[int, int], List[StockMovement]] = {}
        for m in movs:
            grouped.setdefault((m.pharmacy_id, m.medicine_id), []).append(m)

        candidates = []
        feat_rows = []
        for (pid, mid), rows in grouped.items():
            deltas = [max(0, -r.quantity_delta) for r in rows]
            for i, r in enumerate(rows):
                ev_date = r.recorded_at.date()
                if (pid, mid, ev_date) in existing_keys:
                    continue

                flags: List[str] = []
                if r.opening_stock >= 8 and r.closing_stock == 0 and abs(r.quantity_delta) >= 8:
                    flags.append("sudden_zero_stock")

                if r.opening_stock > 0 and r.closing_stock >= 8 * r.opening_stock and r.closing_stock - r.opening_stock >= 20:
                    flags.append("extreme_stock_jump")

                hist = deltas[max(0, i - 14) : i]
                z = 0.0
                if len(hist) >= 3:
                    mu = float(np.mean(hist))
                    sd = max(1.0, float(np.std(hist)))
                    z = (deltas[i] - mu) / sd
                    if z >= 4.0:
                        flags.append("unusual_demand_drop")

                expected = max(0.0, float(r.opening_stock))
                ratio = (r.closing_stock + 1.0) / (expected + 1.0)
                candidates.append((pid, mid, ev_date, flags, z))
                feat_rows.append([
                    0.0,
                    0.0,
                    ratio,
                    z,
                    float("sudden_zero_stock" in flags),
                    float("extreme_stock_jump" in flags),
                    float(deltas[i]),
                ])

        if not candidates:
            return 0

        iforest_flags = [False] * len(candidates)
        iforest_scores = [0.0] * len(candidates)
        if bundle is not None:
            xs = bundle["scaler"].transform(np.asarray(feat_rows, dtype=float))
            iforest_scores = (-bundle["iforest"].decision_function(xs)).tolist()
            iforest_flags = [p == -1 for p in bundle["iforest"].predict(xs)]

        for (pid, mid, ev_date, flags, z), is_if, sc in zip(candidates, iforest_flags, iforest_scores):
            if flags or is_if:
                if is_if and "iforest_outlier" not in flags:
                    flags.append("iforest_outlier")
                sev = (
                    AlertSeverity.HIGH
                    if ("sudden_zero_stock" in flags or "extreme_stock_jump" in flags or z >= 5.0)
                    else AlertSeverity.MEDIUM
                )
                self.db.add(
                    AnomalyAlert(
                        pharmacy_id=pid,
                        medicine_id=mid,
                        event_date=ev_date,
                        anomaly_score=round(max(float(sc), z / 5.0, 0.5), 4),
                        rule_flags=", ".join(flags),
                        severity=sev,
                        review_status=ReviewStatus.PENDING,
                    )
                )
                existing_keys.add((pid, mid, ev_date))
                created += 1

        if created > 0:
            self.db.commit()
        return created

    def list_anomalies(
        self,
        user: User,
        pharmacy_id: Optional[int] = None,
        review_status: Optional[ReviewStatus] = None,
        limit: int = 50,
    ) -> List[AnomalyAlertResponse]:
        """List anomaly alerts scoped to owner's pharmacy (or all/filtered for admin)."""
        target_pid = pharmacy_id
        if user.role == UserRole.PHARMACY_OWNER:
            pharm = self.pharmacies.get_by_owner(user.id)
            if pharm is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found for owner.")
            target_pid = pharm.id

        stmt = (
            select(AnomalyAlert)
            .options(joinedload(AnomalyAlert.pharmacy), joinedload(AnomalyAlert.medicine))
            .order_by(desc(AnomalyAlert.event_date), desc(AnomalyAlert.id))
            .limit(limit)
        )
        if target_pid is not None:
            stmt = stmt.where(AnomalyAlert.pharmacy_id == target_pid)
        if review_status is not None:
            stmt = stmt.where(AnomalyAlert.review_status == review_status)

        rows = list(self.db.execute(stmt).unique().scalars().all())
        return [
            AnomalyAlertResponse(
                id=a.id,
                pharmacy_id=a.pharmacy_id,
                pharmacy_name=a.pharmacy.name,
                medicine_id=a.medicine_id,
                brand_name=a.medicine.brand_name,
                event_date=a.event_date,
                anomaly_score=a.anomaly_score,
                rule_flags=a.rule_flags,
                severity=a.severity,
                review_status=a.review_status,
                notes=a.notes,
                created_at=a.created_at,
            )
            for a in rows
        ]

    def review_anomaly(self, user: User, alert_id: int, payload: AnomalyReviewRequest) -> AnomalyAlertResponse:
        """Update anomaly alert review status (confirmed/dismissed) with ownership enforcement."""
        alert = (
            self.db.execute(
                select(AnomalyAlert)
                .options(joinedload(AnomalyAlert.pharmacy), joinedload(AnomalyAlert.medicine))
                .where(AnomalyAlert.id == alert_id)
            )
            .unique()
            .scalar_one_or_none()
        )
        if alert is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anomaly alert not found.")

        if user.role == UserRole.PHARMACY_OWNER:
            pharm = self.pharmacies.get_by_owner(user.id)
            if pharm is None or alert.pharmacy_id != pharm.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this alert.")

        alert.review_status = payload.review_status
        if payload.notes is not None:
            alert.notes = payload.notes.strip()
        self.db.commit()
        self.db.refresh(alert)
        return AnomalyAlertResponse(
            id=alert.id,
            pharmacy_id=alert.pharmacy_id,
            pharmacy_name=alert.pharmacy.name,
            medicine_id=alert.medicine_id,
            brand_name=alert.medicine.brand_name,
            event_date=alert.event_date,
            anomaly_score=alert.anomaly_score,
            rule_flags=alert.rule_flags,
            severity=alert.severity,
            review_status=alert.review_status,
            notes=alert.notes,
            created_at=alert.created_at,
        )

    def list_shortage_risks(
        self,
        region: Optional[str] = None,
        risk_level: Optional[RiskLevel] = None,
        molecule: Optional[str] = None,
        limit: int = 50,
    ) -> ShortageListResponse:
        """Return regional per-molecule shortage risk indicators (never a guarantee)."""
        stmt = select(ShortageRiskScore).order_by(desc(ShortageRiskScore.risk_score), ShortageRiskScore.region)
        if region:
            stmt = stmt.where(ShortageRiskScore.region.ilike(region.strip()))
        if risk_level is not None:
            stmt = stmt.where(ShortageRiskScore.risk_level == risk_level)
        if molecule:
            stmt = stmt.where(ShortageRiskScore.molecule.ilike(f"%{molecule.strip()}%"))

        rows = list(self.db.execute(stmt.limit(limit)).scalars().all())
        items = [
            ShortageRiskItem(
                id=r.id,
                week_start=r.week_start,
                region=r.region,
                molecule=r.molecule,
                category=r.category,
                risk_score=r.risk_score,
                risk_level=r.risk_level,
                avg_days_of_cover=r.avg_days_of_cover,
                sku_stockout_share=r.sku_stockout_share,
                unavailable_search_share=r.unavailable_search_share,
                is_prediction=True,
            )
            for r in rows
        ]
        return ShortageListResponse(items=items, total=len(items))

    def get_metrics(self) -> MlMetricsResponse:
        """Return saved offline ML evaluation metrics from /ml/reports/."""
        return MlMetricsResponse(
            forecast=self._load_json_safe("forecast_metrics.json"),
            anomaly=self._load_json_safe("anomaly_metrics.json"),
            shortage=self._load_json_safe("shortage_metrics.json"),
            search=self._load_json_safe("search_benchmark.json"),
        )
