"""Authentication and user Pydantic v2 schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import UserRole
from app.schemas.pharmacy import PharmacyCreate, PharmacyResponse


class RegisterRequest(BaseModel):
    """Public user registration payload (customer or pharmacy_owner)."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role: Literal["customer", "pharmacy_owner"] = "customer"
    city: Optional[str] = Field(default=None, max_length=100)
    locality: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    pharmacy: Optional[PharmacyCreate] = None


class LoginRequest(BaseModel):
    """Credential login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """JWT refresh payload."""

    refresh_token: str = Field(..., min_length=10)


class UserResponse(BaseModel):
    """Authenticated user profile DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    city: Optional[str] = None
    locality: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_active: bool
    created_at: datetime
    pharmacy: Optional[PharmacyResponse] = None


class TokenResponse(BaseModel):
    """JWT token pair and user profile returned upon auth."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse
