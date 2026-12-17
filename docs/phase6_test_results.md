# MediWare — Phase 6 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **19 passed, 0 failed** (duration: `13.97s`)
- **Core Backend Coverage:** **91%** (`2,263` statements, `209` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| Phase 1–5 suites (18 tests) | PASSED | Auth, RBAC, catalogue, inventory, search, availability, reservations, ML APIs |
| `test_pharmacy_and_admin_dashboards` | PASSED | Pharmacy dashboard KPIs & category stats; owner blocked (`403`) from `/admin/users`; admin overview returns locality availability, unavailable searches, and shortage disclaimer; admin pharmacy/user lists & self-deactivation guard (`400`) |

---

## 2. Frontend Test Suite (`Vitest` + Testing Library)
- **Command:** `npm test`
- **Result:** **5 test files passed, 9 passed, 0 failed** (`626ms` tests, `2.10s` total)

| Test Case | Status | Verified Behavior |
|---|---|---|
| Phase 1–4 suites (7 tests) | PASSED | Auth, Inventory guard, Search & Availability, Reservations UI |
| `Dashboards.test.tsx` (2 tests) | PASSED | Pharmacy Dashboard renders KPIs, `AI Prediction (LinearRegression) — Estimate Only` badge, and anomaly `Confirm` button; Shortages page renders `Azithromycin`, `high (65%)`, and risk-indicator disclaimer |

---

## 3. TypeScript & Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Exited 0** (`2,113` modules transformed, built in `3.20s`)

---

## 4. Live Server Verification (`uvicorn` + `vite` against seeded DB)
- `GET /api/v1/pharmacies/me/dashboard` (`owner3001@medifind.org`) -> `200` (`Metro Chemists - Indiranagar`, `skus=247`, `pending_anomalies=103`)
- `GET /api/v1/admin/overview` (`admin@medifind.org`) -> `200` (`pharmacies=36`, `localities=12`, `top_search=Paracetamol`)
- `GET http://127.0.0.1:5173/pharmacy/dashboard`, `/admin/dashboard`, `/shortages` -> all `200 OK`
