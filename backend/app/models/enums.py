"""Domain enumerations shared across ORM models and schemas."""

from enum import Enum


class UserRole(str, Enum):
    CUSTOMER = "customer"
    PHARMACY_OWNER = "pharmacy_owner"
    ADMIN = "admin"


class SizeTier(str, Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    STALE = "stale"
    UNVERIFIED = "unverified"


class MovementType(str, Enum):
    RESTOCK = "restock"
    SALE = "sale"
    RESERVATION_HOLD = "reservation_hold"
    RESERVATION_COMPLETE = "reservation_complete"
    ADJUSTMENT = "adjustment"
    CSV_UPLOAD = "csv_upload"
    DAILY_SYNC = "daily_sync"


class ReservationStatus(str, Enum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    COMPLETED = "completed"
    EXPIRED = "expired"


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
