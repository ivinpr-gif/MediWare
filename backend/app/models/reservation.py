"""Reservation ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ReservationStatus

if TYPE_CHECKING:
    from app.models.medicine import Medicine
    from app.models.pharmacy import Pharmacy
    from app.models.user import User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Reservation(Base):
    """Customer medicine reservation lifecycle (not confirmed until pharmacy accepts)."""

    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pharmacy_id: Mapped[int] = mapped_column(
        ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True, nullable=False
    )
    medicine_id: Mapped[int] = mapped_column(
        ForeignKey("medicines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[ReservationStatus] = mapped_column(
        Enum(ReservationStatus, native_enum=False, length=24),
        default=ReservationStatus.REQUESTED,
        index=True,
        nullable=False,
    )
    status_detail: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    distance_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    customer: Mapped["User"] = relationship(back_populates="reservations")
    pharmacy: Mapped["Pharmacy"] = relationship(back_populates="reservations")
    medicine: Mapped["Medicine"] = relationship(back_populates="reservations")
