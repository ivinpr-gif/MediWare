# MediFind — Phase 3 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **14 passed, 0 failed** (duration: `8.09s`)
- **Core Backend Coverage:** **91%** (`1,537` statements, `139` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `tests/test_auth_and_rbac.py` (6 tests) | PASSED | Health, auth, JWT refresh, RBAC, pharmacy registration |
| `tests/test_catalog_and_inventory.py` (4 tests) | PASSED | Catalogue cleaning, inventory CRUD, CSV upload, stock movements |
| `test_normalize_search_query` | PASSED | Splits `Omniclav375` -> `omniclav 375` and standardizes `500 mg` -> `500mg` |
| `test_typo_tolerance_and_did_you_mean` | PASSED | `Paracetmol` triggers `did_you_mean="paracetamol"` and ranks `Dolo 650 Tablet` first; `omniclav375` matches `Omniclav 375 Tablet`; safety disclaimer included |
| `test_search_radius_filter_and_sort` | PASSED | 3 km radius narrows to Indiranagar (`1` pharmacy); 25 km radius with `sort_by=price` returns `3` pharmacies and `min_price_inr=28.0` |
| `test_availability_separation_and_sorting` | PASSED | Strictly separates `confirmed_available`, `stale_unverified`, and `out_of_stock` and sorts by `distance` vs `price` |

---

## 2. Frontend Test Suite (`Vitest` + Testing Library)
- **Command:** `npm test`
- **Result:** **3 test files passed, 5 passed, 0 failed** (`284ms` tests, `3.03s` total)

| Test Case | Status | Verified Behavior |
|---|---|---|
| `Auth.test.tsx` (2 tests) | PASSED | Safety banner & dynamic Pharmacy Owner registration fields |
| `Inventory.test.tsx` (1 test) | PASSED | Pharmacy owner access guard on `/pharmacy/inventory` |
| `SearchAndAvailability.test.tsx` (2 tests) | PASSED | Renders `"Did you mean: paracetamol"` button + ranked match cards on `/search`; renders `Confirmed Available (1)`, `Stale / Unverified (1)`, `Out of Stock (1)` + Leaflet map wrapper on `/medicines/1` |

---

## 3. TypeScript & Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Exited 0** (`1,693` modules transformed, built in `1.79s`)

---

## 4. Search Pipeline Benchmark (`eval_search.py` on 200 `search_logs.csv` queries)
- **Artifact:** [search_benchmark.json](file:///z:/Antigravity/ml/reports/search_benchmark.json)
- **Molecule Top-1 Accuracy:** **95.5%** | **Molecule Top-5 Accuracy:** **97.0%**
- **Product Top-1 Accuracy (n=134):** **86.57%** | **Product Top-5 Accuracy:** **94.03%**
- **Typo Breakdown (Molecule Top-5):** `deletion` 100% (n=18), `duplication` 100% (n=11), `insertion` 100% (n=10), `phonetic` 100% (n=7), `vowel_swap` 100% (n=7), `transposition` 80.0% (n=10), `none` 97.08% (n=137).

---

## 5. Live Server Verification (`uvicorn` + `vite`)
- `GET /api/v1/search/medicines?q=Paracetmol&city=Bengaluru&lat=12.9716&lng=77.6412&radius_km=15` -> `200` (`did_you_mean: paracetamol`, top1: `Paragreat 250mg Suspension`, `confidence_score: 0.9379`)
- `GET /api/v1/medicines/174596/availability?lat=12.9716&lng=77.6412&sort_by=distance` -> `200` (`confirmed: 26`, `stale: 9`, `out_of_stock: 0`)
- `GET http://127.0.0.1:5173/search` -> `200`
