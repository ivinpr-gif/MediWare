"""Pharmacy Pydantic v2 schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import SizeTier


class PharmacyCreate(BaseModel):
    """Payload to register a pharmacy profile with coordinates."""

    name: str = Field(..., min_length=2, max_length=200)
    city: str = Field(..., min_length=2, max_length=100)
    locality: str = Field(..., min_length=2, max_length=120)
    address: Optional[str] = Field(default=None, max_length=300)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    size_tier: SizeTier = SizeTier.MEDIUM


class PharmacyResponse(BaseModel):
    """Public or owner-facing pharmacy profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    name: str
    city: str
    locality: str
    address: Optional[str] = None
    latitude: float
    longitude: float
    size_tier: SizeTier
    is_verified: bool
    created_at: datetime
