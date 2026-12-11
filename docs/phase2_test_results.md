# MediFind — Phase 2 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **10 passed, 0 failed** (duration: `5.51s`)
- **Core Backend Coverage:** **91%** (`1,156` statements, `103` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `tests/test_auth_and_rbac.py` (6 tests) | PASSED | Healthcheck, auth, JWT refresh, RBAC, pharmacy registration |
| `test_catalog_cleaner_deduplicates_and_reports_quality` | PASSED | Deduplication prefers `in_inventory_universe=True`, non-positive MRP nullified, missing strength/pack/composition counted, `therapeutic_class` mapped to `category` |
| `test_inventory_crud_rbac_and_stock_movements` | PASSED | `customer` blocked (`403`), `/medicines` includes safety disclaimer, owner add (`201`), patch (`200`), cross-owner isolation (`404`), `StockMovement` logs restock (`+25`), adjustment (`-7`), and delete zeroing (`-18`) |
| `test_inventory_bulk_csv_upload` | PASSED | Bulk CSV creates 2 valid rows and skips 2 invalid rows with per-row error diagnostics |
| `test_ingest_catalog_from_multi_csv_zip` | PASSED | Multi-CSV `.zip` ingestion selects `medicine_catalog.csv` even when `users.csv` precedes it |

---

## 2. Frontend Test Suite (`Vitest` + Testing Library)
- **Command:** `npm test` (in `%LOCALAPPDATA%\medifind_frontend`)
- **Result:** **2 test files passed, 3 passed, 0 failed** (`119ms` tests, `3.55s` total)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `Auth.test.tsx` (2 tests) | PASSED | Persistent safety disclaimer & dynamic Pharmacy Owner registration fields |
| `Inventory.test.tsx` (1 test) | PASSED | Unauthenticated access to `/pharmacy/inventory` prompts for `pharmacy_owner` sign-in |

---

## 3. TypeScript & Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Exited 0** (`1646` modules transformed, built in `1.51s`)

---

## 4. Seeded Database & Live Server Verification
- **Seeding (`seed_dataset.py` on `pharmacy_dataset.zip`):** Completed in `35s`:
  - `medicines`: `253,821` | `users`: `340` | `pharmacies`: `36` | `inventory_items`: `6,565`
  - `stock_movements`: `153,336` | `reservations`: `473` | `search_logs`: `3,000` | `shortage_risk_scores`: `225`
- **Live HTTP Probes against running `uvicorn` (`:8000`) & `vite` (`:5173`):**
  - `GET /api/v1/health` -> `200` (`database: sqlite`)
  - `GET /api/v1/medicines?q=Dolo` -> `200` (`total=359`, first=`Dolo-MF Oral Suspension`)
  - `POST /api/v1/auth/login` (`owner3001@medifind.org`) -> `200` (`Metro Chemists - Indiranagar`)
  - `GET /api/v1/pharmacies/me/inventory` -> `200` (`total=247`)
  - `GET /api/v1/pharmacies/me/stock-movements?limit=5` -> `200` (`count=5`)
  - `GET http://127.0.0.1:5173/pharmacy/inventory` -> `200`
