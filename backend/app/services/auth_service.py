"""Authentication and user registration business logic."""

import jwt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.enums import UserRole
from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.repositories.pharmacy_repository import PharmacyRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.schemas.pharmacy import PharmacyResponse


def to_user_response(user: User) -> UserResponse:
    """Serialize User ORM object including first owned pharmacy if present."""
    pharmacy = user.pharmacies[0] if getattr(user, "pharmacies", None) else None
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        city=user.city,
        locality=user.locality,
        latitude=user.latitude,
        longitude=user.longitude,
        is_active=user.is_active,
        created_at=user.created_at,
        pharmacy=PharmacyResponse.model_validate(pharmacy) if pharmacy else None,
    )


class AuthService:
    """Handles user registration, login, and token refresh."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.pharmacies = PharmacyRepository(db)

    def register(self, payload: RegisterRequest) -> TokenResponse:
        """Register a customer or pharmacy_owner and issue JWT tokens."""
        existing = self.users.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        role = UserRole(payload.role)
        user = User(
            email=payload.email.lower().strip(),
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            role=role,
            city=payload.city.strip() if payload.city else None,
            locality=payload.locality.strip() if payload.locality else None,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
        self.users.create(user)

        if payload.pharmacy is not None:
            if role != UserRole.PHARMACY_OWNER:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only pharmacy_owner accounts can register a pharmacy profile.",
                )
            pharmacy = Pharmacy(
                owner_id=user.id,
                name=payload.pharmacy.name.strip(),
                city=payload.pharmacy.city.strip(),
                locality=payload.pharmacy.locality.strip(),
                address=payload.pharmacy.address.strip() if payload.pharmacy.address else None,
                latitude=payload.pharmacy.latitude,
                longitude=payload.pharmacy.longitude,
                size_tier=payload.pharmacy.size_tier,
                is_verified=False,
            )
            self.pharmacies.create(pharmacy)

        self.db.commit()
        created_user = self.users.get_by_id(user.id)
        return self._issue_tokens(created_user)  # type: ignore[arg-type]

    def login(self, payload: LoginRequest) -> TokenResponse:
        """Authenticate user credentials and return JWT pair."""
        user = self.users.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )
        return self._issue_tokens(user)

    def refresh(self, refresh_token: str) -> TokenResponse:
        """Validate a refresh token and issue a fresh token pair."""
        try:
            claims = decode_token(refresh_token)
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            ) from exc

        if claims.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is not a refresh token.",
            )

        user_id = int(claims["sub"])
        user = self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found or inactive.",
            )
        return self._issue_tokens(user)

    @staticmethod
    def _issue_tokens(user: User) -> TokenResponse:
        access = create_access_token(subject=str(user.id), role=user.role.value)
        refresh = create_refresh_token(subject=str(user.id), role=user.role.value)
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            user=to_user_response(user),
        )
