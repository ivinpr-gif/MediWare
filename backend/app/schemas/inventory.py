"""Pydantic v2 schemas for medicines, pharmacy inventory, CSV bulk upload, and stock movements."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MovementType, VerificationStatus


class MedicineSummary(BaseModel):
    """Catalogue medicine metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_product_id: Optional[int] = None
    brand_name: str
    generic_name: Optional[str] = None
    strength: Optional[str] = None
    dosage_form: Optional[str] = None
    pack_size: Optional[float] = None
    pack_unit: Optional[str] = None
    category: Optional[str] = None
    manufacturer: str
    mrp_inr: Optional[float] = None
    composition: Optional[str] = None
    is_discontinued: bool = False


class InventoryCreateRequest(BaseModel):
    """Create or restock a medicine in the owner's pharmacy inventory."""

    medicine_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=0, le=100000)
    selling_price_inr: float = Field(..., gt=0, le=1000000)
    mrp_inr: Optional[float] = Field(default=None, gt=0, le=1000000)
    expiry_date: Optional[date] = None


class InventoryUpdateRequest(BaseModel):
    """Partial update to an existing pharmacy inventory item."""

    quantity: Optional[int] = Field(default=None, ge=0, le=100000)
    selling_price_inr: Optional[float] = Field(default=None, gt=0, le=1000000)
    mrp_inr: Optional[float] = Field(default=None, gt=0, le=1000000)
    expiry_date: Optional[date] = None


class InventoryItemResponse(BaseModel):
    """Detailed pharmacy inventory row including medicine, location, and staleness status."""

    id: int
    pharmacy_id: int
    medicine_id: int
    pharmacy_name: str
    city: str
    locality: str
    latitude: float
    longitude: float
    quantity: int
    mrp_inr: Optional[float] = None
    selling_price_inr: float
    expiry_date: Optional[date] = None
    last_updated: datetime
    verification_status: VerificationStatus
    medicine: MedicineSummary


class InventoryListResponse(BaseModel):
    """Paginated pharmacy inventory response."""

    items: List[InventoryItemResponse]
    total: int


class StockMovementResponse(BaseModel):
    """Audit log entry for a stock change."""

    id: int
    pharmacy_id: int
    medicine_id: int
    brand_name: str
    movement_type: MovementType
    quantity_delta: int
    opening_stock: int
    closing_stock: int
    source: Optional[str] = None
    recorded_at: datetime


class BulkCsvRowError(BaseModel):
    """Per-row error reported during CSV bulk upload."""

    row_number: int
    identifier: str
    error: str


class BulkCsvUploadResponse(BaseModel):
    """Summary of CSV bulk inventory ingestion."""

    created: int
    updated: int
    skipped: int
    errors: List[BulkCsvRowError]
