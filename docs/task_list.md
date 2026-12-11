# MediFind — Project Task List

## Phase 0: Workspace & Dataset Inspection + Planning
- [x] Inspect workspace (`z:\Antigravity`) and host environment (`Python 3.13.0`, missing `node`/`docker`/`git`)
- [x] Inspect uploaded `pharmacy_dataset.zip` (`medicine_catalog.csv` 253,973 rows + 8 synthetic dataset files + `generate_dataset.py`)
- [x] Audit `medicine_catalog.csv` data quality (sparse composition/category, 4,628 duplicate brand names, missing strengths/pack sizes, MRP outliers, `gt_*` leakage guard)
- [x] Produce Phase 0 Implementation Plan artifact (architecture, folder structure, ER schema, API list, risks)
- [ ] **GATE:** User approval to proceed to Phase 1 (and decision on Node.js / Docker setup)

## Phase 1: Scaffold, Docker, DB Schema & Auth
- [ ] Create monorepo structure (`backend/`, `frontend/`, `ml/`, `docs/`), `.env.example`, `docker-compose.yml`
- [ ] Configure FastAPI + SQLAlchemy 2.x + Alembic (PostgreSQL + `USE_SQLITE` fallback)
- [ ] Implement JWT auth, bcrypt hashing, RBAC (`customer`, `pharmacy_owner`, `admin`), rate limiting
- [ ] Write pytest + httpx auth/RBAC tests & initial `/docs/SRS.md`
- [ ] Verify Phase 1 tests & produce Phase 1 Walkthrough + Test Results

## Phase 2: Catalogue Ingestion, Synthetic Data & Inventory
- [ ] Implement catalogue cleaner & deduplicator for `medicine_catalog.csv` (`medicines` table)
- [ ] Package reproducible generator & `pharmacy_dataset.zip` loader in `/ml/data_gen/`
- [ ] Implement pharmacy registration, inventory CRUD, CSV bulk upload, and `stock_movements` logging
- [ ] Verify Phase 2 tests & produce Phase 2 Walkthrough + Test Results

## Phase 3: Search, Intelligent Matching & Customer UI
- [ ] Build normalization -> RapidFuzz -> sentence-transformers hybrid search + "Did you mean...?"
- [ ] Implement availability endpoint (`confirmed_available` vs `stale_unverified` vs `out_of_stock`)
- [ ] Build Customer UI (React + Vite + Tailwind + Leaflet map + safety disclaimers)
- [ ] Verify pytest + Vitest + live browser & produce Phase 3 Walkthrough + Test Results

## Phase 4: Reservation Workflow
- [ ] Implement reservation state machine (`requested`, `accepted`, `rejected`, `completed`, `expired`)
- [ ] Enforce transactional stock updates on `completed` (not `requested`)
- [ ] Build Customer & Pharmacy reservation UI flows
- [ ] Verify pytest + Vitest + live browser & produce Phase 4 Walkthrough + Test Results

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
- [ ] Verify live browser & produce Phase 6 Walkthrough + Test Results

## Phase 7: Final Verification, Docs & Packaging
- [ ] Achieve >=70% core backend test coverage + complete Vitest suite
- [ ] Write `/docs/test_plan.md`, `README.md`, OpenAPI docs check, and one-command demo seed script
- [ ] Capture screenshots & produce final Phase 7 Walkthrough + Test Results
