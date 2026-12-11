"""Load pharmacy_dataset.zip (or extracted directory) into the MediFind database."""

import argparse
import csv
import io
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.analytics import SearchLog, ShortageRiskScore
from app.models.enums import (
    MovementType,
    ReservationStatus,
    RiskLevel,
    SizeTier,
    UserRole,
    VerificationStatus,
)
from app.models.inventory import InventoryItem, StockMovement
from app.models.medicine import Medicine
from app.models.pharmacy import Pharmacy
from app.models.reservation import Reservation
from app.models.user import User
from app.services.catalog_cleaner import ingest_catalog


def _open_csv(source: Path, filename: str) -> Iterable[Dict[str, str]]:
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source, "r") as zf:
            match = next((n for n in zf.namelist() if n.endswith(f"/{filename}") or n == filename), None)
            if not match:
                raise FileNotFoundError(f"{filename} not found in {source}")
            with zf.open(match) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline=""))
                yield from reader
    else:
        with (source / filename).open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            yield from reader


def _parse_dt(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    fmt = "%Y-%m-%d %H:%M:%S" if " " in s else "%Y-%m-%d"
    return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)


def _parse_date(raw: Optional[str]) -> Optional[date]:
    if not raw or not raw.strip():
        return None
    return date.fromisoformat(raw.strip())


def _map_reservation_status(raw_status: str) -> tuple[ReservationStatus, str]:
    s = raw_status.strip().lower()
    if s == "completed":
        return ReservationStatus.COMPLETED, "completed"
    if s == "accepted_not_collected":
        return ReservationStatus.ACCEPTED, "accepted_not_collected"
    if s in {"rejected_out_of_stock", "rejected_other", "rejected"}:
        return ReservationStatus.REJECTED, s
    if s in {"no_response_expired", "expired"}:
        return ReservationStatus.EXPIRED, s
    return ReservationStatus.REQUESTED, s


def seed_all(
    db: Session,
    source: Path,
    history_days: int = 30,
    max_customers: int = 300,
    max_search_logs: int = 3000,
    report_path: Optional[Path] = None,
) -> Dict[str, int]:
    """Clear transactional tables and load catalogue + synthetic dataset reproducibly."""
    # Clear dependent tables in FK-safe order
    for model in (ShortageRiskScore, SearchLog, Reservation, StockMovement, InventoryItem, Pharmacy, User):
        db.execute(delete(model))
    db.commit()

    # 1. Clean & ingest medicine catalogue
    cat_report = ingest_catalog(
        db=db,
        source_path=source,
        replace_existing=True,
        report_output_path=report_path,
    )

    src_to_med_id: Dict[int, int] = {
        src_id: med_id
        for med_id, src_id in db.execute(
            select(Medicine.id, Medicine.source_product_id).where(Medicine.source_product_id.is_not(None))
        ).all()
    }

    # Pre-compute shared bcrypt hash once for fast bulk synthetic user seeding
    bulk_pw_hash = hash_password("DemoPass123!")

    # 2. Users (load all owners & admins + bounded customer sample + named demo accounts)
    csv_user_to_db: Dict[int, int] = {}
    users_to_insert: List[Dict] = []
    customer_count = 0
    for row in _open_csv(source, "users.csv"):
        raw_role = row["role"].strip().lower()
        uid = int(row["user_id"])
        if raw_role == "administrator":
            role = UserRole.ADMIN
            email = f"admin{uid}@medifind.org"
            name = f"Admin #{uid}"
        elif raw_role == "pharmacy_owner":
            role = UserRole.PHARMACY_OWNER
            email = f"owner{uid}@medifind.org"
            name = f"Pharmacy Owner #{uid}"
        else:
            if customer_count >= max_customers:
                continue
            customer_count += 1
            role = UserRole.CUSTOMER
            email = f"customer{uid}@medifind.org"
            name = f"Customer #{uid}"

        users_to_insert.append(
            {
                "id": uid,
                "email": email,
                "password_hash": bulk_pw_hash,
                "full_name": name,
                "role": role,
                "city": row["city"].strip() or None,
                "locality": row["locality"].strip() or None,
                "latitude": float(row["latitude"]) if row["latitude"] else None,
                "longitude": float(row["longitude"]) if row["longitude"] else None,
                "is_active": True,
                "created_at": _parse_dt(row["created_at"]) or datetime.now(timezone.utc),
            }
        )
        csv_user_to_db[uid] = uid

    db.execute(insert(User), users_to_insert)
    db.commit()

    # Add friendly demo aliases if not colliding (owner #3001 gets friendly alias too via extra customer/admin)
    demo_users = [
        User(
            email="customer@medifind.org",
            password_hash=hash_password("Customer123!"),
            full_name="Asha Customer",
            role=UserRole.CUSTOMER,
            city="Bengaluru",
            locality="Indiranagar",
            latitude=12.9716,
            longitude=77.6412,
        ),
        User(
            email="admin@medifind.org",
            password_hash=hash_password("Admin123!"),
            full_name="MediFind Admin",
            role=UserRole.ADMIN,
            city="Bengaluru",
        ),
    ]
    db.add_all(demo_users)
    db.commit()

    # 3. Pharmacies
    pharm_rows = []
    for row in _open_csv(source, "pharmacies.csv"):
        pid = int(row["pharmacy_id"])
        tier_raw = row["size_tier"].strip().lower()
        tier = SizeTier(tier_raw) if tier_raw in {"small", "medium", "large"} else SizeTier.MEDIUM
        pharm_rows.append(
            {
                "id": pid,
                "owner_id": int(row["owner_user_id"]),
                "name": row["pharmacy_name"].strip(),
                "city": row["city"].strip(),
                "locality": row["locality"].strip(),
                "address": f"{row['locality'].strip()}, {row['city'].strip()}",
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "size_tier": tier,
                "is_verified": row["is_verified"].strip().lower() == "true",
                "created_at": _parse_dt(row["registered_date"]) or datetime.now(timezone.utc),
            }
        )
    db.execute(insert(Pharmacy), pharm_rows)
    db.commit()

    # 4. Inventory snapshots
    inv_rows = []
    for row in _open_csv(source, "inventory_snapshot.csv"):
        med_id = src_to_med_id.get(int(row["product_id"]))
        if med_id is None:
            continue
        vs_raw = row["verification_status"].strip().lower()
        vs = (
            VerificationStatus(vs_raw)
            if vs_raw in {"verified", "stale", "unverified"}
            else VerificationStatus.UNVERIFIED
        )
        inv_rows.append(
            {
                "pharmacy_id": int(row["pharmacy_id"]),
                "medicine_id": med_id,
                "quantity": int(float(row["quantity"])),
                "mrp_inr": float(row["mrp_inr"]) if row["mrp_inr"] else None,
                "selling_price_inr": float(row["selling_price_inr"]),
                "expiry_date": _parse_date(row["nearest_expiry_date"]),
                "last_updated": _parse_dt(row["last_updated"]) or datetime.now(timezone.utc),
                "verification_status": vs,
            }
        )
    for i in range(0, len(inv_rows), 2000):
        db.execute(insert(InventoryItem), inv_rows[i : i + 2000])
    db.commit()

    # 5. Recent stock movements from daily_inventory_sales.csv
    cutoff_date = (date(2026, 12, 10) - timedelta(days=history_days)).isoformat()
    mov_rows = []
    mov_count = 0
    for row in _open_csv(source, "daily_inventory_sales.csv"):
        if row["date"] < cutoff_date:
            continue
        med_id = src_to_med_id.get(int(row["product_id"]))
        if med_id is None:
            continue
        opening = int(row["opening_stock"])
        closing = int(row["closing_stock"])
        anom = row["gt_anomaly_type"].strip()
        mov_rows.append(
            {
                "pharmacy_id": int(row["pharmacy_id"]),
                "medicine_id": med_id,
                "movement_type": MovementType.DAILY_SYNC,
                "quantity_delta": closing - opening,
                "opening_stock": opening,
                "closing_stock": closing,
                "source": "synthetic_daily_sync",
                "gt_anomaly_type": None if anom == "none" else anom,
                "recorded_at": _parse_dt(row["date"]) or datetime.now(timezone.utc),
            }
        )
        if len(mov_rows) >= 10000:
            db.execute(insert(StockMovement), mov_rows)
            mov_count += len(mov_rows)
            mov_rows.clear()
    if mov_rows:
        db.execute(insert(StockMovement), mov_rows)
        mov_count += len(mov_rows)
    db.commit()

    # 6. Reservations (subset whose customer_id was loaded)
    res_rows = []
    for row in _open_csv(source, "reservations.csv"):
        uid = int(row["user_id"])
        if uid not in csv_user_to_db:
            continue
        med_id = src_to_med_id.get(int(row["product_id"]))
        if med_id is None:
            continue
        status_enum, detail = _map_reservation_status(row["status"])
        req_at = _parse_dt(row["requested_at"]) or datetime.now(timezone.utc)
        res_rows.append(
            {
                "customer_id": uid,
                "pharmacy_id": int(row["pharmacy_id"]),
                "medicine_id": med_id,
                "quantity": int(row["quantity"]),
                "status": status_enum,
                "status_detail": detail,
                "distance_km": float(row["distance_km"]) if row["distance_km"] else None,
                "requested_at": req_at,
                "responded_at": _parse_dt(row["responded_at"]),
                "completed_at": _parse_dt(row["completed_at"]),
                "expires_at": req_at + timedelta(hours=2),
            }
        )
    if res_rows:
        db.execute(insert(Reservation), res_rows)
        db.commit()

    # 7. Search logs sample
    sl_rows = []
    for row in _open_csv(source, "search_logs.csv"):
        if len(sl_rows) >= max_search_logs:
            break
        uid = int(row["user_id"])
        src_pid = row["gt_intended_product_id"].strip()
        med_id = src_to_med_id.get(int(src_pid)) if src_pid.isdigit() else None
        sl_rows.append(
            {
                "user_id": uid if uid in csv_user_to_db else None,
                "query_text": row["query_text"].strip(),
                "matched_query": row["gt_intended_molecule"].strip() or None,
                "matched_medicine_id": med_id,
                "city": row["city"].strip() or None,
                "results_count": int(row["n_stock_listings_in_city"] or 0),
                "result_status": row["result_status"].strip(),
                "searched_at": _parse_dt(row["search_timestamp"]) or datetime.now(timezone.utc),
            }
        )
    if sl_rows:
        db.execute(insert(SearchLog), sl_rows)
        db.commit()

    # 8. Latest week baseline shortage risk scores from region_weekly_molecule.csv
    latest_week = "2026-12-03"
    sr_rows = []
    for row in _open_csv(source, "region_weekly_molecule.csv"):
        if row["week_start"] < latest_week:
            continue
        stockout_share = float(row["sku_stockout_share"] or 0.0)
        unavail = float(row["unavailable_search_share"]) if row["unavailable_search_share"] else 0.0
        days_cover = float(row["avg_days_of_cover"] or 5.0)
        score = min(1.0, max(0.0, 0.5 * stockout_share + 0.3 * unavail + 0.2 * max(0.0, (5.0 - days_cover) / 5.0)))
        level = RiskLevel.HIGH if score >= 0.45 else (RiskLevel.MEDIUM if score >= 0.20 else RiskLevel.LOW)
        sr_rows.append(
            {
                "week_start": _parse_date(row["week_start"]) or date(2026, 12, 3),
                "region": row["region"].strip(),
                "molecule": row["molecule"].strip(),
                "category": row["category"].strip() or None,
                "risk_score": round(score, 4),
                "risk_level": level,
                "avg_days_of_cover": days_cover,
                "sku_stockout_share": stockout_share,
                "unavailable_search_share": unavail,
                "is_prediction": True,
                "computed_at": datetime.now(timezone.utc),
            }
        )
    if sr_rows:
        db.execute(insert(ShortageRiskScore), sr_rows)
        db.commit()

    return {
        "medicines": cat_report.rows_loaded,
        "users": len(users_to_insert) + len(demo_users),
        "pharmacies": len(pharm_rows),
        "inventory_items": len(inv_rows),
        "stock_movements": mov_count,
        "reservations": len(res_rows),
        "search_logs": len(sl_rows),
        "shortage_risk_scores": len(sr_rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed MediFind DB from pharmacy_dataset.zip or directory.")
    parser.add_argument("--source", required=True, help="Path to pharmacy_dataset.zip or extracted folder")
    parser.add_argument("--history-days", type=int, default=30, help="Days of daily_inventory_sales to load")
    parser.add_argument("--max-customers", type=int, default=300, help="Max synthetic customer accounts to load")
    parser.add_argument(
        "--report",
        default=str(Path(__file__).resolve().parents[3] / "ml" / "reports" / "catalog_quality_report.json"),
        help="Output path for catalogue quality JSON",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        summary = seed_all(
            db=db,
            source=Path(args.source),
            history_days=args.history_days,
            max_customers=args.max_customers,
            report_path=Path(args.report),
        )
    print("Seed summary:", summary)


if __name__ == "__main__":
    main()
