"""Phase 5 tests: demand forecasting API, anomaly scan & review, shortage risk API, and metrics RBAC."""

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.analytics import ShortageRiskScore
from app.models.enums import MovementType, ReviewStatus, RiskLevel, UserRole
from app.models.inventory import StockMovement
from app.models.medicine import Medicine
from app.models.user import User


def _setup_ml_fixture(client: TestClient, db_session: Session):
    med = Medicine(
        source_product_id=801,
        brand_name="Dolo 650 Tablet",
        normalized_name="dolo 650 tablet paracetamol 650mg",
        manufacturer="Micro Labs",
        dosage_form="tablet",
        mrp_inr=33.76,
        generic_name="Paracetamol",
        strength="650mg",
        category="Analgesic / Antipyretic",
        is_discontinued=False,
        in_inventory_universe=True,
    )
    db_session.add(med)
    db_session.commit()
    db_session.refresh(med)

    owner_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ml_owner@example.com",
            "password": "OwnerPassword123!",
            "full_name": "ML Owner",
            "role": "pharmacy_owner",
            "city": "Bengaluru",
            "locality": "Indiranagar",
            "pharmacy": {
                "name": "ML Pharmacy",
                "city": "Bengaluru",
                "locality": "Indiranagar",
                "latitude": 12.9716,
                "longitude": 77.6412,
                "size_tier": "medium",
            },
        },
    ).json()
    owner_token = owner_resp["access_token"]
    pharmacy_id = owner_resp["user"]["pharmacy"]["id"]

    client.post(
        "/api/v1/pharmacies/me/inventory",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"medicine_id": med.id, "quantity": 40, "selling_price_inr": 30.0},
    )

    # Seed normal daily usage + one sudden-zero anomaly movement
    now = datetime.now(timezone.utc)
    for d in range(10, 1, -1):
        db_session.add(
            StockMovement(
                pharmacy_id=pharmacy_id,
                medicine_id=med.id,
                movement_type=MovementType.DAILY_SYNC,
                quantity_delta=-4,
                opening_stock=44,
                closing_stock=40,
                source="test_history",
                recorded_at=now - timedelta(days=d),
            )
        )
    db_session.add(
        StockMovement(
            pharmacy_id=pharmacy_id,
            medicine_id=med.id,
            movement_type=MovementType.DAILY_SYNC,
            quantity_delta=-25,
            opening_stock=25,
            closing_stock=0,
            source="test_anomaly",
            recorded_at=now - timedelta(days=1),
        )
    )

    db_session.add(
        ShortageRiskScore(
            week_start=date(2026, 12, 3),
            region="Bengaluru",
            molecule="Azithromycin",
            category="Antibiotic / Anti-infective",
            risk_score=0.68,
            risk_level=RiskLevel.HIGH,
            avg_days_of_cover=1.4,
            sku_stockout_share=0.32,
            unavailable_search_share=0.45,
            is_prediction=True,
        )
    )

    admin = User(
        email="ml_admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        full_name="ML Admin",
        role=UserRole.ADMIN,
    )
    cust = User(
        email="ml_cust@example.com",
        password_hash=hash_password("CustPass123!"),
        full_name="ML Cust",
        role=UserRole.CUSTOMER,
    )
    db_session.add_all([admin, cust])
    db_session.commit()

    admin_token = client.post(
        "/api/v1/auth/login", json={"email": "ml_admin@example.com", "password": "AdminPass123!"}
    ).json()["access_token"]
    cust_token = client.post(
        "/api/v1/auth/login", json={"email": "ml_cust@example.com", "password": "CustPass123!"}
    ).json()["access_token"]

    return med.id, pharmacy_id, owner_token, admin_token, cust_token


def test_forecast_and_shortage_endpoints_and_rbac(client: TestClient, db_session: Session) -> None:
    med_id, pharmacy_id, owner_token, admin_token, cust_token = _setup_ml_fixture(client, db_session)

    # Customer cannot access forecast or admin metrics
    assert (
        client.get("/api/v1/ml/forecast", headers={"Authorization": f"Bearer {cust_token}"}).status_code
        == 403
    )
    assert (
        client.get("/api/v1/ml/metrics", headers={"Authorization": f"Bearer {owner_token}"}).status_code
        == 403
    )

    fc = client.get(
        f"/api/v1/ml/forecast?medicine_id={med_id}&horizon_weeks=2",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert fc.status_code == 200
    body = fc.json()
    assert len(body) == 1
    assert body[0]["is_prediction"] is True
    assert len(body[0]["predictions"]) == 2
    assert "prediction" in body[0]["disclaimer"].lower()

    shortages = client.get("/api/v1/ml/shortages?region=Bengaluru&risk_level=high")
    assert shortages.status_code == 200
    sdata = shortages.json()
    assert sdata["is_prediction"] is True
    assert "not confirmed unavailability" in sdata["disclaimer"].lower()
    assert sdata["items"][0]["molecule"] == "Azithromycin"

    metrics = client.get("/api/v1/ml/metrics", headers={"Authorization": f"Bearer {admin_token}"})
    assert metrics.status_code == 200
    assert "shortage" in metrics.json()


def test_anomaly_scan_and_review_workflow(client: TestClient, db_session: Session) -> None:
    _, pharmacy_id, owner_token, _, cust_token = _setup_ml_fixture(client, db_session)

    scan = client.post(
        "/api/v1/ml/anomalies/scan",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert scan.status_code == 200
    assert scan.json()["alerts_created"] >= 1

    alerts = client.get(
        "/api/v1/ml/anomalies",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert alerts.status_code == 200
    items = alerts.json()
    assert len(items) >= 1
    alert_id = items[0]["id"]
    assert items[0]["review_status"] == ReviewStatus.PENDING.value

    # Customer cannot review anomaly
    assert (
        client.patch(
            f"/api/v1/ml/anomalies/{alert_id}/review",
            headers={"Authorization": f"Bearer {cust_token}"},
            json={"review_status": "confirmed"},
        ).status_code
        == 403
    )

    rev = client.patch(
        f"/api/v1/ml/anomalies/{alert_id}/review",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"review_status": "confirmed", "notes": "Verified manual count mismatch"},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "confirmed"
    assert rev.json()["notes"] == "Verified manual count mismatch"
