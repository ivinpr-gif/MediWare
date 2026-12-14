"""Aggregation service for Pharmacy and Admin analytics dashboards."""

from typing import Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.analytics import AnomalyAlert, SearchLog, ShortageRiskScore
from app.models.enums import ReservationStatus, ReviewStatus, UserRole, VerificationStatus
from app.models.inventory import InventoryItem
from app.models.pharmacy import Pharmacy
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.pharmacy_repository import PharmacyRepository
from app.schemas.dashboard import (
    AdminOverviewResponse,
    AdminPharmacyRow,
    AdminUserRow,
    CategoryStockStat,
    LocalityAvailabilityStat,
    LowStockItemSummary,
    PharmacyDashboardResponse,
    SearchTrendItem,
    ShortageSummaryItem,
)
from app.schemas.pharmacy import PharmacyResponse
from app.services.inventory_service import compute_verification_status


class DashboardService:
    """Aggregates operational metrics for Pharmacy owners and Administrators."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.pharmacies = PharmacyRepository(db)

    def get_pharmacy_dashboard(self, owner: User, low_stock_threshold: int = 10) -> PharmacyDashboardResponse:
        pharmacy = self.pharmacies.get_by_owner(owner.id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found for owner.")

        items = list(
            self.db.execute(
                select(InventoryItem)
                .options(joinedload(InventoryItem.medicine))
                .where(InventoryItem.pharmacy_id == pharmacy.id)
                .order_by(InventoryItem.quantity.asc(), InventoryItem.id.asc())
            )
            .unique()
            .scalars()
            .all()
        )

        total_units = sum(i.quantity for i in items)
        low_stock_rows: List[LowStockItemSummary] = []
        stale_count = 0
        cat_map: Dict[str, Dict[str, int]] = {}

        for item in items:
            vstatus = compute_verification_status(item.last_updated)
            if vstatus != VerificationStatus.VERIFIED:
                stale_count += 1
            cat = item.medicine.category or "General / Other"
            entry = cat_map.setdefault(cat, {"sku_count": 0, "total_units": 0})
            entry["sku_count"] += 1
            entry["total_units"] += item.quantity

            if item.quantity <= low_stock_threshold and len(low_stock_rows) < 12:
                low_stock_rows.append(
                    LowStockItemSummary(
                        id=item.id,
                        medicine_id=item.medicine_id,
                        brand_name=item.medicine.brand_name,
                        generic_name=item.medicine.generic_name,
                        quantity=item.quantity,
                        selling_price_inr=item.selling_price_inr,
                        verification_status=vstatus,
                        last_updated=item.last_updated,
                    )
                )

        pending_res = self.db.execute(
            select(func.count(Reservation.id)).where(
                Reservation.pharmacy_id == pharmacy.id,
                Reservation.status == ReservationStatus.REQUESTED,
            )
        ).scalar_one()

        pending_anom = self.db.execute(
            select(func.count(AnomalyAlert.id)).where(
                AnomalyAlert.pharmacy_id == pharmacy.id,
                AnomalyAlert.review_status == ReviewStatus.PENDING,
            )
        ).scalar_one()

        cat_stats = [
            CategoryStockStat(category=c, sku_count=v["sku_count"], total_units=v["total_units"])
            for c, v in sorted(cat_map.items(), key=lambda kv: kv[1]["total_units"], reverse=True)
        ][:10]

        low_stock_total = sum(1 for i in items if i.quantity <= low_stock_threshold)

        return PharmacyDashboardResponse(
            pharmacy=PharmacyResponse.model_validate(pharmacy),
            total_skus=len(items),
            total_units=total_units,
            low_stock_count=low_stock_total,
            stale_or_unverified_count=stale_count,
            pending_reservations_count=int(pending_res),
            pending_anomalies_count=int(pending_anom),
            stock_by_category=cat_stats,
            low_stock_items=low_stock_rows,
        )

    def get_admin_overview(self) -> AdminOverviewResponse:
        total_users = int(self.db.execute(select(func.count(User.id))).scalar_one())
        total_pharmacies = int(self.db.execute(select(func.count(Pharmacy.id))).scalar_one())
        verified_pharmacies = int(
            self.db.execute(select(func.count(Pharmacy.id)).where(Pharmacy.is_verified.is_(True))).scalar_one()
        )
        total_inv = int(self.db.execute(select(func.count(InventoryItem.id))).scalar_one())
        total_searches = int(self.db.execute(select(func.count(SearchLog.id))).scalar_one())
        pending_anomalies = int(
            self.db.execute(
                select(func.count(AnomalyAlert.id)).where(AnomalyAlert.review_status == ReviewStatus.PENDING)
            ).scalar_one()
        )

        # Locality availability aggregation
        pharms = list(self.db.execute(select(Pharmacy)).scalars().all())
        pharm_loc = {p.id: (p.city, p.locality) for p in pharms}
        loc_stats: Dict[tuple[str, str], Dict[str, int]] = {}
        for p in pharms:
            loc_stats.setdefault(
                (p.city, p.locality), {"pharmacies": 0, "stocked": 0, "oos": 0, "verified": 0}
            )["pharmacies"] += 1

        inv_rows = self.db.execute(
            select(InventoryItem.pharmacy_id, InventoryItem.quantity, InventoryItem.verification_status)
        ).all()
        for pid, qty, vstat in inv_rows:
            loc = pharm_loc.get(pid)
            if not loc:
                continue
            bucket = loc_stats[loc]
            if qty > 0:
                bucket["stocked"] += 1
                if vstat == VerificationStatus.VERIFIED:
                    bucket["verified"] += 1
            else:
                bucket["oos"] += 1

        availability_by_locality = [
            LocalityAvailabilityStat(
                city=city,
                locality=locality,
                pharmacy_count=v["pharmacies"],
                stocked_items=v["stocked"],
                out_of_stock_items=v["oos"],
                confirmed_ratio=round(v["verified"] / max(1, v["stocked"]), 3),
            )
            for (city, locality), v in sorted(
                loc_stats.items(), key=lambda kv: kv[1]["stocked"], reverse=True
            )
        ][:15]

        # Search trends (most searched & commonly unavailable)
        logs = self.db.execute(
            select(SearchLog.matched_query, SearchLog.query_text, SearchLog.result_status)
        ).all()
        query_counts: Dict[str, Dict[str, int]] = {}
        for mq, qt, rstat in logs:
            term = (mq or qt or "").strip().lower()
            if not term:
                continue
            entry = query_counts.setdefault(term, {"total": 0, "unavail": 0})
            entry["total"] += 1
            if rstat == "unavailable":
                entry["unavail"] += 1

        trend_list = [
            SearchTrendItem(
                query=k.title(),
                total_searches=v["total"],
                unavailable_searches=v["unavail"],
                unavailable_share=round(v["unavail"] / max(1, v["total"]), 3),
            )
            for k, v in query_counts.items()
        ]
        most_searched = sorted(trend_list, key=lambda x: x.total_searches, reverse=True)[:10]
        commonly_unavailable = sorted(
            [t for t in trend_list if t.unavailable_searches > 0],
            key=lambda x: (x.unavailable_searches, x.unavailable_share),
            reverse=True,
        )[:10]

        shortages = list(
            self.db.execute(
                select(ShortageRiskScore).order_by(desc(ShortageRiskScore.risk_score)).limit(12)
            )
            .scalars()
            .all()
        )
        shortage_trends = [
            ShortageSummaryItem(
                region=s.region,
                molecule=s.molecule,
                category=s.category,
                risk_score=s.risk_score,
                risk_level=s.risk_level,
                week_start=s.week_start,
                is_prediction=True,
            )
            for s in shortages
        ]

        return AdminOverviewResponse(
            total_users=total_users,
            total_pharmacies=total_pharmacies,
            verified_pharmacies=verified_pharmacies,
            total_inventory_items=total_inv,
            total_searches=total_searches,
            pending_anomalies=pending_anomalies,
            availability_by_locality=availability_by_locality,
            most_searched_medicines=most_searched,
            commonly_unavailable_medicines=commonly_unavailable,
            shortage_trends=shortage_trends,
        )

    def list_admin_pharmacies(self, limit: int = 100) -> List[AdminPharmacyRow]:
        rows = list(
            self.db.execute(
                select(Pharmacy).options(joinedload(Pharmacy.owner)).order_by(Pharmacy.id).limit(limit)
            )
            .unique()
            .scalars()
            .all()
        )
        inv_counts = dict(
            self.db.execute(
                select(InventoryItem.pharmacy_id, func.count(InventoryItem.id)).group_by(InventoryItem.pharmacy_id)
            ).all()
        )
        return [
            AdminPharmacyRow(
                id=p.id,
                name=p.name,
                owner_email=p.owner.email,
                city=p.city,
                locality=p.locality,
                size_tier=p.size_tier,
                is_verified=p.is_verified,
                inventory_count=int(inv_counts.get(p.id, 0)),
                created_at=p.created_at,
            )
            for p in rows
        ]

    def list_admin_users(
        self, role: Optional[UserRole] = None, q: Optional[str] = None, limit: int = 100
    ) -> List[AdminUserRow]:
        stmt = select(User).order_by(User.id.asc()).limit(limit)
        if role is not None:
            stmt = stmt.where(User.role == role)
        if q and q.strip():
            pat = f"%{q.strip()}%"
            stmt = stmt.where((User.email.ilike(pat)) | (User.full_name.ilike(pat)))
        rows = list(self.db.execute(stmt).scalars().all())
        return [
            AdminUserRow(
                id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=u.role,
                city=u.city,
                is_active=u.is_active,
                created_at=u.created_at,
            )
            for u in rows
        ]

    def set_user_active(self, admin_user: User, target_user_id: int, is_active: bool) -> AdminUserRow:
        if admin_user.id == target_user_id and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot deactivate their own account.",
            )
        target = self.db.execute(select(User).where(User.id == target_user_id)).scalar_one_or_none()
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        target.is_active = is_active
        self.db.commit()
        self.db.refresh(target)
        return AdminUserRow(
            id=target.id,
            email=target.email,
            full_name=target.full_name,
            role=target.role,
            city=target.city,
            is_active=target.is_active,
            created_at=target.created_at,
        )
