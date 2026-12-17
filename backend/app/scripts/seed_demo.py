"""One-command demo seeder supporting either pharmacy_dataset.zip or standalone lightweight demo data."""

import argparse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.analytics import AnomalyAlert, SearchLog, ShortageRiskScore
from app.models.enums import (
    AlertSeverity,
    MovementType,
    ReservationStatus,
    ReviewStatus,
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
from app.scripts.seed_dataset import seed_all
from app.services.ml_service import MlService


def seed_standalone_demo(db: Session) -> dict:
    """Seed a deterministic lightweight demo dataset when pharmacy_dataset.zip is not provided."""
    Base.metadata.create_all(bind=db.get_bind())
    if db.execute(select(func.count(Medicine.id))).scalar_one() > 0:
        return {"status": "already_seeded"}

    now = datetime.now(timezone.utc)
    meds = [
        Medicine(
            source_product_id=1,
            brand_name="Dolo 650 Tablet",
            normalized_name="dolo 650 tablet paracetamol 650mg",
            manufacturer="Micro Labs Ltd",
            dosage_form="tablet",
            pack_size=15.0,
            pack_unit="strip",
            mrp_inr=33.76,
            generic_name="Paracetamol",
            strength="650mg",
            category="Analgesic / Antipyretic",
            composition="Paracetamol (650mg)",
            in_inventory_universe=True,
        ),
        Medicine(
            source_product_id=2,
            brand_name="Azithral 500 Tablet",
            normalized_name="azithral 500 tablet azithromycin 500mg",
            manufacturer="Alembic Pharmaceuticals Ltd",
            dosage_form="tablet",
            pack_size=5.0,
            pack_unit="strip",
            mrp_inr=132.36,
            generic_name="Azithromycin",
            strength="500mg",
            category="Antibiotic / Anti-infective",
            composition="Azithromycin (500mg)",
            in_inventory_universe=True,
        ),
        Medicine(
            source_product_id=3,
            brand_name="Augmentin 625 Duo Tablet",
            normalized_name="augmentin 625 duo tablet amoxycillin 500mg",
            manufacturer="Glaxo SmithKline",
            dosage_form="tablet",
            pack_size=10.0,
            pack_unit="strip",
            mrp_inr=223.42,
            generic_name="Amoxycillin",
            strength="500mg",
            num_active_ingredients=2,
            category="Antibiotic / Anti-infective",
            composition="Amoxycillin (500mg) + Clavulanic Acid (125mg)",
            in_inventory_universe=True,
        ),
    ]
    db.add_all(meds)
    db.flush()

    customer = User(
        email="customer@medifind.org",
        password_hash=hash_password("Customer123!"),
        full_name="Asha Customer",
        role=UserRole.CUSTOMER,
        city="Bengaluru",
        locality="Indiranagar",
        latitude=12.9716,
        longitude=77.6412,
    )
    owner = User(
        email="owner3001@medifind.org",
        password_hash=hash_password("DemoPass123!"),
        full_name="Metro Chemists Owner",
        role=UserRole.PHARMACY_OWNER,
        city="Bengaluru",
        locality="Indiranagar",
    )
    admin = User(
        email="admin@medifind.org",
        password_hash=hash_password("Admin123!"),
        full_name="MediWare Admin",
        role=UserRole.ADMIN,
        city="Bengaluru",
    )
    db.add_all([customer, owner, admin])
    db.flush()

    pharmacy = Pharmacy(
        owner_id=owner.id,
        name="Metro Chemists - Indiranagar",
        city="Bengaluru",
        locality="Indiranagar",
        address="100 Feet Rd, Indiranagar, Bengaluru",
        latitude=12.9749,
        longitude=77.6398,
        size_tier=SizeTier.LARGE,
        is_verified=True,
    )
    db.add(pharmacy)
    db.flush()

    db.add_all(
        [
            InventoryItem(
                pharmacy_id=pharmacy.id,
                medicine_id=meds[0].id,
                quantity=42,
                mrp_inr=33.76,
                selling_price_inr=30.38,
                last_updated=now - timedelta(hours=3),
                verification_status=VerificationStatus.VERIFIED,
            ),
            InventoryItem(
                pharmacy_id=pharmacy.id,
                medicine_id=meds[1].id,
                quantity=6,
                mrp_inr=132.36,
                selling_price_inr=119.12,
                last_updated=now - timedelta(hours=72),
                verification_status=VerificationStatus.STALE,
            ),
            InventoryItem(
                pharmacy_id=pharmacy.id,
                medicine_id=meds[2].id,
                quantity=0,
                mrp_inr=223.42,
                selling_price_inr=201.08,
                last_updated=now - timedelta(hours=4),
                verification_status=VerificationStatus.VERIFIED,
            ),
        ]
    )

    for d in range(14, 0, -1):
        db.add(
            StockMovement(
                pharmacy_id=pharmacy.id,
                medicine_id=meds[0].id,
                movement_type=MovementType.DAILY_SYNC,
                quantity_delta=-5,
                opening_stock=47,
                closing_stock=42,
                source="demo_seed",
                recorded_at=now - timedelta(days=d),
            )
        )

    db.add(
        Reservation(
            customer_id=customer.id,
            pharmacy_id=pharmacy.id,
            medicine_id=meds[0].id,
            quantity=2,
            status=ReservationStatus.REQUESTED,
            status_detail="awaiting_pharmacy_confirmation",
            distance_km=0.4,
            requested_at=now,
            expires_at=now + timedelta(hours=2),
        )
    )
    db.add(
        AnomalyAlert(
            pharmacy_id=pharmacy.id,
            medicine_id=meds[1].id,
            event_date=date.today(),
            anomaly_score=0.87,
            rule_flags="sudden_zero_stock",
            severity=AlertSeverity.HIGH,
            review_status=ReviewStatus.PENDING,
        )
    )
    db.add(
        ShortageRiskScore(
            week_start=date.today(),
            region="Bengaluru",
            molecule="Azithromycin",
            category="Antibiotic / Anti-infective",
            risk_score=0.62,
            risk_level=RiskLevel.HIGH,
            avg_days_of_cover=1.8,
            sku_stockout_share=0.28,
            unavailable_search_share=0.35,
            is_prediction=True,
        )
    )
    db.add(
        SearchLog(
            user_id=customer.id,
            query_text="paracetmol",
            matched_query="paracetamol",
            matched_medicine_id=meds[0].id,
            city="Bengaluru",
            results_count=1,
            result_status="available",
            searched_at=now,
        )
    )
    db.commit()
    return {"status": "seeded_standalone", "medicines": 3, "pharmacies": 1}


def run_demo_seed(source: Optional[Path] = None) -> dict:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if source is not None and source.exists():
            summary = seed_all(db=db, source=source)
            alerts = MlService(db).scan_and_persist_anomalies()
            summary["anomaly_alerts"] = alerts
            return summary
        return seed_standalone_demo(db)


def main() -> None:
    parser = argparse.ArgumentParser(description="One-command demo seed script for MediWare.")
    parser.add_argument("--source", default=None, help="Optional path to pharmacy_dataset.zip or folder")
    args = parser.parse_args()
    src = Path(args.source) if args.source else None
    print("Demo seed result:", run_demo_seed(src))


if __name__ == "__main__":
    main()
