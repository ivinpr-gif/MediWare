"""Business logic for pharmacy inventory CRUD, CSV bulk upload, and movement audit logs."""

import csv
import io
from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.enums import MovementType, VerificationStatus
from app.models.inventory import InventoryItem, StockMovement
from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.repositories.inventory_repository import InventoryRepository
from app.repositories.pharmacy_repository import PharmacyRepository
from app.schemas.inventory import (
    BulkCsvRowError,
    BulkCsvUploadResponse,
    InventoryCreateRequest,
    InventoryItemResponse,
    InventoryListResponse,
    InventoryUpdateRequest,
    MedicineSummary,
    StockMovementResponse,
)

MAX_CSV_ROWS = 5000


def compute_verification_status(last_updated: datetime) -> VerificationStatus:
    """Classify listing freshness against configurable STALE and UNVERIFIED thresholds."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    ts = last_updated if last_updated.tzinfo else last_updated.replace(tzinfo=timezone.utc)
    age_hours = max(0.0, (now - ts).total_seconds() / 3600.0)
    if age_hours <= settings.STALE_THRESHOLD_HOURS:
        return VerificationStatus.VERIFIED
    if age_hours <= settings.UNVERIFIED_THRESHOLD_HOURS:
        return VerificationStatus.STALE
    return VerificationStatus.UNVERIFIED


def to_inventory_response(item: InventoryItem) -> InventoryItemResponse:
    """Map an InventoryItem ORM object with medicine & pharmacy info into a DTO."""
    return InventoryItemResponse(
        id=item.id,
        pharmacy_id=item.pharmacy_id,
        medicine_id=item.medicine_id,
        pharmacy_name=item.pharmacy.name,
        city=item.pharmacy.city,
        locality=item.pharmacy.locality,
        latitude=item.pharmacy.latitude,
        longitude=item.pharmacy.longitude,
        quantity=item.quantity,
        mrp_inr=item.mrp_inr,
        selling_price_inr=item.selling_price_inr,
        expiry_date=item.expiry_date,
        last_updated=item.last_updated,
        verification_status=compute_verification_status(item.last_updated),
        medicine=MedicineSummary.model_validate(item.medicine),
    )


class InventoryService:
    """Manages pharmacy stock mutations with automatic StockMovement audit logging."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InventoryRepository(db)
        self.pharmacies = PharmacyRepository(db)

    def _require_owner_pharmacy(self, owner: User) -> Pharmacy:
        pharmacy = self.pharmacies.get_by_owner(owner.id)
        if pharmacy is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No pharmacy profile found for this owner. Register a pharmacy first.",
            )
        return pharmacy

    def _record_movement(
        self,
        pharmacy_id: int,
        medicine_id: int,
        opening_stock: int,
        closing_stock: int,
        movement_type: MovementType,
        source: str,
    ) -> None:
        self.db.add(
            StockMovement(
                pharmacy_id=pharmacy_id,
                medicine_id=medicine_id,
                movement_type=movement_type,
                quantity_delta=closing_stock - opening_stock,
                opening_stock=opening_stock,
                closing_stock=closing_stock,
                source=source,
                recorded_at=datetime.now(timezone.utc),
            )
        )

    def list_my_inventory(
        self,
        owner: User,
        q: Optional[str] = None,
        low_stock_threshold: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> InventoryListResponse:
        pharmacy = self._require_owner_pharmacy(owner)
        rows, total = self.repo.list_inventory(
            pharmacy_id=pharmacy.id,
            q=q,
            low_stock_threshold=low_stock_threshold,
            limit=limit,
            offset=offset,
        )
        return InventoryListResponse(
            items=[to_inventory_response(r) for r in rows],
            total=total,
        )

    def upsert_item(
        self,
        owner: User,
        payload: InventoryCreateRequest,
        source: str = "manual_api",
        movement_type: Optional[MovementType] = None,
    ) -> tuple[InventoryItemResponse, bool]:
        """Add or update an inventory item, logging a stock movement."""
        pharmacy = self._require_owner_pharmacy(owner)
        medicine = self.repo.get_medicine_by_id(payload.medicine_id)
        if medicine is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found.")

        now = datetime.now(timezone.utc)
        existing = self.repo.get_by_pharmacy_and_medicine(pharmacy.id, medicine.id)
        if existing is None:
            item = InventoryItem(
                pharmacy_id=pharmacy.id,
                medicine_id=medicine.id,
                quantity=payload.quantity,
                mrp_inr=payload.mrp_inr or medicine.mrp_inr,
                selling_price_inr=payload.selling_price_inr,
                expiry_date=payload.expiry_date,
                last_updated=now,
                verification_status=VerificationStatus.VERIFIED,
            )
            self.db.add(item)
            self.db.flush()
            mtype = movement_type or MovementType.RESTOCK
            self._record_movement(pharmacy.id, medicine.id, 0, payload.quantity, mtype, source)
            created = True
            item_id = item.id
        else:
            opening = existing.quantity
            existing.quantity = payload.quantity
            existing.selling_price_inr = payload.selling_price_inr
            if payload.mrp_inr is not None:
                existing.mrp_inr = payload.mrp_inr
            if payload.expiry_date is not None:
                existing.expiry_date = payload.expiry_date
            existing.last_updated = now
            existing.verification_status = VerificationStatus.VERIFIED
            mtype = movement_type or (
                MovementType.RESTOCK if payload.quantity >= opening else MovementType.ADJUSTMENT
            )
            self._record_movement(pharmacy.id, medicine.id, opening, payload.quantity, mtype, source)
            created = False
            item_id = existing.id

        self.db.commit()
        refreshed = self.repo.get_inventory_item(item_id)
        return to_inventory_response(refreshed), created  # type: ignore[arg-type]

    def update_item(self, owner: User, item_id: int, payload: InventoryUpdateRequest) -> InventoryItemResponse:
        """Update quantity/price/expiry on an existing item and log stock deltas."""
        pharmacy = self._require_owner_pharmacy(owner)
        item = self.repo.get_inventory_item(item_id)
        if item is None or item.pharmacy_id != pharmacy.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")

        now = datetime.now(timezone.utc)
        if payload.quantity is not None and payload.quantity != item.quantity:
            opening = item.quantity
            item.quantity = payload.quantity
            mtype = MovementType.RESTOCK if payload.quantity > opening else MovementType.ADJUSTMENT
            self._record_movement(pharmacy.id, item.medicine_id, opening, payload.quantity, mtype, "manual_patch")

        if payload.selling_price_inr is not None:
            item.selling_price_inr = payload.selling_price_inr
        if payload.mrp_inr is not None:
            item.mrp_inr = payload.mrp_inr
        if payload.expiry_date is not None:
            item.expiry_date = payload.expiry_date

        item.last_updated = now
        item.verification_status = VerificationStatus.VERIFIED
        self.db.commit()
        refreshed = self.repo.get_inventory_item(item.id)
        return to_inventory_response(refreshed)  # type: ignore[arg-type]

    def delete_item(self, owner: User, item_id: int) -> None:
        """Remove an inventory item and log stock zeroing if quantity > 0."""
        pharmacy = self._require_owner_pharmacy(owner)
        item = self.repo.get_inventory_item(item_id)
        if item is None or item.pharmacy_id != pharmacy.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")

        if item.quantity > 0:
            self._record_movement(
                pharmacy.id, item.medicine_id, item.quantity, 0, MovementType.ADJUSTMENT, "manual_delete"
            )
        self.db.delete(item)
        self.db.commit()

    def bulk_upload_csv(self, owner: User, csv_bytes: bytes) -> BulkCsvUploadResponse:
        """Validate and ingest bulk inventory CSV rows for the owner's pharmacy."""
        pharmacy = self._require_owner_pharmacy(owner)
        try:
            text = csv_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV file must be UTF-8 encoded.",
            ) from exc

        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV header is missing.")

        normalized_headers = {h.strip().lower() for h in reader.fieldnames if h}
        if not ({"medicine_id", "source_product_id", "brand_name"} & normalized_headers):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV must include one of: medicine_id, source_product_id, or brand_name.",
            )
        if "quantity" not in normalized_headers or "selling_price_inr" not in normalized_headers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV must include quantity and selling_price_inr columns.",
            )

        created = 0
        updated = 0
        skipped = 0
        errors: List[BulkCsvRowError] = []
        now = datetime.now(timezone.utc)

        for idx, raw_row in enumerate(reader, start=2):
            if idx - 1 > MAX_CSV_ROWS:
                errors.append(
                    BulkCsvRowError(
                        row_number=idx,
                        identifier="MAX_ROWS",
                        error=f"Exceeded maximum {MAX_CSV_ROWS} rows per upload.",
                    )
                )
                break

            row = {k.strip().lower(): (v or "").strip() for k, v in raw_row.items() if k}
            ident = row.get("medicine_id") or row.get("source_product_id") or row.get("brand_name") or f"row-{idx}"

            try:
                medicine = None
                if row.get("medicine_id"):
                    medicine = self.repo.get_medicine_by_id(int(row["medicine_id"]))
                elif row.get("source_product_id"):
                    medicine = self.repo.get_medicine_by_source_id(int(row["source_product_id"]))
                elif row.get("brand_name"):
                    medicine = self.repo.get_medicine_by_brand(row["brand_name"])

                if medicine is None:
                    raise ValueError("Medicine not found in catalogue")

                qty = int(float(row["quantity"]))
                if qty < 0 or qty > 100000:
                    raise ValueError("quantity must be between 0 and 100000")

                selling_price = float(row["selling_price_inr"])
                if selling_price <= 0:
                    raise ValueError("selling_price_inr must be > 0")

                mrp_val = float(row["mrp_inr"]) if row.get("mrp_inr") else medicine.mrp_inr
                if mrp_val is not None and mrp_val <= 0:
                    raise ValueError("mrp_inr must be > 0")

                expiry_val = date.fromisoformat(row["expiry_date"]) if row.get("expiry_date") else None

                existing = self.repo.get_by_pharmacy_and_medicine(pharmacy.id, medicine.id)
                if existing is None:
                    item = InventoryItem(
                        pharmacy_id=pharmacy.id,
                        medicine_id=medicine.id,
                        quantity=qty,
                        mrp_inr=mrp_val,
                        selling_price_inr=selling_price,
                        expiry_date=expiry_val,
                        last_updated=now,
                        verification_status=VerificationStatus.VERIFIED,
                    )
                    self.db.add(item)
                    self._record_movement(
                        pharmacy.id, medicine.id, 0, qty, MovementType.CSV_UPLOAD, "csv_bulk_upload"
                    )
                    created += 1
                else:
                    opening = existing.quantity
                    existing.quantity = qty
                    existing.selling_price_inr = selling_price
                    if mrp_val is not None:
                        existing.mrp_inr = mrp_val
                    if expiry_val is not None:
                        existing.expiry_date = expiry_val
                    existing.last_updated = now
                    existing.verification_status = VerificationStatus.VERIFIED
                    self._record_movement(
                        pharmacy.id, medicine.id, opening, qty, MovementType.CSV_UPLOAD, "csv_bulk_upload"
                    )
                    updated += 1
            except Exception as exc:
                skipped += 1
                errors.append(BulkCsvRowError(row_number=idx, identifier=ident, error=str(exc)))

        self.db.commit()
        return BulkCsvUploadResponse(created=created, updated=updated, skipped=skipped, errors=errors)

    def list_stock_movements(
        self, owner: User, medicine_id: Optional[int] = None, limit: int = 50
    ) -> List[StockMovementResponse]:
        pharmacy = self._require_owner_pharmacy(owner)
        rows = self.repo.list_stock_movements(pharmacy.id, medicine_id=medicine_id, limit=limit)
        return [
            StockMovementResponse(
                id=m.id,
                pharmacy_id=m.pharmacy_id,
                medicine_id=m.medicine_id,
                brand_name=m.medicine.brand_name,
                movement_type=m.movement_type,
                quantity_delta=m.quantity_delta,
                opening_stock=m.opening_stock,
                closing_stock=m.closing_stock,
                source=m.source,
                recorded_at=m.recorded_at,
            )
            for m in rows
        ]
