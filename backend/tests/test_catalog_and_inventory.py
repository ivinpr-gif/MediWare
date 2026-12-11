"""Phase 2 tests: catalogue cleaning, inventory CRUD, CSV bulk upload, and stock movements."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.medicine import Medicine
from app.services.catalog_cleaner import clean_catalog_rows


def _register_owner(client: TestClient, email: str, pharmacy_name: str) -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "OwnerPassword123!",
            "full_name": "Pharmacy Owner",
            "role": "pharmacy_owner",
            "city": "Bengaluru",
            "locality": "Indiranagar",
            "pharmacy": {
                "name": pharmacy_name,
                "city": "Bengaluru",
                "locality": "Indiranagar",
                "latitude": 12.9716,
                "longitude": 77.6412,
                "size_tier": "medium",
            },
        },
    )
    assert resp.status_code == 201
    return resp.json()["access_token"]


def _seed_sample_medicines(db_session: Session) -> list[Medicine]:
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
            brand_name="Augmentin 625 Duo Tablet",
            normalized_name="augmentin 625 duo tablet amoxycillin 500mg",
            manufacturer="GSK",
            dosage_form="tablet",
            pack_size=10.0,
            pack_unit="strip",
            mrp_inr=223.42,
            generic_name="Amoxycillin",
            strength="500mg",
            num_active_ingredients=2,
            therapeutic_class="antibiotic",
            category="Antibiotic / Anti-infective",
            composition="Amoxycillin (500mg) + Clavulanic Acid (125mg)",
            is_discontinued=False,
            in_inventory_universe=True,
        ),
    ]
    db_session.add_all(meds)
    db_session.commit()
    for m in meds:
        db_session.refresh(m)
    return meds


def test_catalog_cleaner_deduplicates_and_reports_quality() -> None:
    raw = [
        {
            "product_id": "1",
            "brand_name": "Dolo 650 Tablet",
            "manufacturer": "Micro Labs",
            "dosage_form": "tablet",
            "pack_size": "15.0",
            "pack_unit": "strip",
            "mrp_inr": "33.76",
            "generic_name": "Paracetamol",
            "strength": "650mg",
            "num_active_ingredients": "1",
            "therapeutic_class": "analgesic",
            "is_discontinued": "False",
            "composition": "",
            "category": "",
            "in_inventory_universe": "False",
        },
        {
            "product_id": "2",
            "brand_name": "Dolo 650 Tablet",
            "manufacturer": "Micro Labs",
            "dosage_form": "tablet",
            "pack_size": "15.0",
            "pack_unit": "strip",
            "mrp_inr": "33.76",
            "generic_name": "Paracetamol",
            "strength": "650mg",
            "num_active_ingredients": "1",
            "therapeutic_class": "analgesic",
            "is_discontinued": "False",
            "composition": "Paracetamol (650mg)",
            "category": "Analgesic / Antipyretic",
            "in_inventory_universe": "True",
        },
        {
            "product_id": "3",
            "brand_name": "Zero Price Syrup",
            "manufacturer": "Test Pharma",
            "dosage_form": "syrup",
            "pack_size": "",
            "pack_unit": "",
            "mrp_inr": "0",
            "generic_name": "Cetirizine",
            "strength": "",
            "num_active_ingredients": "1",
            "therapeutic_class": "antihistamine",
            "is_discontinued": "True",
            "composition": "",
            "category": "",
            "in_inventory_universe": "False",
        },
    ]

    cleaned, report = clean_catalog_rows(raw)
    assert report.total_rows_read == 3
    assert report.exact_duplicates_removed == 1
    assert report.rows_loaded == 2
    assert report.mrp_nonpositive_nullified == 1
    assert report.missing_strength_count == 1
    assert report.missing_pack_metadata_count == 1
    assert report.discontinued_count == 1
    # Preferred the stocked universe record on duplicate collapse
    dolo = next(r for r in cleaned if r["brand_name"] == "Dolo 650 Tablet")
    assert dolo["in_inventory_universe"] is True
    assert dolo["category"] == "Analgesic / Antipyretic"
    zero = next(r for r in cleaned if r["brand_name"] == "Zero Price Syrup")
    assert zero["mrp_inr"] is None
    assert zero["category"] == "Allergy & Respiratory"


def test_inventory_crud_rbac_and_stock_movements(client: TestClient, db_session: Session) -> None:
    meds = _seed_sample_medicines(db_session)
    owner_a_token = _register_owner(client, "ownera@example.com", "Alpha Chemists")
    owner_b_token = _register_owner(client, "ownerb@example.com", "Beta Chemists")

    cust_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "cust_inv@example.com",
            "password": "CustomerPassword123!",
            "full_name": "Cust Inv",
            "role": "customer",
        },
    )
    cust_token = cust_resp.json()["access_token"]

    # Customer cannot view or modify pharmacy inventory
    assert (
        client.get("/api/v1/pharmacies/me/inventory", headers={"Authorization": f"Bearer {cust_token}"}).status_code
        == 403
    )

    # Medicine lookup includes mandatory safety disclaimer
    med_list = client.get("/api/v1/medicines?q=Dolo")
    assert med_list.status_code == 200
    assert med_list.json()["total"] == 1
    assert "Please consult a doctor or pharmacist" in med_list.json()["safety_notice"]

    # Add inventory item
    add_resp = client.post(
        "/api/v1/pharmacies/me/inventory",
        headers={"Authorization": f"Bearer {owner_a_token}"},
        json={
            "medicine_id": meds[0].id,
            "quantity": 25,
            "selling_price_inr": 31.0,
            "expiry_date": "2027-08-15",
        },
    )
    assert add_resp.status_code == 201
    item_id = add_resp.json()["id"]
    assert add_resp.json()["verification_status"] == "verified"

    # Update inventory item quantity & price
    patch_resp = client.patch(
        f"/api/v1/pharmacies/me/inventory/{item_id}",
        headers={"Authorization": f"Bearer {owner_a_token}"},
        json={"quantity": 18, "selling_price_inr": 30.5},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["quantity"] == 18

    # Cross-owner isolation
    cross_patch = client.patch(
        f"/api/v1/pharmacies/me/inventory/{item_id}",
        headers={"Authorization": f"Bearer {owner_b_token}"},
        json={"quantity": 1},
    )
    assert cross_patch.status_code == 404

    # Stock movements recorded both restock (+25) and adjustment (-7)
    mov_resp = client.get(
        "/api/v1/pharmacies/me/stock-movements",
        headers={"Authorization": f"Bearer {owner_a_token}"},
    )
    assert mov_resp.status_code == 200
    movements = mov_resp.json()
    assert len(movements) == 2
    assert movements[0]["quantity_delta"] == -7
    assert movements[0]["opening_stock"] == 25
    assert movements[0]["closing_stock"] == 18

    # Delete item logs zeroing movement
    del_resp = client.delete(
        f"/api/v1/pharmacies/me/inventory/{item_id}",
        headers={"Authorization": f"Bearer {owner_a_token}"},
    )
    assert del_resp.status_code == 204
    mov_after = client.get(
        "/api/v1/pharmacies/me/stock-movements",
        headers={"Authorization": f"Bearer {owner_a_token}"},
    ).json()
    assert mov_after[0]["closing_stock"] == 0
    assert mov_after[0]["quantity_delta"] == -18


def test_inventory_bulk_csv_upload(client: TestClient, db_session: Session) -> None:
    _seed_sample_medicines(db_session)
    owner_token = _register_owner(client, "csv_owner@example.com", "CSV Pharmacy")

    csv_body = (
        "source_product_id,quantity,selling_price_inr,expiry_date\n"
        "101,40,30.00,2027-10-01\n"
        "102,15,210.50,\n"
        "999999,10,50.00,\n"
        "101,-5,30.00,\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/pharmacies/me/inventory/bulk-csv",
        headers={"Authorization": f"Bearer {owner_token}"},
        files={"file": ("stock.csv", csv_body, "text/csv")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["created"] == 2
    assert data["updated"] == 0
    assert data["skipped"] == 2
    assert len(data["errors"]) == 2

    inv = client.get(
        "/api/v1/pharmacies/me/inventory",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    assert inv["total"] == 2


def test_ingest_catalog_from_multi_csv_zip(db_session: Session, tmp_path) -> None:
    import zipfile
    from app.services.catalog_cleaner import ingest_catalog

    zip_file = tmp_path / "bundle.zip"
    with zipfile.ZipFile(zip_file, "w") as zf:
        zf.writestr("pharmacy_dataset/users.csv", "user_id,role\n1,customer\n")
        zf.writestr(
            "pharmacy_dataset/medicine_catalog.csv",
            "product_id,brand_name,manufacturer,dosage_form,pack_size,pack_unit,mrp_inr,generic_name,strength,num_active_ingredients,therapeutic_class,is_discontinued,composition,category,in_inventory_universe\n"
            "501,Calpol 500 Tablet,GSK,tablet,15,strip,15.5,Paracetamol,500mg,1,analgesic,False,Paracetamol (500mg),Analgesic / Antipyretic,True\n",
        )

    report = ingest_catalog(db_session, zip_file, replace_existing=True)
    assert report.rows_loaded == 1
    assert report.in_inventory_universe_count == 1
