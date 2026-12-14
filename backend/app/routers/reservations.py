"""Customer and pharmacy reservation workflow routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import ReservationStatus, UserRole
from app.models.user import User
from app.schemas.reservation import (
    ReservationCreateRequest,
    ReservationListResponse,
    ReservationRejectRequest,
    ReservationResponse,
)
from app.services.reservation_service import ReservationService

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreateRequest,
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    """Submit a reservation request (pending pharmacy acceptance)."""
    return ReservationService(db).create_reservation(current_user, payload)


@router.get("/me", response_model=ReservationListResponse)
def list_my_reservations(
    status_filter: Optional[ReservationStatus] = Query(default=None, alias="status"),
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> ReservationListResponse:
    """List reservations requested by the authenticated customer."""
    return ReservationService(db).list_customer_reservations(current_user, status_filter=status_filter)


@router.get("/pharmacy", response_model=ReservationListResponse)
def list_pharmacy_reservations(
    status_filter: Optional[ReservationStatus] = Query(default=None, alias="status"),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> ReservationListResponse:
    """List incoming reservation requests for the authenticated pharmacy owner."""
    return ReservationService(db).list_pharmacy_reservations(current_user, status_filter=status_filter)


@router.patch("/{reservation_id}/accept", response_model=ReservationResponse)
def accept_reservation(
    reservation_id: int,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    """Confirm a pending reservation request as the pharmacy owner."""
    return ReservationService(db).accept_reservation(current_user, reservation_id)


@router.patch("/{reservation_id}/reject", response_model=ReservationResponse)
def reject_reservation(
    reservation_id: int,
    payload: ReservationRejectRequest,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    """Decline a pending reservation request with a reason."""
    return ReservationService(db).reject_reservation(current_user, reservation_id, payload.reason)


@router.patch("/{reservation_id}/complete", response_model=ReservationResponse)
def complete_reservation(
    reservation_id: int,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    """Complete an accepted reservation and deduct inventory."""
    return ReservationService(db).complete_reservation(current_user, reservation_id)


@router.patch("/{reservation_id}/cancel", response_model=ReservationResponse)
def cancel_reservation(
    reservation_id: int,
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    """Cancel a pending reservation request as the requesting customer."""
    return ReservationService(db).cancel_reservation(current_user, reservation_id)
