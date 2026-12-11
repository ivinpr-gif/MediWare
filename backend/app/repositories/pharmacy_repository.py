"""Pharmacy data-access repository."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pharmacy import Pharmacy


class PharmacyRepository:
    """Encapsulates SQLAlchemy queries for Pharmacy entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, pharmacy_id: int) -> Optional[Pharmacy]:
        stmt = select(Pharmacy).where(Pharmacy.id == pharmacy_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_owner(self, owner_id: int) -> Optional[Pharmacy]:
        stmt = select(Pharmacy).where(Pharmacy.owner_id == owner_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_all(self, city: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[Pharmacy]:
        stmt = select(Pharmacy)
        if city:
            stmt = stmt.where(Pharmacy.city.ilike(city.strip()))
        stmt = stmt.order_by(Pharmacy.id).offset(offset).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def create(self, pharmacy: Pharmacy) -> Pharmacy:
        self.db.add(pharmacy)
        self.db.flush()
        return pharmacy
