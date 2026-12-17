# MediWare — Phase 4 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **16 passed, 0 failed** (duration: `11.50s`)
- **Core Backend Coverage:** **90%** (`1,771` statements, `169` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `tests/test_auth_and_rbac.py` (6 tests) | PASSED | Health, auth, JWT refresh, RBAC, pharmacy registration |
| `tests/test_catalog_and_inventory.py` (4 tests) | PASSED | Catalogue cleaning, inventory CRUD, CSV upload, stock movements |
| `tests/test_search_and_availability.py` (4 tests) | PASSED | Normalization, RapidFuzz typo tolerance, radius/sort, availability separation |
| `test_reservation_happy_path_updates_stock_only_on_completion` | PASSED | `requested` leaves stock at `10`, customer/other-owner blocked (`403`/`404`), cannot complete before accept (`409`), `accept` leaves stock at `10`, `complete` decrements stock `10 -> 7` and writes `StockMovement` (`-3`) |
| `test_reservation_reject_cancel_and_auto_expire` | PASSED | Rejects excessive qty (`400`), pharmacy `reject` stores reason, customer `cancel` updates state, overdue `requested` auto-transitions to `expired` with stock untouched |

---

## 2. Frontend Test Suite (`Vitest` + Testing Library)
- **Command:** `npm test`
- **Result:** **4 test files passed, 7 passed, 0 failed** (`422ms` tests)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `Auth.test.tsx`, `Inventory.test.tsx`, `SearchAndAvailability.test.tsx` (5 tests) | PASSED | Existing Phase 1–3 UI tests remain green |
| `Reservations.test.tsx` (2 tests) | PASSED | Customer `/reservations` displays `Requested (Awaiting Pharmacy Confirmation)` + Cancel button; Pharmacy `/pharmacy/reservations` displays `Accept` & `Reject` controls |

---

## 3. TypeScript & Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Exited 0** (`1,695` modules transformed, built in `1.78s`)

---

## 4. Live Server Verification (`uvicorn` + `vite` against seeded DB)
- Customer `customer@medifind.org` requested `1` unit of `Tenepla M 500mg/20mg Tablet SR` at `Metro Chemists - Indiranagar` (`201 Created`, `status: requested`, `Awaiting pharmacy confirmation — not yet confirmed.`).
- Owner `owner3001@medifind.org` accepted (`200 OK`, `status: accepted`) and completed (`200 OK`, `status: completed`), decrementing inventory from `18 -> 17`.
- Live Vite routes `/reservations` and `/pharmacy/reservations` returned `200 OK`.
