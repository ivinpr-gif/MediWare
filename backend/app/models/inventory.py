"""Inventory and stock movement audit ORM models."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import MovementType, VerificationStatus

if TYPE_CHECKING:
    from app.models.medicine import Medicine
    from app.models.pharmacy import Pharmacy


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InventoryItem(Base):
    """Current medicine stock snapshot for a pharmacy."""

    __tablename__ = "inventory_items"
    __table_args__ = (UniqueConstraint("pharmacy_id", "medicine_id", name="uq_pharmacy_medicine"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pharmacy_id: Mapped[int] = mapped_column(
        ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True, nullable=False
    )
    medicine_id: Mapped[int] = mapped_column(
        ForeignKey("medicines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mrp_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    selling_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=24),
        default=VerificationStatus.VERIFIED,
        nullable=False,
    )

    pharmacy: Mapped["Pharmacy"] = relationship(back_populates="inventory_items")
    medicine: Mapped["Medicine"] = relationship(back_populates="inventory_items")


class StockMovement(Base):
    """Immutable audit log of every stock change for demand forecasting & anomaly ML."""

    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pharmacy_id: Mapped[int] = mapped_column(
        ForeignKey("pharmacies.id", ondelete="CASCADE"), index=True, nullable=False
    )
    medicine_id: Mapped[int] = mapped_column(
        ForeignKey("medicines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    movement_type: Mapped[MovementType] = mapped_column(
        Enum(MovementType, native_enum=False, length=32),
        nullable=False,
    )
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    opening_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    closing_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    gt_anomaly_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )

    pharmacy: Mapped["Pharmacy"] = relationship(back_populates="stock_movements")
    medicine: Mapped["Medicine"] = relationship(back_populates="stock_movements")
