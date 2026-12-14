"""Admin analytics, pharmacy verification, and user management routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import AdminOverviewResponse, AdminPharmacyRow, AdminUserRow
from app.schemas.pharmacy import PharmacyResponse
from app.services.dashboard_service import DashboardService
from app.services.pharmacy_service import PharmacyService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverviewResponse)
def admin_overview(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    """System-wide analytics: locality availability, search trends, unavailable medicines, shortage risk."""
    return DashboardService(db).get_admin_overview()


@router.get("/pharmacies", response_model=List[AdminPharmacyRow])
def list_admin_pharmacies(
    limit: int = Query(default=100, ge=1, le=200),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> List[AdminPharmacyRow]:
    """List registered pharmacies with owner email and inventory count."""
    return DashboardService(db).list_admin_pharmacies(limit=limit)


@router.patch("/pharmacies/{pharmacy_id}/verify", response_model=PharmacyResponse)
def verify_pharmacy(
    pharmacy_id: int,
    is_verified: bool = Query(default=True),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PharmacyResponse:
    """Admin-only endpoint to verify or unverify a pharmacy."""
    return PharmacyService(db).set_verified(pharmacy_id, is_verified)


@router.get("/users", response_model=List[AdminUserRow])
def list_admin_users(
    role: Optional[UserRole] = Query(default=None),
    q: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=100, ge=1, le=200),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> List[AdminUserRow]:
    """List platform users with optional role and search filters."""
    return DashboardService(db).list_admin_users(role=role, q=q, limit=limit)


@router.patch("/users/{user_id}/active", response_model=AdminUserRow)
def toggle_user_active(
    user_id: int,
    is_active: bool = Query(...),
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminUserRow:
    """Activate or deactivate a platform user (admins cannot deactivate themselves)."""
    return DashboardService(db).set_user_active(admin_user, user_id, is_active)
