"""Pydantic v2 schemas for the two-step pharmacy reservation workflow."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import ReservationStatus


class ReservationCreateRequest(BaseModel):
    """Customer request to hold medicine at a specific pharmacy (pending pharmacy acceptance)."""

    pharmacy_id: int = Field(..., gt=0)
    medicine_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=50)
    customer_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    customer_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class ReservationRejectRequest(BaseModel):
    """Pharmacy rejection reason."""

    reason: str = Field(default="out_of_stock", min_length=2, max_length=200)


class ReservationResponse(BaseModel):
    """Reservation status view for customers and pharmacies."""

    id: int
    customer_id: int
    customer_name: str
    pharmacy_id: int
    pharmacy_name: str
    pharmacy_locality: str
    pharmacy_city: str
    medicine_id: int
    brand_name: str
    generic_name: Optional[str] = None
    strength: Optional[str] = None
    selling_price_inr: Optional[float] = None
    quantity: int
    status: ReservationStatus
    status_detail: Optional[str] = None
    confirmation_note: str
    distance_km: Optional[float] = None
    requested_at: datetime
    responded_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class ReservationListResponse(BaseModel):
    """List of reservations with total count."""

    items: List[ReservationResponse]
    total: int
