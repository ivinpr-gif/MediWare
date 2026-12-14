"""Phase 4 tests: reservation state machine, RBAC, expiry, and completion stock updates."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import ReservationStatus
from app.models.inventory import InventoryItem, StockMovement
from app.models.medicine import Medicine
from app.models.reservation import Reservation


def _setup_reservation_actors(client: TestClient, db_session: Session):
    med = Medicine(
        source_product_id=701,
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
            "email": "res_owner@example.com",
            "password": "OwnerPassword123!",
            "full_name": "Res Owner",
            "role": "pharmacy_owner",
            "city": "Bengaluru",
            "locality": "Indiranagar",
            "pharmacy": {
                "name": "Indiranagar Meds",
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

    other_owner_token = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other_owner@example.com",
            "password": "OwnerPassword123!",
            "full_name": "Other Owner",
            "role": "pharmacy_owner",
            "city": "Bengaluru",
            "locality": "Jayanagar",
            "pharmacy": {
                "name": "Jayanagar Meds",
                "city": "Bengaluru",
                "locality": "Jayanagar",
                "latitude": 12.9288,
                "longitude": 77.5862,
                "size_tier": "small",
            },
        },
    ).json()["access_token"]

    inv_resp = client.post(
        "/api/v1/pharmacies/me/inventory",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"medicine_id": med.id, "quantity": 10, "selling_price_inr": 30.0},
    )
    assert inv_resp.status_code == 201
    item_id = inv_resp.json()["id"]

    cust_token = client.post(
        "/api/v1/auth/register",
        json={
            "email": "res_cust@example.com",
            "password": "CustPassword123!",
            "full_name": "Res Customer",
            "role": "customer",
            "city": "Bengaluru",
            "latitude": 12.9720,
            "longitude": 77.6420,
        },
    ).json()["access_token"]

    return med.id, pharmacy_id, item_id, cust_token, owner_token, other_owner_token


def test_reservation_happy_path_updates_stock_only_on_completion(
    client: TestClient, db_session: Session
) -> None:
    med_id, pharmacy_id, item_id, cust_token, owner_token, other_owner_token = _setup_reservation_actors(
        client, db_session
    )

    # 1. Customer submits reservation -> status is requested, NOT confirmed, inventory untouched (still 10)
    create_resp = client.post(
        "/api/v1/reservations",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"pharmacy_id": pharmacy_id, "medicine_id": med_id, "quantity": 3},
    )
    assert create_resp.status_code == 201
    res_data = create_resp.json()
    res_id = res_data["id"]
    assert res_data["status"] == "requested"
    assert "Awaiting pharmacy confirmation" in res_data["confirmation_note"]
    assert res_data["distance_km"] is not None

    # Check stock is still 10
    inv_item = db_session.get(InventoryItem, item_id)
    assert inv_item.quantity == 10

    # Customer cannot accept own reservation; other pharmacy owner cannot touch it
    assert (
        client.patch(
            f"/api/v1/reservations/{res_id}/accept",
            headers={"Authorization": f"Bearer {cust_token}"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/reservations/{res_id}/accept",
            headers={"Authorization": f"Bearer {other_owner_token}"},
        ).status_code
        == 404
    )

    # Cannot complete before accept
    assert (
        client.patch(
            f"/api/v1/reservations/{res_id}/complete",
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 409
    )

    # 2. Pharmacy accepts -> status accepted, stock still 10 until pickup completion
    acc_resp = client.patch(
        f"/api/v1/reservations/{res_id}/accept",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert acc_resp.status_code == 200
    assert acc_resp.json()["status"] == "accepted"
    assert "Confirmed by pharmacy" in acc_resp.json()["confirmation_note"]
    db_session.refresh(inv_item)
    assert inv_item.quantity == 10

    # 3. Pharmacy completes -> status completed, stock decremented 10 -> 7, StockMovement logged
    comp_resp = client.patch(
        f"/api/v1/reservations/{res_id}/complete",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert comp_resp.status_code == 200
    assert comp_resp.json()["status"] == "completed"
    db_session.refresh(inv_item)
    assert inv_item.quantity == 7

    movements = db_session.query(StockMovement).filter_by(pharmacy_id=pharmacy_id, medicine_id=med_id).all()
    assert movements[-1].quantity_delta == -3
    assert movements[-1].opening_stock == 10
    assert movements[-1].closing_stock == 7


def test_reservation_reject_cancel_and_auto_expire(client: TestClient, db_session: Session) -> None:
    med_id, pharmacy_id, item_id, cust_token, owner_token, _ = _setup_reservation_actors(client, db_session)

    # Excessive quantity rejected
    too_many = client.post(
        "/api/v1/reservations",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"pharmacy_id": pharmacy_id, "medicine_id": med_id, "quantity": 25},
    )
    assert too_many.status_code == 400

    # Rejection flow
    r1 = client.post(
        "/api/v1/reservations",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"pharmacy_id": pharmacy_id, "medicine_id": med_id, "quantity": 2},
    ).json()["id"]
    rej = client.patch(
        f"/api/v1/reservations/{r1}/reject",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"reason": "batch_recalled"},
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"
    assert rej.json()["status_detail"] == "batch_recalled"

    # Customer cancel flow
    r2 = client.post(
        "/api/v1/reservations",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"pharmacy_id": pharmacy_id, "medicine_id": med_id, "quantity": 1},
    ).json()["id"]
    can = client.patch(
        f"/api/v1/reservations/{r2}/cancel",
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert can.status_code == 200
    assert can.json()["status_detail"] == "cancelled_by_customer"

    # Auto-expiration when expires_at is in the past
    r3 = client.post(
        "/api/v1/reservations",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"pharmacy_id": pharmacy_id, "medicine_id": med_id, "quantity": 1},
    ).json()["id"]
    row = db_session.get(Reservation, r3)
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    db_session.commit()

    cust_list = client.get(
        "/api/v1/reservations/me",
        headers={"Authorization": f"Bearer {cust_token}"},
    ).json()
    expired_item = next(item for item in cust_list["items"] if item["id"] == r3)
    assert expired_item["status"] == ReservationStatus.EXPIRED.value
    assert db_session.get(InventoryItem, item_id).quantity == 10
