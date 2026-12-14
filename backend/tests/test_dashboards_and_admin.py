"""Phase 6 tests: pharmacy dashboard aggregations, admin analytics overview, and user/pharmacy management."""

from datetime import date, datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.analytics import SearchLog, ShortageRiskScore
from app.models.enums import RiskLevel, UserRole
from app.models.medicine import Medicine
from app.models.user import User


def test_pharmacy_and_admin_dashboards(client: TestClient, db_session: Session) -> None:
    med = Medicine(
        source_product_id=901,
        brand_name="Crocin Advance Tablet",
        normalized_name="crocin advance tablet paracetamol 500mg",
        manufacturer="Haleon",
        dosage_form="tablet",
        mrp_inr=20.0,
        generic_name="Paracetamol",
        strength="500mg",
        category="Analgesic / Antipyretic",
        is_discontinued=False,
        in_inventory_universe=True,
    )
    db_session.add(med)

    admin = User(
        email="dash_admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        full_name="Dash Admin",
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(med)
    db_session.refresh(admin)

    owner_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dash_owner@example.com",
            "password": "OwnerPassword123!",
            "full_name": "Dash Owner",
            "role": "pharmacy_owner",
            "city": "Chennai",
            "locality": "Adyar",
            "pharmacy": {
                "name": "Adyar Care Pharmacy",
                "city": "Chennai",
                "locality": "Adyar",
                "latitude": 13.0012,
                "longitude": 80.2565,
                "size_tier": "large",
            },
        },
    ).json()
    owner_token = owner_resp["access_token"]
    owner_id = owner_resp["user"]["id"]

    # Add low stock item (qty=5 <= 10)
    client.post(
        "/api/v1/pharmacies/me/inventory",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"medicine_id": med.id, "quantity": 5, "selling_price_inr": 19.0},
    )

    # Seed search logs & shortage score
    db_session.add_all(
        [
            SearchLog(
                query_text="paracetamol",
                matched_query="paracetamol",
                matched_medicine_id=med.id,
                city="Chennai",
                results_count=1,
                result_status="available",
                searched_at=datetime.now(timezone.utc),
            ),
            SearchLog(
                query_text="oseltamivir",
                matched_query="oseltamivir",
                city="Chennai",
                results_count=0,
                result_status="unavailable",
                searched_at=datetime.now(timezone.utc),
            ),
            ShortageRiskScore(
                week_start=date(2026, 12, 3),
                region="Chennai",
                molecule="Oseltamivir",
                category="Antiviral",
                risk_score=0.62,
                risk_level=RiskLevel.HIGH,
                is_prediction=True,
            ),
        ]
    )
    db_session.commit()

    # Pharmacy owner dashboard
    pdash = client.get(
        "/api/v1/pharmacies/me/dashboard",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert pdash.status_code == 200
    pdata = pdash.json()
    assert pdata["total_skus"] == 1
    assert pdata["low_stock_count"] == 1
    assert pdata["low_stock_items"][0]["brand_name"] == "Crocin Advance Tablet"
    assert pdata["stock_by_category"][0]["category"] == "Analgesic / Antipyretic"

    # Owner cannot access admin management endpoints
    assert (
        client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {owner_token}"}).status_code
        == 403
    )

    # Admin login & dashboard checks
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": "dash_admin@example.com", "password": "AdminPass123!"},
    ).json()["access_token"]

    ov = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert ov.status_code == 200
    odata = ov.json()
    assert odata["total_pharmacies"] == 1
    assert odata["availability_by_locality"][0]["locality"] == "Adyar"
    assert any(t["query"] == "Oseltamivir" for t in odata["commonly_unavailable_medicines"])
    assert odata["shortage_trends"][0]["molecule"] == "Oseltamivir"
    assert "risk indicators" in odata["shortage_disclaimer"].lower()

    pharms = client.get("/api/v1/admin/pharmacies", headers={"Authorization": f"Bearer {admin_token}"})
    assert pharms.status_code == 200
    assert pharms.json()[0]["owner_email"] == "dash_owner@example.com"

    users = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users.status_code == 200
    assert len(users.json()) >= 2

    # Admin cannot deactivate themselves
    assert (
        client.patch(
            f"/api/v1/admin/users/{admin.id}/active?is_active=false",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code
        == 400
    )

    # Admin can deactivate/reactivate another user
    deact = client.patch(
        f"/api/v1/admin/users/{owner_id}/active?is_active=false",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False
