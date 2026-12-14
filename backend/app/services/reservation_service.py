"""Reservation workflow state machine: requested -> accepted/rejected/expired -> completed."""

from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import MovementType, ReservationStatus, VerificationStatus
from app.models.inventory import StockMovement
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.pharmacy_repository import PharmacyRepository
from app.repositories.reservation_repository import ReservationRepository
from app.schemas.reservation import (
    ReservationCreateRequest,
    ReservationListResponse,
    ReservationResponse,
)
from app.services.availability_service import haversine_km

RESERVATION_EXPIRY_HOURS = 2

_STATUS_NOTES: Dict[ReservationStatus, str] = {
    ReservationStatus.REQUESTED: "Awaiting pharmacy confirmation — not yet confirmed.",
    ReservationStatus.ACCEPTED: "Confirmed by pharmacy — hold active for pickup.",
    ReservationStatus.REJECTED: "Reservation was declined or cancelled.",
    ReservationStatus.COMPLETED: "Completed — medicine picked up and inventory updated.",
    ReservationStatus.EXPIRED: "Expired — pharmacy did not respond before hold window closed.",
}


def _to_naive_or_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class ReservationService:
    """Enforces the two-step reservation workflow and transactional stock update on completion."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ReservationRepository(db)
        self.inv_repo = InventoryRepository(db)
        self.pharm_repo = PharmacyRepository(db)

    def _serialize(self, res: Reservation, price_override: Optional[float] = None) -> ReservationResponse:
        price = price_override
        if price is None:
            inv = self.inv_repo.get_by_pharmacy_and_medicine(res.pharmacy_id, res.medicine_id)
            price = inv.selling_price_inr if inv else res.medicine.mrp_inr

        return ReservationResponse(
            id=res.id,
            customer_id=res.customer_id,
            customer_name=res.customer.full_name,
            pharmacy_id=res.pharmacy_id,
            pharmacy_name=res.pharmacy.name,
            pharmacy_locality=res.pharmacy.locality,
            pharmacy_city=res.pharmacy.city,
            medicine_id=res.medicine_id,
            brand_name=res.medicine.brand_name,
            generic_name=res.medicine.generic_name,
            strength=res.medicine.strength,
            selling_price_inr=price,
            quantity=res.quantity,
            status=res.status,
            status_detail=res.status_detail,
            confirmation_note=_STATUS_NOTES[res.status],
            distance_km=res.distance_km,
            requested_at=res.requested_at,
            responded_at=res.responded_at,
            completed_at=res.completed_at,
            expires_at=res.expires_at,
        )

    def create_reservation(self, customer: User, payload: ReservationCreateRequest) -> ReservationResponse:
        """Create a pending reservation request without deducting or confirming stock yet."""
        pharmacy = self.pharm_repo.get_by_id(payload.pharmacy_id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found.")

        medicine = self.inv_repo.get_medicine_by_id(payload.medicine_id)
        if medicine is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found.")

        inv_item = self.inv_repo.get_by_pharmacy_and_medicine(pharmacy.id, medicine.id)
        if inv_item is None or inv_item.quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This medicine is currently out of stock at the selected pharmacy.",
            )
        if inv_item.quantity < payload.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Requested quantity ({payload.quantity}) exceeds reported stock ({inv_item.quantity}).",
            )

        lat = payload.customer_lat if payload.customer_lat is not None else customer.latitude
        lng = payload.customer_lng if payload.customer_lng is not None else customer.longitude
        dist = haversine_km(lat, lng, pharmacy.latitude, pharmacy.longitude) if (lat is not None and lng is not None) else None

        now = datetime.now(timezone.utc)
        res = Reservation(
            customer_id=customer.id,
            pharmacy_id=pharmacy.id,
            medicine_id=medicine.id,
            quantity=payload.quantity,
            status=ReservationStatus.REQUESTED,
            status_detail="awaiting_pharmacy_confirmation",
            distance_km=dist,
            requested_at=now,
            expires_at=now + timedelta(hours=RESERVATION_EXPIRY_HOURS),
        )
        self.repo.create(res)
        self.db.commit()
        created = self.repo.get_by_id(res.id)
        return self._serialize(created, price_override=inv_item.selling_price_inr)  # type: ignore[arg-type]

    def list_customer_reservations(
        self, customer: User, status_filter: Optional[ReservationStatus] = None
    ) -> ReservationListResponse:
        now = datetime.now(timezone.utc)
        if self.repo.expire_overdue_requests(now) > 0:
            self.db.commit()
        rows = self.repo.list_for_customer(customer.id, status_filter=status_filter)
        return ReservationListResponse(items=[self._serialize(r) for r in rows], total=len(rows))

    def list_pharmacy_reservations(
        self, owner: User, status_filter: Optional[ReservationStatus] = None
    ) -> ReservationListResponse:
        pharmacy = self.pharm_repo.get_by_owner(owner.id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found for owner.")
        now = datetime.now(timezone.utc)
        if self.repo.expire_overdue_requests(now) > 0:
            self.db.commit()
        rows = self.repo.list_for_pharmacy(pharmacy.id, status_filter=status_filter)
        return ReservationListResponse(items=[self._serialize(r) for r in rows], total=len(rows))

    def _get_owned_reservation(self, owner: User, reservation_id: int) -> Reservation:
        pharmacy = self.pharm_repo.get_by_owner(owner.id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found for owner.")
        res = self.repo.get_by_id(reservation_id)
        if res is None or res.pharmacy_id != pharmacy.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found.")
        return res

    def accept_reservation(self, owner: User, reservation_id: int) -> ReservationResponse:
        """Pharmacy confirms availability and accepts the customer's reservation."""
        res = self._get_owned_reservation(owner, reservation_id)
        now = datetime.now(timezone.utc)
        exp = _to_naive_or_utc(res.expires_at)

        if res.status == ReservationStatus.REQUESTED and exp is not None and exp < now:
            res.status = ReservationStatus.EXPIRED
            res.status_detail = "no_response_expired"
            self.db.commit()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Reservation request has expired.")

        if res.status != ReservationStatus.REQUESTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot accept reservation in state '{res.status.value}'.",
            )

        inv_item = self.inv_repo.get_by_pharmacy_and_medicine(res.pharmacy_id, res.medicine_id)
        if inv_item is None or inv_item.quantity < res.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Insufficient inventory to accept this reservation.",
            )

        res.status = ReservationStatus.ACCEPTED
        res.status_detail = "accepted_by_pharmacy"
        res.responded_at = now
        self.db.commit()
        return self._serialize(self.repo.get_by_id(res.id), price_override=inv_item.selling_price_inr)  # type: ignore[arg-type]

    def reject_reservation(self, owner: User, reservation_id: int, reason: str) -> ReservationResponse:
        """Pharmacy declines a pending reservation request."""
        res = self._get_owned_reservation(owner, reservation_id)
        if res.status != ReservationStatus.REQUESTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot reject reservation in state '{res.status.value}'.",
            )

        res.status = ReservationStatus.REJECTED
        res.status_detail = reason.strip()
        res.responded_at = datetime.now(timezone.utc)
        self.db.commit()
        return self._serialize(self.repo.get_by_id(res.id))  # type: ignore[arg-type]

    def complete_reservation(self, owner: User, reservation_id: int) -> ReservationResponse:
        """Mark an accepted reservation completed and decrement inventory + log stock movement."""
        res = self._get_owned_reservation(owner, reservation_id)
        if res.status != ReservationStatus.ACCEPTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only accepted reservations can be completed.",
            )

        inv_item = self.inv_repo.get_by_pharmacy_and_medicine(res.pharmacy_id, res.medicine_id)
        if inv_item is None or inv_item.quantity < res.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Insufficient inventory remaining to complete this reservation.",
            )

        now = datetime.now(timezone.utc)
        opening = inv_item.quantity
        closing = opening - res.quantity
        inv_item.quantity = closing
        inv_item.last_updated = now
        inv_item.verification_status = VerificationStatus.VERIFIED

        self.db.add(
            StockMovement(
                pharmacy_id=res.pharmacy_id,
                medicine_id=res.medicine_id,
                movement_type=MovementType.RESERVATION_COMPLETE,
                quantity_delta=-res.quantity,
                opening_stock=opening,
                closing_stock=closing,
                source=f"reservation:{res.id}",
                recorded_at=now,
            )
        )

        res.status = ReservationStatus.COMPLETED
        res.status_detail = "completed"
        res.completed_at = now
        self.db.commit()
        return self._serialize(self.repo.get_by_id(res.id), price_override=inv_item.selling_price_inr)  # type: ignore[arg-type]

    def cancel_reservation(self, customer: User, reservation_id: int) -> ReservationResponse:
        """Allow the requesting customer to cancel a pending reservation."""
        res = self.repo.get_by_id(reservation_id)
        if res is None or res.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found.")
        if res.status != ReservationStatus.REQUESTED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only pending requested reservations can be cancelled.",
            )

        res.status = ReservationStatus.REJECTED
        res.status_detail = "cancelled_by_customer"
        res.responded_at = datetime.now(timezone.utc)
        self.db.commit()
        return self._serialize(self.repo.get_by_id(res.id))  # type: ignore[arg-type]
