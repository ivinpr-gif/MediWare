"""Pydantic v2 schemas for intelligent medicine search and pharmacy availability."""

from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.models.enums import VerificationStatus
from app.schemas.inventory import MedicineSummary


class MedicineSearchCandidate(MedicineSummary):
    """Ranked search candidate with matching breakdown and nearby stock summary."""

    confidence_score: float = Field(..., ge=0.0, le=1.0)
    fuzzy_score: float = Field(..., ge=0.0, le=100.0)
    semantic_score: float = Field(..., ge=0.0, le=1.0)
    match_stage: Literal["exact", "fuzzy", "semantic"]
    available_pharmacies_count: int = 0
    min_price_inr: Optional[float] = None
    nearest_distance_km: Optional[float] = None


class MedicineSearchResponse(BaseModel):
    """Search response with query normalization, Did-You-Mean suggestions, and safety notice."""

    query: str
    normalized_query: str
    did_you_mean: Optional[str] = None
    suggestions: List[str] = Field(default_factory=list)
    results: List[MedicineSearchCandidate]
    total_candidates: int
    safety_notice: str


class AvailabilityListing(BaseModel):
    """Single pharmacy availability entry for a medicine."""

    inventory_item_id: int
    pharmacy_id: int
    pharmacy_name: str
    city: str
    locality: str
    address: Optional[str] = None
    latitude: float
    longitude: float
    is_pharmacy_verified: bool
    quantity: int
    mrp_inr: Optional[float] = None
    selling_price_inr: float
    expiry_date: Optional[date] = None
    last_updated: datetime
    verification_status: VerificationStatus
    distance_km: Optional[float] = None


class MedicineAvailabilityResponse(BaseModel):
    """Availability breakdown separating freshly verified stock, stale/unverified stock, and out-of-stock."""

    medicine: MedicineSummary
    staleness_threshold_hours: int
    confirmed_available: List[AvailabilityListing]
    stale_unverified: List[AvailabilityListing]
    out_of_stock: List[AvailabilityListing]
    safety_notice: str
