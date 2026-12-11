"""Pharmacy registration and profile routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.pharmacy import PharmacyCreate, PharmacyResponse
from app.services.pharmacy_service import PharmacyService

router = APIRouter(prefix="/pharmacies", tags=["pharmacies"])


@router.post("", response_model=PharmacyResponse, status_code=status.HTTP_201_CREATED)
def register_pharmacy(
    payload: PharmacyCreate,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> PharmacyResponse:
    """Register a pharmacy profile for the authenticated pharmacy_owner."""
    return PharmacyService(db).register_pharmacy(current_user, payload)


@router.get("", response_model=List[PharmacyResponse])
def list_pharmacies(
    city: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> List[PharmacyResponse]:
    """List pharmacies with optional city filter."""
    return PharmacyService(db).list_pharmacies(city=city, limit=limit, offset=offset)


@router.get("/{pharmacy_id}", response_model=PharmacyResponse)
def get_pharmacy(
    pharmacy_id: int,
    db: Session = Depends(get_db),
) -> PharmacyResponse:
    """Fetch a pharmacy profile by ID."""
    return PharmacyService(db).get_pharmacy(pharmacy_id)
