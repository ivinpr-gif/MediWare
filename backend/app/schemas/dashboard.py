"""Pydantic v2 schemas for Pharmacy and Admin dashboards."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel

from app.models.enums import RiskLevel, SizeTier, UserRole, VerificationStatus
from app.schemas.pharmacy import PharmacyResponse


class CategoryStockStat(BaseModel):
    category: str
    sku_count: int
    total_units: int


class LowStockItemSummary(BaseModel):
    id: int
    medicine_id: int
    brand_name: str
    generic_name: Optional[str] = None
    quantity: int
    selling_price_inr: float
    verification_status: VerificationStatus
    last_updated: datetime


class PharmacyDashboardResponse(BaseModel):
    pharmacy: PharmacyResponse
    total_skus: int
    total_units: int
    low_stock_count: int
    stale_or_unverified_count: int
    pending_reservations_count: int
    pending_anomalies_count: int
    stock_by_category: List[CategoryStockStat]
    low_stock_items: List[LowStockItemSummary]


class LocalityAvailabilityStat(BaseModel):
    city: str
    locality: str
    pharmacy_count: int
    stocked_items: int
    out_of_stock_items: int
    confirmed_ratio: float


class SearchTrendItem(BaseModel):
    query: str
    total_searches: int
    unavailable_searches: int
    unavailable_share: float


class ShortageSummaryItem(BaseModel):
    region: str
    molecule: str
    category: Optional[str] = None
    risk_score: float
    risk_level: RiskLevel
    week_start: date
    is_prediction: bool = True


class AdminOverviewResponse(BaseModel):
    total_users: int
    total_pharmacies: int
    verified_pharmacies: int
    total_inventory_items: int
    total_searches: int
    pending_anomalies: int
    availability_by_locality: List[LocalityAvailabilityStat]
    most_searched_medicines: List[SearchTrendItem]
    commonly_unavailable_medicines: List[SearchTrendItem]
    shortage_trends: List[ShortageSummaryItem]
    shortage_disclaimer: str = "Shortage trends are ML risk indicators — never a guarantee."


class AdminPharmacyRow(BaseModel):
    id: int
    name: str
    owner_email: str
    city: str
    locality: str
    size_tier: SizeTier
    is_verified: bool
    inventory_count: int
    created_at: datetime


class AdminUserRow(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    city: Optional[str] = None
    is_active: bool
    created_at: datetime
