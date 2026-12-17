# API Reference (`/docs/API.md`) — MediWare

**Base URL:** `http://localhost:8000/api/v1`  
**Interactive Docs:** `http://localhost:8000/docs` (Swagger UI) & `http://localhost:8000/redoc`  
**OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## 1. Health & Auth
- `GET /health` — Public database & environment readiness check.
- `POST /auth/register` — Public registration for `customer` or `pharmacy_owner` (optional inline `pharmacy` profile). Rate-limited (`15/minute`).
- `POST /auth/login` — Credential login returning JWT `access_token` + `refresh_token` + `user`. Rate-limited (`15/minute`).
- `POST /auth/refresh` — Exchange `refresh_token` for fresh tokens.
- `GET /auth/me` — Authenticated user profile & owned pharmacy.

## 2. Medicines, Search & Availability
- `GET /medicines` — Paginated catalogue lookup (`q`, `category`, `in_universe_only`).
- `GET /medicines/{medicine_id}` — Medicine details + mandatory safety disclaimer.
- `GET /medicines/{medicine_id}/availability` — Per-pharmacy availability separated into `confirmed_available`, `stale_unverified`, and `out_of_stock` (`lat`, `lng`, `radius_km`, `city`, `sort_by=distance|price`).
- `GET /search/medicines` — 4-stage hybrid search (`q`, `city`, `lat`, `lng`, `radius_km`, `sort_by`, `limit`) with `"Did you mean...?"` typo suggestions and confidence scores. Rate-limited (`60/minute`).

## 3. Pharmacies & Inventory
- `POST /pharmacies` (`pharmacy_owner`) — Register pharmacy with coordinates.
- `GET /pharmacies` & `GET /pharmacies/{id}` — Public pharmacy listing & profile.
- `GET /pharmacies/me/dashboard` (`pharmacy_owner`) — KPIs, category stock breakdown, low-stock watchlist.
- `GET /pharmacies/me/inventory` (`pharmacy_owner`) — Paginated inventory with low-stock filter & dynamic verification status.
- `POST /pharmacies/me/inventory` (`pharmacy_owner`) — Add or upsert stock + log `StockMovement`.
- `PATCH /pharmacies/me/inventory/{item_id}` (`pharmacy_owner`) — Update stock/price/expiry + log `StockMovement`.
- `DELETE /pharmacies/me/inventory/{item_id}` (`pharmacy_owner`) — Delete item + log zeroing `StockMovement`.
- `POST /pharmacies/me/inventory/bulk-csv` (`pharmacy_owner`) — Bulk CSV inventory upload with row-level error reporting.
- `GET /pharmacies/me/stock-movements` (`pharmacy_owner`) — Recent stock movement audit trail.

## 4. Reservations
- `POST /reservations` (`customer`) — Request hold (`status=requested`; stock not deducted).
- `GET /reservations/me` (`customer`) — Customer's reservations (auto-expires overdue requests).
- `GET /reservations/pharmacy` (`pharmacy_owner`) — Incoming pharmacy reservation queue.
- `PATCH /reservations/{id}/accept` (`pharmacy_owner`) — Accept pending request (`requested -> accepted`).
- `PATCH /reservations/{id}/reject` (`pharmacy_owner`) — Reject pending request with `reason`.
- `PATCH /reservations/{id}/complete` (`pharmacy_owner`) — Complete pickup (`accepted -> completed`), decrement inventory & log `StockMovement`.
- `PATCH /reservations/{id}/cancel` (`customer`) — Cancel pending `requested` reservation.

## 5. ML Intelligence & Admin
- `GET /ml/forecast` (`pharmacy_owner`, `admin`) — Weekly demand predictions (`is_prediction=true` + disclaimer).
- `GET /ml/anomalies` (`pharmacy_owner`, `admin`) — Flagged stock anomaly alerts.
- `POST /ml/anomalies/scan` (`pharmacy_owner`, `admin`) — Run IsolationForest + rule anomaly scan.
- `PATCH /ml/anomalies/{id}/review` (`pharmacy_owner`, `admin`) — Mark anomaly `confirmed` or `dismissed`.
- `GET /ml/shortages` (Public) — Regional per-molecule shortage risk scores (`low`/`medium`/`high`, labelled as risk indicators).
- `GET /ml/metrics` (`admin`) — Offline evaluation reports (`forecast`, `anomaly`, `shortage`, `search`).
- `GET /admin/overview` (`admin`) — Locality availability, search trends, commonly unavailable medicines, shortage trends.
- `GET /admin/pharmacies` (`admin`) & `PATCH /admin/pharmacies/{id}/verify` (`admin`) — Pharmacy management.
- `GET /admin/users` (`admin`) & `PATCH /admin/users/{id}/active` (`admin`) — User account management.
