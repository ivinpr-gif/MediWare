"""Phase 3 tests: intelligent search, typo tolerance, distance/price sorting, and availability separation."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.enums import SizeTier, UserRole, VerificationStatus
from app.models.inventory import InventoryItem
from app.models.medicine import Medicine
from app.models.pharmacy import Pharmacy
from app.models.user import User
from app.services.search_service import clear_search_index_cache, normalize_search_query


def _seed_search_fixture(db_session: Session) -> list[Medicine]:
    clear_search_index_cache()
    meds = [
        Medicine(
            source_product_id=101,
            brand_name="Dolo 650 Tablet",
            normalized_name="dolo 650 tablet paracetamol 650mg",
            manufacturer="Micro Labs Ltd",
            dosage_form="tablet",
            pack_size=15.0,
            pack_unit="strip",
            mrp_inr=33.76,
            generic_name="Paracetamol",
            strength="650mg",
            num_active_ingredients=1,
            therapeutic_class="analgesic",
            category="Analgesic / Antipyretic",
            composition="Paracetamol (650mg)",
            is_discontinued=False,
            in_inventory_universe=True,
        ),
        Medicine(
            source_product_id=102,
            brand_name="Omniclav 375 Tablet",
            normalized_name="omniclav 375 tablet amoxycillin 250mg",
            manufacturer="Cipla Ltd",
            dosage_form="tablet",
            pack_size=10.0,
            pack_unit="strip",
            mrp_inr=160.0,
            generic_name="Amoxycillin",
            strength="250mg",
            num_active_ingredients=2,
            therapeutic_class="antibiotic",
            category="Antibiotic / Anti-infective",
            composition="Amoxycillin (250mg) + Clavulanic Acid (125mg)",
            is_discontinued=False,
            in_inventory_universe=True,
        ),
        Medicine(
            source_product_id=103,
            brand_name="Azithral 500 Tablet",
            normalized_name="azithral 500 tablet azithromycin 500mg",
            manufacturer="Alembic",
            dosage_form="tablet",
            pack_size=5.0,
            pack_unit="strip",
            mrp_inr=132.0,
            generic_name="Azithromycin",
            strength="500mg",
            num_active_ingredients=1,
            therapeutic_class="antibiotic",
            category="Antibiotic / Anti-infective",
            composition="Azithromycin (500mg)",
            is_discontinued=False,
            in_inventory_universe=False,
        ),
    ]
    db_session.add_all(meds)
    db_session.flush()

    owners = [
        User(
            email=f"powner{i}@example.com",
            password_hash=hash_password("Pass1234!"),
            full_name=f"Owner {i}",
            role=UserRole.PHARMACY_OWNER,
        )
        for i in range(1, 5)
    ]
    db_session.add_all(owners)
    db_session.flush()

    # Customer reference: Indiranagar (12.9716, 77.6412)
    pharmacies = [
        # 1. Near + fresh + higher price
        Pharmacy(
            owner_id=owners[0].id,
            name="Near Fresh Pharmacy",
            city="Bengaluru",
            locality="Indiranagar",
            latitude=12.9720,
            longitude=77.6420,
            size_tier=SizeTier.LARGE,
            is_verified=True,
        ),
        # 2. Farther (~11 km) + fresh + cheaper price
        Pharmacy(
            owner_id=owners[1].id,
            name="Cheaper Far Pharmacy",
            city="Bengaluru",
            locality="Yelahanka",
            latitude=13.0700,
            longitude=77.6000,
            size_tier=SizeTier.MEDIUM,
            is_verified=True,
        ),
        # 3. Stale listing (updated 72h ago)
        Pharmacy(
            owner_id=owners[2].id,
            name="Stale Listing Pharmacy",
            city="Bengaluru",
            locality="Koramangala",
            latitude=12.9350,
            longitude=77.6240,
            size_tier=SizeTier.SMALL,
            is_verified=False,
        ),
        # 4. Out of stock listing (qty = 0)
        Pharmacy(
            owner_id=owners[3].id,
            name="Zero Stock Pharmacy",
            city="Bengaluru",
            locality="HSR Layout",
            latitude=12.9121,
            longitude=77.6446,
            size_tier=SizeTier.MEDIUM,
            is_verified=True,
        ),
    ]
    db_session.add_all(pharmacies)
    db_session.flush()

    now = datetime.now(timezone.utc)
    inv = [
        InventoryItem(
            pharmacy_id=pharmacies[0].id,
            medicine_id=meds[0].id,
            quantity=30,
            mrp_inr=33.76,
            selling_price_inr=33.0,
            last_updated=now - timedelta(hours=4),
            verification_status=VerificationStatus.VERIFIED,
        ),
        InventoryItem(
            pharmacy_id=pharmacies[1].id,
            medicine_id=meds[0].id,
            quantity=12,
            mrp_inr=33.76,
            selling_price_inr=28.0,
            last_updated=now - timedelta(hours=6),
            verification_status=VerificationStatus.VERIFIED,
        ),
        InventoryItem(
            pharmacy_id=pharmacies[2].id,
            medicine_id=meds[0].id,
            quantity=8,
            mrp_inr=33.76,
            selling_price_inr=30.0,
            last_updated=now - timedelta(hours=72),
            verification_status=VerificationStatus.STALE,
        ),
        InventoryItem(
            pharmacy_id=pharmacies[3].id,
            medicine_id=meds[0].id,
            quantity=0,
            mrp_inr=33.76,
            selling_price_inr=31.0,
            last_updated=now - timedelta(hours=2),
            verification_status=VerificationStatus.VERIFIED,
        ),
    ]
    db_session.add_all(inv)
    db_session.commit()
    return meds


def test_normalize_search_query() -> None:
    assert normalize_search_query("Omniclav375") == "omniclav 375"
    assert normalize_search_query("  Paracetmol 500 mg!! ") == "paracetmol 500mg"


def test_typo_tolerance_and_did_you_mean(client: TestClient, db_session: Session, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "ENABLE_SEMANTIC_MODEL", False)
    _seed_search_fixture(db_session)

    resp = client.get("/api/v1/search/medicines?q=Paracetmol")
    assert resp.status_code == 200
    data = resp.json()
    assert data["did_you_mean"] == "paracetamol"
    assert len(data["results"]) >= 1
    assert data["results"][0]["brand_name"] == "Dolo 650 Tablet"
    assert 0.0 < data["results"][0]["confidence_score"] <= 1.0
    assert "Please consult a doctor or pharmacist" in data["safety_notice"]

    # Compact glued brand+strength query
    compact = client.get("/api/v1/search/medicines?q=omniclav375")
    assert compact.status_code == 200
    assert compact.json()["results"][0]["brand_name"] == "Omniclav 375 Tablet"


def test_search_radius_filter_and_sort(client: TestClient, db_session: Session, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "ENABLE_SEMANTIC_MODEL", False)
    _seed_search_fixture(db_session)

    # Narrow 3 km radius from Indiranagar excludes Yelahanka (~11.8 km) and Koramangala (~4.5 km)
    narrow = client.get(
        "/api/v1/search/medicines?q=Dolo&lat=12.9716&lng=77.6412&radius_km=3"
    )
    assert narrow.status_code == 200
    assert narrow.json()["results"][0]["available_pharmacies_count"] == 1
    assert narrow.json()["results"][0]["min_price_inr"] == 33.0

    # Wide radius (25 km) sees all 3 stocked pharmacies (4th has qty 0)
    wide = client.get(
        "/api/v1/search/medicines?q=Dolo&lat=12.9716&lng=77.6412&radius_km=25&sort_by=price"
    )
    assert wide.status_code == 200
    assert wide.json()["results"][0]["available_pharmacies_count"] == 3
    assert wide.json()["results"][0]["min_price_inr"] == 28.0


def test_availability_separation_and_sorting(client: TestClient, db_session: Session) -> None:
    meds = _seed_search_fixture(db_session)

    by_dist = client.get(
        f"/api/v1/medicines/{meds[0].id}/availability?lat=12.9716&lng=77.6412&sort_by=distance"
    )
    assert by_dist.status_code == 200
    data = by_dist.json()
    assert "Please consult a doctor or pharmacist" in data["safety_notice"]
    assert [p["pharmacy_name"] for p in data["confirmed_available"]] == [
        "Near Fresh Pharmacy",
        "Cheaper Far Pharmacy",
    ]
    assert [p["pharmacy_name"] for p in data["stale_unverified"]] == ["Stale Listing Pharmacy"]
    assert [p["pharmacy_name"] for p in data["out_of_stock"]] == ["Zero Stock Pharmacy"]

    by_price = client.get(
        f"/api/v1/medicines/{meds[0].id}/availability?lat=12.9716&lng=77.6412&sort_by=price"
    )
    assert by_price.status_code == 200
    assert [p["pharmacy_name"] for p in by_price.json()["confirmed_available"]] == [
        "Cheaper Far Pharmacy",
        "Near Fresh Pharmacy",
    ]
