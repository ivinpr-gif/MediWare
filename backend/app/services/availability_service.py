"""Availability checking with Haversine distance and staleness separation."""

import math
from typing import List, Literal, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.enums import VerificationStatus
from app.models.inventory import InventoryItem
from app.models.medicine import Medicine
from app.schemas.inventory import MedicineSummary
from app.schemas.search import AvailabilityListing, MedicineAvailabilityResponse
from app.services.inventory_service import compute_verification_status

SAFETY_DISCLAIMER = "Please consult a doctor or pharmacist before using any alternative."


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


class AvailabilityService:
    """Computes verified vs. stale/unverified vs. out-of-stock pharmacy availability."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_availability(
        self,
        medicine_id: int,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        radius_km: Optional[float] = None,
        city: Optional[str] = None,
        sort_by: Literal["distance", "price"] = "distance",
    ) -> MedicineAvailabilityResponse:
        medicine = self.db.execute(select(Medicine).where(Medicine.id == medicine_id)).scalar_one_or_none()
        if medicine is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found.")

        rows = (
            self.db.execute(
                select(InventoryItem)
                .options(joinedload(InventoryItem.pharmacy))
                .where(InventoryItem.medicine_id == medicine_id)
            )
            .unique()
            .scalars()
            .all()
        )

        has_coords = lat is not None and lng is not None
        confirmed: List[AvailabilityListing] = []
        stale_unverified: List[AvailabilityListing] = []
        out_of_stock: List[AvailabilityListing] = []

        for item in rows:
            pharm = item.pharmacy
            if city and pharm.city.strip().lower() != city.strip().lower():
                continue

            dist = haversine_km(lat, lng, pharm.latitude, pharm.longitude) if has_coords else None
            if radius_km is not None and dist is not None and dist > radius_km:
                continue

            ver_status = compute_verification_status(item.last_updated)
            listing = AvailabilityListing(
                inventory_item_id=item.id,
                pharmacy_id=pharm.id,
                pharmacy_name=pharm.name,
                city=pharm.city,
                locality=pharm.locality,
                address=pharm.address,
                latitude=pharm.latitude,
                longitude=pharm.longitude,
                is_pharmacy_verified=pharm.is_verified,
                quantity=item.quantity,
                mrp_inr=item.mrp_inr,
                selling_price_inr=item.selling_price_inr,
                expiry_date=item.expiry_date,
                last_updated=item.last_updated,
                verification_status=ver_status,
                distance_km=dist,
            )

            if item.quantity <= 0:
                out_of_stock.append(listing)
            elif ver_status == VerificationStatus.VERIFIED:
                confirmed.append(listing)
            else:
                stale_unverified.append(listing)

        def _sort_key(entry: AvailabilityListing):
            if sort_by == "price":
                return (entry.selling_price_inr, entry.distance_km if entry.distance_km is not None else 9999.0)
            return (entry.distance_km if entry.distance_km is not None else 9999.0, entry.selling_price_inr)

        confirmed.sort(key=_sort_key)
        stale_unverified.sort(key=_sort_key)
        out_of_stock.sort(key=_sort_key)

        settings = get_settings()
        return MedicineAvailabilityResponse(
            medicine=MedicineSummary.model_validate(medicine),
            staleness_threshold_hours=settings.STALE_THRESHOLD_HOURS,
            confirmed_available=confirmed,
            stale_unverified=stale_unverified,
            out_of_stock=out_of_stock,
            safety_notice=SAFETY_DISCLAIMER,
        )
