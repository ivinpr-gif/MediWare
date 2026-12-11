# MediFind — Project Task List

## Phase 0: Workspace & Dataset Inspection + Planning
- [x] Inspect workspace (`z:\Antigravity`) and host environment
- [x] Inspect uploaded `pharmacy_dataset.zip` & audit `medicine_catalog.csv`
- [x] Produce Phase 0 Implementation Plan & push Phase 0 to GitHub

## Phase 1: Scaffold, Docker, DB Schema & Auth
- [x] Monorepo scaffold, `.env.example`, `docker-compose.yml`
- [x] SQLAlchemy 2.x models & Alembic initial migration (`e65b53afbee6_initial_schema.py`)
- [x] JWT auth, bcrypt, RBAC, rate limiting, frontend shell, `/docs/SRS.md` & push to GitHub

## Phase 2: Catalogue Ingestion, Synthetic Data & Inventory
- [x] Catalogue cleaner & deduplicator (`253,821` rows) + `catalog_quality_report.json`
- [x] `/ml/data_gen/` generator & DB seeder (`36` pharmacies, `6,565` inventory items, `153,336` movements)
- [x] Inventory CRUD, CSV bulk upload, `stock_movements` audit log, Pharmacy Inventory UI & push to GitHub

## Phase 3: Search, Intelligent Matching & Customer UI
- [x] Build 4-stage intelligent search pipeline (normalisation -> RapidFuzz + "Did you mean...?" -> `sentence-transformers` reranking -> stock/distance/price ranking)
- [x] Implement availability endpoint separating `confirmed_available`, `stale_unverified`, and `out_of_stock` with Haversine distance
- [x] Benchmark search accuracy across 200 queries from `search_logs.csv` (`search_benchmark.json`)
- [x] Build Customer Search UI (`SearchPage.tsx`), Leaflet Map (`AvailabilityMap.tsx`), and Availability Detail UI (`MedicineDetailPage.tsx`)
- [x] Verify `pytest` (14/14, 91% coverage), `Vitest` (5/5), `vite build`, and live `uvicorn` + `vite` checks
- [ ] **GATE:** User approval to proceed to Phase 4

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
- [ ] Build Pharmacy Dashboard & Admin Dashboard (Recharts + management views)
- [ ] Audit WCAG accessibility, responsive design, and write `/docs/design.md`

## Phase 7: Final Verification, Docs & Packaging
- [ ] Achieve >=70% core backend test coverage + complete Vitest suite
- [ ] Write `/docs/test_plan.md`, `README.md`, OpenAPI docs check, demo seed script, screenshots
