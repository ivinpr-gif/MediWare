"""Data-access repository for medicines, inventory items, and stock movements."""

from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import InventoryItem, StockMovement
from app.models.medicine import Medicine
from app.services.catalog_cleaner import normalize_text


class InventoryRepository:
    """Encapsulates queries for catalogue lookup, pharmacy inventory, and stock movements."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_medicines(
        self,
        q: Optional[str] = None,
        category: Optional[str] = None,
        in_universe_only: bool = False,
        limit: int = 25,
        offset: int = 0,
    ) -> Tuple[List[Medicine], int]:
        stmt = select(Medicine).where(Medicine.is_discontinued.is_(False))
        count_stmt = select(func.count(Medicine.id)).where(Medicine.is_discontinued.is_(False))

        if in_universe_only:
            stmt = stmt.where(Medicine.in_inventory_universe.is_(True))
            count_stmt = count_stmt.where(Medicine.in_inventory_universe.is_(True))

        if category:
            stmt = stmt.where(Medicine.category.ilike(category.strip()))
            count_stmt = count_stmt.where(Medicine.category.ilike(category.strip()))

        if q and q.strip():
            norm_q = normalize_text(q)
            pattern = f"%{norm_q}%"
            raw_pattern = f"%{q.strip()}%"
            cond = or_(
                Medicine.normalized_name.like(pattern),
                Medicine.brand_name.ilike(raw_pattern),
                Medicine.generic_name.ilike(raw_pattern),
            )
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        total = self.db.execute(count_stmt).scalar_one()
        stmt = stmt.order_by(Medicine.in_inventory_universe.desc(), Medicine.brand_name).offset(offset).limit(limit)
        items = list(self.db.execute(stmt).scalars().all())
        return items, total

    def get_medicine_by_id(self, medicine_id: int) -> Optional[Medicine]:
        return self.db.execute(select(Medicine).where(Medicine.id == medicine_id)).scalar_one_or_none()

    def get_medicine_by_source_id(self, source_product_id: int) -> Optional[Medicine]:
        return self.db.execute(
            select(Medicine).where(Medicine.source_product_id == source_product_id)
        ).scalar_one_or_none()

    def get_medicine_by_brand(self, brand_name: str) -> Optional[Medicine]:
        norm = normalize_text(brand_name)
        return self.db.execute(
            select(Medicine)
            .where(or_(Medicine.brand_name.ilike(brand_name.strip()), Medicine.normalized_name == norm))
            .order_by(Medicine.in_inventory_universe.desc())
            .limit(1)
        ).scalar_one_or_none()

    def list_inventory(
        self,
        pharmacy_id: int,
        q: Optional[str] = None,
        low_stock_threshold: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[InventoryItem], int]:
        stmt = (
            select(InventoryItem)
            .join(InventoryItem.medicine)
            .options(joinedload(InventoryItem.medicine), joinedload(InventoryItem.pharmacy))
            .where(InventoryItem.pharmacy_id == pharmacy_id)
        )
        count_stmt = (
            select(func.count(InventoryItem.id))
            .join(InventoryItem.medicine)
            .where(InventoryItem.pharmacy_id == pharmacy_id)
        )

        if q and q.strip():
            raw_pattern = f"%{q.strip()}%"
            cond = or_(
                Medicine.brand_name.ilike(raw_pattern),
                Medicine.generic_name.ilike(raw_pattern),
                Medicine.category.ilike(raw_pattern),
            )
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        if low_stock_threshold is not None:
            stmt = stmt.where(InventoryItem.quantity <= low_stock_threshold)
            count_stmt = count_stmt.where(InventoryItem.quantity <= low_stock_threshold)

        total = self.db.execute(count_stmt).scalar_one()
        stmt = stmt.order_by(InventoryItem.last_updated.desc(), InventoryItem.id).offset(offset).limit(limit)
        items = list(self.db.execute(stmt).unique().scalars().all())
        return items, total

    def get_inventory_item(self, item_id: int) -> Optional[InventoryItem]:
        stmt = (
            select(InventoryItem)
            .options(joinedload(InventoryItem.medicine), joinedload(InventoryItem.pharmacy))
            .where(InventoryItem.id == item_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_by_pharmacy_and_medicine(self, pharmacy_id: int, medicine_id: int) -> Optional[InventoryItem]:
        stmt = (
            select(InventoryItem)
            .options(joinedload(InventoryItem.medicine), joinedload(InventoryItem.pharmacy))
            .where(InventoryItem.pharmacy_id == pharmacy_id, InventoryItem.medicine_id == medicine_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def list_stock_movements(
        self,
        pharmacy_id: int,
        medicine_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[StockMovement]:
        stmt = (
            select(StockMovement)
            .options(joinedload(StockMovement.medicine))
            .where(StockMovement.pharmacy_id == pharmacy_id)
        )
        if medicine_id is not None:
            stmt = stmt.where(StockMovement.medicine_id == medicine_id)
        stmt = stmt.order_by(StockMovement.recorded_at.desc(), StockMovement.id.desc()).limit(limit)
        return list(self.db.execute(stmt).unique().scalars().all())
