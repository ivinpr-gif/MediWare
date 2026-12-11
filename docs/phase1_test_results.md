# MediFind — Phase 1 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **6 passed, 0 failed** (duration: `3.78s`)
- **Core Backend Coverage:** **96%** (`654` statements, `24` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `test_health_endpoint` | PASSED | `GET /api/v1/health` returns `200`, `status: "ok"`, `app: "MediFind"` |
| `test_customer_register_login_and_me` | PASSED | Customer registration (`201`), duplicate email rejection (`409`), login (`200`), `/auth/me` (`200`), bad password (`401`) |
| `test_cannot_self_register_as_admin` | PASSED | Public registration with `role="admin"` rejected (`422`) |
| `test_pharmacy_owner_registration_and_rbac` | PASSED | Role guards (`customer`/`pharmacy_owner` blocked `403` from admin routes; `customer` blocked `403` from `POST /pharmacies`), invalid lat/long (`422`), duplicate pharmacy (`409`), admin verification (`200`), pharmacy listing & 404 |
| `test_inline_pharmacy_registration_on_signup` | PASSED | Creating `pharmacy_owner` + nested `Pharmacy` profile atomically (`201`) |
| `test_refresh_token_and_unauthenticated_rejection` | PASSED | Missing token (`401`), access token rejected on `/auth/refresh` (`401`), valid refresh token accepted (`200`) |

---

## 2. Frontend Test Suite (`Vitest` + Testing Library)
- **Command:** `npm test` (run in `%LOCALAPPDATA%\medifind_frontend` synced from `z:\Antigravity\frontend`)
- **Result:** **1 test file passed, 2 passed, 0 failed** (`79ms` test execution, `1.39s` total)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `renders safety disclaimer and home heading` | PASSED | Persistent safety disclaimer contains *"Please consult a doctor or pharmacist before using any alternative"* and home page renders |
| `toggles pharmacy profile fields on registration when selecting Pharmacy Owner` | PASSED | Pharmacy Name, Latitude, and Longitude inputs appear dynamically only for `Pharmacy Owner` |

---

## 3. TypeScript & Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Exited 0** (`1645` modules transformed, built in `1.36s`)

---

## 4. Live App Verification (`uvicorn` + `vite`)
- Started `uvicorn app.main:app` on `http://127.0.0.1:8000` and `vite` on `http://127.0.0.1:5173`.
- Verified live HTTP responses:
  - `GET http://127.0.0.1:8000/api/v1/health` -> `200` (`{'status': 'ok', 'app': 'MediFind', 'environment': 'development', 'database': 'sqlite'}`)
  - `GET http://127.0.0.1:8000/docs` -> `200`
  - `GET http://127.0.0.1:5173/` -> `200` (contains `MediFind`)
  - `POST http://127.0.0.1:8000/api/v1/auth/register` (`pharmacy_owner` + pharmacy) -> `201`
  - `GET http://127.0.0.1:8000/api/v1/auth/me` with Bearer token -> `200` (`pharmacy_owner`)
- **Note:** Automated Chrome UI interaction via `browser` subagent could not execute because `chrome_devtools` MCP is not available in this environment.
