# MediFind — Project Task List

## Phase 0: Workspace & Dataset Inspection + Planning
- [x] Inspect workspace (`z:\Antigravity`), host environment, and `pharmacy_dataset.zip`
- [x] Produce Phase 0 Implementation Plan & push Phase 0 to GitHub

## Phase 1: Scaffold, Docker, DB Schema & Auth
- [x] Monorepo scaffold, `.env.example`, `docker-compose.yml`, SQLAlchemy 2.x models, Alembic migration
- [x] JWT auth, bcrypt, RBAC, rate limiting, frontend shell, `/docs/SRS.md` & push to GitHub

## Phase 2: Catalogue Ingestion, Synthetic Data & Inventory
- [x] Catalogue cleaner & deduplicator (`253,821` rows), `/ml/data_gen/`, DB seeder, inventory CRUD + CSV bulk upload & push to GitHub

## Phase 3: Search, Intelligent Matching & Customer UI
- [x] 4-stage intelligent search pipeline (normalisation -> RapidFuzz -> `sentence-transformers`), availability staleness separation, Customer Search + Leaflet UI, 200-query benchmark & push to GitHub

## Phase 4: Reservation Workflow
- [x] Implement reservation state machine (`requested`, `accepted`, `rejected`, `completed`, `expired`) with auto-expiration
- [x] Enforce transactional inventory decrement + `StockMovement` audit log strictly on `completed` (not on `requested`)
- [x] Build Customer (`CustomerReservationsPage.tsx`) and Pharmacy (`PharmacyReservationsPage.tsx`) reservation UIs + Request Hold flow in `MedicineDetailPage.tsx`
- [x] Run `pytest` (16/16, 90% coverage), `Vitest` (7/7), `vite build`, and live end-to-end reservation checks
- [ ] **GATE:** User approval to proceed to Phase 5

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
