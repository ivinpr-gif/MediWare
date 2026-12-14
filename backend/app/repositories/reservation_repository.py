"""Data-access repository for Reservation entities."""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.models.enums import ReservationStatus
from app.models.reservation import Reservation


class ReservationRepository:
    """Encapsulates SQLAlchemy queries for customer and pharmacy reservations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def expire_overdue_requests(self, now: datetime) -> int:
        """Mark overdue requested reservations as expired."""
        stmt = (
            update(Reservation)
            .where(
                Reservation.status == ReservationStatus.REQUESTED,
                Reservation.expires_at.is_not(None),
                Reservation.expires_at < now,
            )
            .values(status=ReservationStatus.EXPIRED, status_detail="no_response_expired")
        )
        res = self.db.execute(stmt)
        return int(res.rowcount or 0)

    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        stmt = (
            select(Reservation)
            .options(
                joinedload(Reservation.customer),
                joinedload(Reservation.pharmacy),
                joinedload(Reservation.medicine),
            )
            .where(Reservation.id == reservation_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def list_for_customer(
        self, customer_id: int, status_filter: Optional[ReservationStatus] = None, limit: int = 50
    ) -> List[Reservation]:
        stmt = (
            select(Reservation)
            .options(
                joinedload(Reservation.customer),
                joinedload(Reservation.pharmacy),
                joinedload(Reservation.medicine),
            )
            .where(Reservation.customer_id == customer_id)
        )
        if status_filter is not None:
            stmt = stmt.where(Reservation.status == status_filter)
        stmt = stmt.order_by(Reservation.requested_at.desc(), Reservation.id.desc()).limit(limit)
        return list(self.db.execute(stmt).unique().scalars().all())

    def list_for_pharmacy(
        self, pharmacy_id: int, status_filter: Optional[ReservationStatus] = None, limit: int = 50
    ) -> List[Reservation]:
        stmt = (
            select(Reservation)
            .options(
                joinedload(Reservation.customer),
                joinedload(Reservation.pharmacy),
                joinedload(Reservation.medicine),
            )
            .where(Reservation.pharmacy_id == pharmacy_id)
        )
        if status_filter is not None:
            stmt = stmt.where(Reservation.status == status_filter)
        stmt = stmt.order_by(Reservation.requested_at.desc(), Reservation.id.desc()).limit(limit)
        return list(self.db.execute(stmt).unique().scalars().all())

    def create(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        return reservation
