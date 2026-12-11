# MediFind — Phase 2 Walkthrough

## What Was Built

### 1. Catalogue Cleaning, Deduplication & Ingestion
- Implemented [catalog_cleaner.py](file:///z:/Antigravity/backend/app/services/catalog_cleaner.py) and CLI [ingest_catalog.py](file:///z:/Antigravity/backend/app/scripts/ingest_catalog.py).
- **Data Quality Report** saved to [catalog_quality_report.json](file:///z:/Antigravity/ml/reports/catalog_quality_report.json):
  - **Total rows read:** `253,973`
  - **Exact normalized duplicates removed:** `152` (keeping `in_inventory_universe=True` and non-discontinued rows first)
  - **Cleaned rows loaded into `medicines`:** `253,821` (`461` in active pharmacy inventory universe)
  - **Missing `composition`:** `253,512` (populated only for the `461` stocked universe items)
  - **Derived `category` from `therapeutic_class`:** `253,512`
  - **Missing `strength`:** `25,198` | **Missing pack metadata:** `22,330`
  - **Discontinued products flagged:** `7,905`
  - **Non-positive MRP nullified (`<= 0`):** `4` | **High MRP outliers (`> 10,000`):** `868`

### 2. Synthetic Data Generator & Dataset Loader (`/ml/data_gen/` + Seeder)
- Packaged seeded generator [generate_dataset.py](file:///z:/Antigravity/ml/data_gen/generate_dataset.py), [DATASET_README.md](file:///z:/Antigravity/ml/data_gen/DATASET_README.md), and wrapper [load_dataset.py](file:///z:/Antigravity/ml/data_gen/load_dataset.py) in `/ml/data_gen/`.
- Implemented [seed_dataset.py](file:///z:/Antigravity/backend/app/scripts/seed_dataset.py) to load `pharmacy_dataset.zip` (or an extracted folder) into SQLite/PostgreSQL:
  - `253,821` cleaned medicines
  - `340` users (`36` pharmacy owners, `2` admins mapped from `administrator`, `300` sample dataset customers + `customer@medifind.org` & `admin@medifind.org`)
  - `36` pharmacies across Bengaluru, Chennai, and Hyderabad
  - `6,565` current inventory snapshots (`verified`, `stale`, `unverified`)
  - `153,336` recent stock movement logs (last 30 days of `daily_inventory_sales.csv`, preserving `gt_anomaly_type` only in the evaluation column)
  - `473` reservations, `3,000` search logs, and `225` baseline `shortage_risk_scores`

### 3. Pharmacy Inventory CRUD, CSV Bulk Upload & Stock Movements
- Implemented [inventory.py](file:///z:/Antigravity/backend/app/schemas/inventory.py), [inventory_repository.py](file:///z:/Antigravity/backend/app/repositories/inventory_repository.py), [inventory_service.py](file:///z:/Antigravity/backend/app/services/inventory_service.py), [inventory.py](file:///z:/Antigravity/backend/app/routers/inventory.py), and [medicines.py](file:///z:/Antigravity/backend/app/routers/medicines.py).
- **Endpoints added:**
  - `GET /api/v1/medicines` & `GET /api/v1/medicines/{id}` (catalogue lookup with mandatory safety notice)
  - `GET /api/v1/pharmacies/me/inventory` (with search filter, low-stock filter, and dynamic `verification_status` computed from `STALE_THRESHOLD_HOURS=48` and `UNVERIFIED_THRESHOLD_HOURS=168`)
  - `POST /api/v1/pharmacies/me/inventory` (upsert stock + log `StockMovement`)
  - `PATCH /api/v1/pharmacies/me/inventory/{item_id}` (ownership-enforced update + log `StockMovement` delta)
  - `DELETE /api/v1/pharmacies/me/inventory/{item_id}` (ownership-enforced delete + log zeroing `StockMovement`)
  - `POST /api/v1/pharmacies/me/inventory/bulk-csv` (row-by-row validation returning `{created, updated, skipped, errors}`)
  - `GET /api/v1/pharmacies/me/stock-movements` (audit log feed for ML & owner review)

### 4. Pharmacy Inventory Management UI
- Added [PharmacyInventoryPage.tsx](file:///z:/Antigravity/frontend/src/pages/PharmacyInventoryPage.tsx), updated [client.ts](file:///z:/Antigravity/frontend/src/api/client.ts), [Navbar.tsx](file:///z:/Antigravity/frontend/src/components/Navbar.tsx), and [App.tsx](file:///z:/Antigravity/frontend/src/App.tsx).
- Supports live catalogue autocomplete, add/restock form, `+5`/`-1`/delete quick actions, CSV bulk upload with error report, verification status badges, and recent stock-movement audit trail.

---

## How to Seed & Run Locally

```powershell
# 1. Seed DB from pharmacy_dataset.zip (run from z:\Antigravity\backend)
& "$env:LOCALAPPDATA\medifind_venv\Scripts\python.exe" -m app.scripts.seed_dataset --source "<path-to-pharmacy_dataset.zip>"

# 2. Start Backend (:8000)
& "$env:LOCALAPPDATA\medifind_venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000

# 3. Sync & Start Frontend (:5173)
$localFe = "$env:LOCALAPPDATA\medifind_frontend"
robocopy z:\Antigravity\frontend $localFe /MIR /XD node_modules dist /NFL /NDL /NJH /NJS | Out-Null
Push-Location $localFe
& "$env:LOCALAPPDATA\Programs\nodejs\npx.cmd" vite --host 127.0.0.1 --port 5173
```

**Seeded Demo Credentials:**
- Pharmacy Owner #1 (Metro Chemists - Indiranagar): `owner3001@medifind.org` / `DemoPass123!`
- Customer: `customer@medifind.org` / `Customer123!`
- Admin: `admin@medifind.org` / `Admin123!`

---

## Known Issues
- `chrome_devtools` MCP remains disconnected in this environment; live end-to-end verification was performed via `httpx` against running `uvicorn` (`:8000`) and `vite` (`:5173`) processes plus Vitest/jsdom component tests.
