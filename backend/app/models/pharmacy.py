"""Pharmacy ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import SizeTier

if TYPE_CHECKING:
    from app.models.analytics import AnomalyAlert
    from app.models.inventory import InventoryItem, StockMovement
    from app.models.reservation import Reservation
    from app.models.user import User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Pharmacy(Base):
    """Registered pharmacy store with geolocation coordinates."""

    __tablename__ = "pharmacies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    city: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    locality: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    size_tier: Mapped[SizeTier] = mapped_column(
        Enum(SizeTier, native_enum=False, length=16),
        default=SizeTier.MEDIUM,
        nullable=False,
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    owner: Mapped["User"] = relationship(back_populates="pharmacies")
    inventory_items: Mapped[List["InventoryItem"]] = relationship(
        back_populates="pharmacy", cascade="all, delete-orphan"
    )
    stock_movements: Mapped[List["StockMovement"]] = relationship(back_populates="pharmacy")
    reservations: Mapped[List["Reservation"]] = relationship(back_populates="pharmacy")
    anomaly_alerts: Mapped[List["AnomalyAlert"]] = relationship(back_populates="pharmacy")
