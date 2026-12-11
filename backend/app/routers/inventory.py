"""Pharmacy inventory CRUD, CSV bulk upload, and stock movement routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.inventory import (
    BulkCsvUploadResponse,
    InventoryCreateRequest,
    InventoryItemResponse,
    InventoryListResponse,
    InventoryUpdateRequest,
    StockMovementResponse,
)
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/pharmacies/me", tags=["inventory"])


@router.get("/inventory", response_model=InventoryListResponse)
def list_my_inventory(
    q: Optional[str] = Query(default=None, max_length=120),
    low_stock_threshold: Optional[int] = Query(default=None, ge=0, le=1000),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> InventoryListResponse:
    """List inventory items belonging to the authenticated pharmacy owner."""
    return InventoryService(db).list_my_inventory(
        owner=current_user,
        q=q,
        low_stock_threshold=low_stock_threshold,
        limit=limit,
        offset=offset,
    )


@router.post("/inventory", response_model=InventoryItemResponse, status_code=status.HTTP_201_CREATED)
def add_or_upsert_inventory_item(
    payload: InventoryCreateRequest,
    response: Response,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> InventoryItemResponse:
    """Add or restock a medicine in the owner's pharmacy and log a stock movement."""
    item, created = InventoryService(db).upsert_item(current_user, payload)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return item


@router.patch("/inventory/{item_id}", response_model=InventoryItemResponse)
def update_inventory_item(
    item_id: int,
    payload: InventoryUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> InventoryItemResponse:
    """Update quantity, price, or expiry on an owned inventory item."""
    return InventoryService(db).update_item(current_user, item_id, payload)


@router.delete("/inventory/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inventory_item(
    item_id: int,
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> None:
    """Delete an owned inventory item and log stock zeroing if needed."""
    InventoryService(db).delete_item(current_user, item_id)


@router.post("/inventory/bulk-csv", response_model=BulkCsvUploadResponse)
async def bulk_upload_inventory_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> BulkCsvUploadResponse:
    """Bulk upload inventory rows via CSV and record stock movements."""
    content = await file.read()
    return InventoryService(db).bulk_upload_csv(current_user, content)


@router.get("/stock-movements", response_model=List[StockMovementResponse])
def list_my_stock_movements(
    medicine_id: Optional[int] = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_roles(UserRole.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
) -> List[StockMovementResponse]:
    """View recent stock movement logs for the owner's pharmacy."""
    return InventoryService(db).list_stock_movements(current_user, medicine_id=medicine_id, limit=limit)
