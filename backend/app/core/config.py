"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
LOCAL_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Runtime settings for MediFind backend."""

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_ENV), str(LOCAL_ENV)],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MediFind"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    USE_SQLITE: bool = True
    SQLITE_URL: str = "sqlite:///./medifind.db"
    DATABASE_URL: str = "postgresql+psycopg://medifind:medifind_dev_password@localhost:5432/medifind"

    JWT_SECRET_KEY: str = "dev-insecure-fallback-only-for-test-override-in-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH: str = "15/minute"
    RATE_LIMIT_SEARCH: str = "60/minute"

    STALE_THRESHOLD_HOURS: int = 48
    UNVERIFIED_THRESHOLD_HOURS: int = 168

    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    ENABLE_SEMANTIC_MODEL: bool = True

    @property
    def active_database_url(self) -> str:
        """Return the effective SQLAlchemy database URL."""
        return self.SQLITE_URL if self.USE_SQLITE else self.DATABASE_URL

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @field_validator("STALE_THRESHOLD_HOURS", "UNVERIFIED_THRESHOLD_HOURS")
    @classmethod
    def positive_hours(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Threshold hours must be positive")
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
