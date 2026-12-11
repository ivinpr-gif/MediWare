# MediFind — Project Task List

## Phase 0: Workspace & Dataset Inspection + Planning
- [x] Inspect workspace (`z:\Antigravity`) and host environment (`Python 3.13.0`, installed user-scope Node.js `v26.15.0`, npm `11.21.3`, Git `2.56.1.windows.2`)
- [x] Inspect uploaded `pharmacy_dataset.zip` (`medicine_catalog.csv` 253,973 rows + 8 synthetic dataset files + `generate_dataset.py`)
- [x] Audit `medicine_catalog.csv` data quality
- [x] Produce Phase 0 Implementation Plan artifact & push Phase 0 to GitHub (`https://github.com/ivinpr-gif/MediWare`)

## Phase 1: Scaffold, Docker, DB Schema & Auth
- [x] Create monorepo structure (`backend/`, `frontend/`, `ml/`, `docs/`), `.env.example`, `docker-compose.yml`
- [x] Configure FastAPI + SQLAlchemy 2.x + Alembic (`e65b53afbee6_initial_schema.py`, PostgreSQL + `USE_SQLITE` fallback)
- [x] Implement JWT auth, bcrypt hashing, RBAC (`customer`, `pharmacy_owner`, `admin`), rate limiting (`slowapi`), and pharmacy registration
- [x] Scaffold React + Vite + TypeScript + Tailwind frontend shell (`AuthContext`, `SafetyBanner`, `HomePage`, `LoginPage`, `RegisterPage`)
- [x] Write `/docs/SRS.md`, push Phase 1 to GitHub (`55026cf`)

## Phase 2: Catalogue Ingestion, Synthetic Data & Inventory
- [x] Implement catalogue cleaner & deduplicator (`catalog_cleaner.py`, `ingest_catalog.py`) loading 253,821 cleaned rows & generating `ml/reports/catalog_quality_report.json`
- [x] Package reproducible generator (`generate_dataset.py`) and zip dataset loader (`seed_dataset.py`, `load_dataset.py`) in `/ml/data_gen/`
- [x] Implement pharmacy inventory CRUD, CSV bulk upload, catalogue lookup (`/api/v1/medicines`), and `stock_movements` logging
- [x] Build Pharmacy Inventory Management UI (`PharmacyInventoryPage.tsx`)
- [x] Seed `medifind.db` and run `pytest` (10/10, 91% coverage), `Vitest` (3/3), `vite build`, and live server verification
- [ ] **GATE:** User approval to proceed to Phase 3

## Phase 3: Search, Intelligent Matching & Customer UI
- [ ] Build normalization -> RapidFuzz -> sentence-transformers hybrid search + "Did you mean...?"
- [ ] Implement availability endpoint (`confirmed_available` vs `stale_unverified` vs `out_of_stock`)
- [ ] Build Customer UI (React + Vite + Tailwind + Leaflet map + safety disclaimers)
- [ ] Verify pytest + Vitest + live app & produce Phase 3 Walkthrough + Test Results

## Phase 4: Reservation Workflow
- [ ] Implement reservation state machine (`requested`, `accepted`, `rejected`, `completed`, `expired`)
- [ ] Enforce transactional stock updates on `completed` (not `requested`)
- [ ] Build Customer & Pharmacy reservation UIs
- [ ] Verify pytest + Vitest + live app & produce Phase 4 Walkthrough + Test Results

## Phase 5: ML Forecasting, Anomaly Detection & Shortage Risk
- [ ] Train & compare Linear Regression, Random Forest, XGBoost, `statsmodels` (time-based splits)
- [ ] Train & evaluate IsolationForest + rule checks against `gt_anomaly_type`
- [ ] Train & evaluate regional shortage risk model (`low`/`medium`/`high`) on `region_weekly_molecule`
- [ ] Save versioned models in `/ml/models/`, generate notebooks, plots, `/docs/ml_report.md`, and ML APIs
- [ ] Verify Phase 5 tests & produce Phase 5 Walkthrough + Test Results

## Phase 6: Dashboards, Accessibility & Responsive Design
- [ ] Build Pharmacy Dashboard (stock levels, low stock, forecast chart, anomaly review queue)
- [ ] Build Admin Dashboard (locality map/availability, top searches, unavailable medicines, shortage trends, user/pharmacy management)
- [ ] Audit WCAG accessibility, responsive mobile/desktop layout, and write `/docs/design.md`
- [ ] Verify live app & produce Phase 6 Walkthrough + Test Results

## Phase 7: Final Verification, Docs & Packaging
- [ ] Achieve >=70% core backend test coverage + complete Vitest suite
- [ ] Write `/docs/test_plan.md`, `README.md`, OpenAPI docs check, and one-command demo seed script
- [ ] Capture screenshots & produce final Phase 7 Walkthrough + Test Results
