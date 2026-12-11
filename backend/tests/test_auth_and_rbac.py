"""Phase 1 tests: healthcheck, registration, login, JWT refresh, RBAC, and validation."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app"] == "MediFind"


def test_customer_register_login_and_me(client: TestClient) -> None:
    reg_payload = {
        "email": "asha@example.com",
        "password": "StrongPassword123",
        "full_name": "Asha Customer",
        "role": "customer",
        "city": "Bengaluru",
        "locality": "Indiranagar",
        "latitude": 12.9716,
        "longitude": 77.5946,
    }
    resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "asha@example.com"
    assert data["user"]["role"] == "customer"
    assert "access_token" in data and "refresh_token" in data

    # Duplicate email rejected
    dup_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_resp.status_code == 409

    # Login succeeds
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "StrongPassword123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # /auth/me returns profile
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Asha Customer"

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401


def test_cannot_self_register_as_admin(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@example.com",
            "password": "StrongPassword123",
            "full_name": "Bad Actor",
            "role": "admin",
        },
    )
    assert resp.status_code == 422


def test_pharmacy_owner_registration_and_rbac(client: TestClient, db_session: Session) -> None:
    # 1. Register customer
    cust_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "cust1@example.com",
            "password": "StrongPassword123",
            "full_name": "Customer One",
            "role": "customer",
        },
    )
    cust_token = cust_resp.json()["access_token"]

    # Customer cannot register a pharmacy or hit admin endpoints
    assert (
        client.post(
            "/api/v1/pharmacies",
            headers={"Authorization": f"Bearer {cust_token}"},
            json={
                "name": "Unauthorized Pharmacy",
                "city": "Bengaluru",
                "locality": "Jayanagar",
                "latitude": 12.925,
                "longitude": 77.593,
            },
        ).status_code
        == 403
    )
    assert (
        client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {cust_token}"}).status_code
        == 403
    )

    # 2. Register pharmacy owner without pharmacy first, then register pharmacy
    owner_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "owner1@example.com",
            "password": "StrongPassword123",
            "full_name": "Kaveri Owner",
            "role": "pharmacy_owner",
            "city": "Bengaluru",
        },
    )
    assert owner_resp.status_code == 201
    owner_token = owner_resp.json()["access_token"]

    # Invalid coordinates rejected
    bad_coord = client.post(
        "/api/v1/pharmacies",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "Bad Coord Pharmacy",
            "city": "Bengaluru",
            "locality": "Indiranagar",
            "latitude": 120.0,
            "longitude": 77.6,
        },
    )
    assert bad_coord.status_code == 422

    # Valid pharmacy creation
    pharm_resp = client.post(
        "/api/v1/pharmacies",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "Kaveri Medicals",
            "city": "Bengaluru",
            "locality": "Jayanagar",
            "latitude": 12.9288,
            "longitude": 77.5862,
            "size_tier": "medium",
        },
    )
    assert pharm_resp.status_code == 201
    pharmacy_id = pharm_resp.json()["id"]
    assert pharm_resp.json()["is_verified"] is False

    # Owner cannot register a second pharmacy
    dup_pharm = client.post(
        "/api/v1/pharmacies",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "Second Pharmacy",
            "city": "Bengaluru",
            "locality": "Whitefield",
            "latitude": 12.9698,
            "longitude": 77.75,
        },
    )
    assert dup_pharm.status_code == 409

    # Owner cannot access admin endpoints
    assert (
        client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {owner_token}"}).status_code
        == 403
    )

    # 3. Seed an admin directly in DB and verify admin RBAC
    admin_user = User(
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        full_name="System Admin",
        role=UserRole.ADMIN,
    )
    db_session.add(admin_user)
    db_session.commit()

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    overview = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert overview.status_code == 200
    assert overview.json()["total_pharmacies"] == 1

    verify_resp = client.patch(
        f"/api/v1/admin/pharmacies/{pharmacy_id}/verify?is_verified=true",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["is_verified"] is True

    # Public pharmacy listing & detail
    list_resp = client.get("/api/v1/pharmacies?city=Bengaluru")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1
    detail_resp = client.get(f"/api/v1/pharmacies/{pharmacy_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["is_verified"] is True
    assert client.get("/api/v1/pharmacies/99999").status_code == 404


def test_inline_pharmacy_registration_on_signup(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "inline_owner@example.com",
            "password": "StrongPassword123",
            "full_name": "Inline Owner",
            "role": "pharmacy_owner",
            "pharmacy": {
                "name": "Metro Chemists",
                "city": "Chennai",
                "locality": "Adyar",
                "latitude": 13.0012,
                "longitude": 80.2565,
                "size_tier": "large",
            },
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["pharmacy"]["name"] == "Metro Chemists"
    assert data["user"]["pharmacy"]["city"] == "Chennai"


def test_refresh_token_and_unauthenticated_rejection(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "StrongPassword123",
            "full_name": "Refresh User",
            "role": "customer",
        },
    ).json()

    # Using access_token on refresh endpoint must fail
    bad_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": reg["access_token"]})
    assert bad_refresh.status_code == 401

    good_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": reg["refresh_token"]})
    assert good_refresh.status_code == 200
    assert "access_token" in good_refresh.json()
