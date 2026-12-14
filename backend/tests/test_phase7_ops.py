"""Phase 7 tests: OpenAPI docs, rate limiting enforcement, and standalone demo seeding."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.scripts.seed_demo import seed_standalone_demo


def test_openapi_schema_exposes_core_endpoints(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json()["paths"]
    for required in (
        "/api/v1/health",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/search/medicines",
        "/api/v1/medicines/{medicine_id}/availability",
        "/api/v1/pharmacies/me/inventory",
        "/api/v1/pharmacies/me/dashboard",
        "/api/v1/reservations",
        "/api/v1/ml/forecast",
        "/api/v1/ml/anomalies",
        "/api/v1/ml/shortages",
        "/api/v1/admin/overview",
    ):
        assert required in paths, f"Missing OpenAPI route: {required}"


def test_auth_rate_limiting_returns_429(client: TestClient) -> None:
    limiter.enabled = True
    limiter.reset()
    statuses = []
    for i in range(20):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": f"nobody{i}@example.com", "password": "BadPassword123"},
        )
        statuses.append(r.status_code)
    assert 429 in statuses
    limiter.reset()


def test_standalone_demo_seed_is_idempotent(db_session: Session) -> None:
    first = seed_standalone_demo(db_session)
    assert first["status"] == "seeded_standalone"
    assert first["medicines"] == 3
    second = seed_standalone_demo(db_session)
    assert second["status"] == "already_seeded"
