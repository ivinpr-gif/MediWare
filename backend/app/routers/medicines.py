"""Medicine catalogue lookup routes (no medical advice or substitute recommendations)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.inventory_repository import InventoryRepository
from app.schemas.inventory import MedicineSummary

router = APIRouter(prefix="/medicines", tags=["medicines"])

SAFETY_DISCLAIMER = "Please consult a doctor or pharmacist before using any alternative."


class MedicineListResponse(BaseModel):
    """Paginated medicine catalogue response."""

    items: List[MedicineSummary]
    total: int
    safety_notice: str = SAFETY_DISCLAIMER


class MedicineDetailResponse(MedicineSummary):
    """Medicine detail response with mandatory safety disclaimer."""

    safety_notice: str = SAFETY_DISCLAIMER


@router.get("", response_model=MedicineListResponse)
def list_medicines(
    q: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=120),
    in_universe_only: bool = Query(default=False),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> MedicineListResponse:
    """Search/browse the cleaned medicine catalogue."""
    items, total = InventoryRepository(db).list_medicines(
        q=q, category=category, in_universe_only=in_universe_only, limit=limit, offset=offset
    )
    return MedicineListResponse(
        items=[MedicineSummary.model_validate(m) for m in items],
        total=total,
    )


@router.get("/{medicine_id}", response_model=MedicineDetailResponse)
def get_medicine(medicine_id: int, db: Session = Depends(get_db)) -> MedicineDetailResponse:
    """Get catalogue metadata for a specific medicine."""
    med = InventoryRepository(db).get_medicine_by_id(medicine_id)
    if med is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found.")
    return MedicineDetailResponse.model_validate(med)
