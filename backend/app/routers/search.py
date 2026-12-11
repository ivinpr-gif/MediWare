"""Rate-limited customer intelligent medicine search routes."""

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.schemas.search import MedicineSearchResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])
settings = get_settings()


@router.get("/medicines", response_model=MedicineSearchResponse)
@limiter.limit(settings.RATE_LIMIT_SEARCH)
def search_medicines(
    request: Request,
    q: str = Query(..., min_length=1, max_length=150),
    city: Optional[str] = Query(default=None, max_length=100),
    lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    radius_km: Optional[float] = Query(default=None, gt=0.0, le=500.0),
    sort_by: Literal["relevance", "distance", "price"] = Query(default="relevance"),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> MedicineSearchResponse:
    """Intelligent hybrid medicine search with typo tolerance and nearby stock summary."""
    return SearchService(db).search_medicines(
        q=q,
        city=city,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
        sort_by=sort_by,
        limit=limit,
    )
