"""Pharmacy registration and profile business logic."""

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.repositories.pharmacy_repository import PharmacyRepository
from app.schemas.pharmacy import PharmacyCreate, PharmacyResponse


class PharmacyService:
    """Manages pharmacy onboarding, lookup, and verification."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.pharmacies = PharmacyRepository(db)

    def register_pharmacy(self, owner: User, payload: PharmacyCreate) -> PharmacyResponse:
        """Create a pharmacy profile for an authenticated pharmacy_owner."""
        existing = self.pharmacies.get_by_owner(owner.id)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This owner already has a registered pharmacy.",
            )

        pharmacy = Pharmacy(
            owner_id=owner.id,
            name=payload.name.strip(),
            city=payload.city.strip(),
            locality=payload.locality.strip(),
            address=payload.address.strip() if payload.address else None,
            latitude=payload.latitude,
            longitude=payload.longitude,
            size_tier=payload.size_tier,
            is_verified=False,
        )
        self.pharmacies.create(pharmacy)
        self.db.commit()
        self.db.refresh(pharmacy)
        return PharmacyResponse.model_validate(pharmacy)

    def get_pharmacy(self, pharmacy_id: int) -> PharmacyResponse:
        """Fetch public pharmacy profile by ID."""
        pharmacy = self.pharmacies.get_by_id(pharmacy_id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found.")
        return PharmacyResponse.model_validate(pharmacy)

    def list_pharmacies(self, city: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[PharmacyResponse]:
        """List registered pharmacies with optional city filter."""
        rows = self.pharmacies.list_all(city=city, limit=limit, offset=offset)
        return [PharmacyResponse.model_validate(row) for row in rows]

    def set_verified(self, pharmacy_id: int, is_verified: bool) -> PharmacyResponse:
        """Admin action to verify or unverify a pharmacy."""
        pharmacy = self.pharmacies.get_by_id(pharmacy_id)
        if pharmacy is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found.")
        pharmacy.is_verified = is_verified
        self.db.commit()
        self.db.refresh(pharmacy)
        return PharmacyResponse.model_validate(pharmacy)
