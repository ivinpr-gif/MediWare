"""Admin-only management routes (Phase 1 RBAC foundation)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import UserRole
from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.schemas.pharmacy import PharmacyResponse
from app.services.pharmacy_service import PharmacyService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Basic system summary counts protected by the admin role."""
    user_count = db.execute(select(func.count(User.id))).scalar_one()
    pharmacy_count = db.execute(select(func.count(Pharmacy.id))).scalar_one()
    return {
        "total_users": user_count,
        "total_pharmacies": pharmacy_count,
    }


@router.patch("/pharmacies/{pharmacy_id}/verify", response_model=PharmacyResponse)
def verify_pharmacy(
    pharmacy_id: int,
    is_verified: bool = Query(default=True),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PharmacyResponse:
    """Admin-only endpoint to verify or unverify a pharmacy."""
    return PharmacyService(db).set_verified(pharmacy_id, is_verified)
