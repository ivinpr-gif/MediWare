"""Medicine catalogue ORM model."""

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.analytics import AnomalyAlert, SearchLog
    from app.models.inventory import InventoryItem, StockMovement
    from app.models.reservation import Reservation


class Medicine(Base):
    """Cleaned medicine catalogue entry (derived from indian_pharmaceutical_products_clean.csv)."""

    __tablename__ = "medicines"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_product_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True, index=True, nullable=True)
    brand_name: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(350), index=True, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(250), nullable=False)
    dosage_form: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    pack_size: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pack_unit: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    mrp_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    generic_name: Mapped[Optional[str]] = mapped_column(String(250), index=True, nullable=True)
    strength: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    num_active_ingredients: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    therapeutic_class: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(120), index=True, nullable=True)
    composition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_discontinued: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    in_inventory_universe: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)

    inventory_items: Mapped[List["InventoryItem"]] = relationship(back_populates="medicine")
    stock_movements: Mapped[List["StockMovement"]] = relationship(back_populates="medicine")
    reservations: Mapped[List["Reservation"]] = relationship(back_populates="medicine")
    search_logs: Mapped[List["SearchLog"]] = relationship(back_populates="matched_medicine")
    anomaly_alerts: Mapped[List["AnomalyAlert"]] = relationship(back_populates="medicine")
