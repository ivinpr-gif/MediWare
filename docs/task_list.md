# MediFind — Project Task List

## Phase 0–4: Completed
- [x] Phase 0: Workspace & dataset inspection, Implementation Plan, pushed to GitHub
- [x] Phase 1: Scaffold, Docker Compose, DB schema & Alembic migration, JWT auth, RBAC, `/docs/SRS.md`, pushed to GitHub
- [x] Phase 2: Catalogue cleaner (`253,821` rows), `/ml/data_gen/`, DB seeder, inventory CRUD + CSV upload, pushed to GitHub
- [x] Phase 3: 4-stage hybrid search, availability staleness separation, Customer Search + Leaflet UI, 200-query benchmark, pushed to GitHub
- [x] Phase 4: Reservation state machine, transactional stock deduction on completion, Customer & Pharmacy reservation UIs, pushed to GitHub

## Phase 5: ML Forecasting, Anomaly Detection & Shortage Risk
- [x] Train & compare Ridge Linear Regression, Random Forest, XGBoost, and `statsmodels` ExponentialSmoothing with chronological split (`train_forecast.py`)
- [x] Train & evaluate IsolationForest + rule-based checks chronologically against `gt_anomaly_type` (`train_anomaly.py`)
- [x] Train & evaluate regional shortage risk models (`LogisticRegression`, `RandomForest`, `XGBoost`) with 2-week gap split (`train_shortage.py`)
- [x] Save versioned models in `/ml/models/`, generate 4 notebooks in `/ml/notebooks/`, 3 plots in `/ml/reports/`, and `/docs/ml_report.md`
- [x] Build `/api/v1/ml/*` endpoints (`/forecast`, `/anomalies`, `/anomalies/scan`, `/anomalies/{id}/review`, `/shortages`, `/metrics`) and persist `1,567` alerts
- [x] Run `pytest` (18/18, 90% coverage) + live ML endpoint checks
- [ ] **GATE:** User approval to proceed to Phase 6

## Phase 6: Dashboards, Accessibility & Responsive Design
- [ ] Build Pharmacy Dashboard (stock levels, low stock, forecast chart, anomaly review queue)
- [ ] Build Admin Dashboard (locality map/availability, top searches, unavailable medicines, shortage trends, user/pharmacy management)
- [ ] Audit WCAG accessibility, responsive mobile/desktop layout, and write `/docs/design.md`
- [ ] Verify live app & produce Phase 6 Walkthrough + Test Results

## Phase 7: Final Verification, Docs & Packaging
- [ ] Achieve >=70% core backend test coverage + complete Vitest suite
- [ ] Write `/docs/test_plan.md`, `README.md`, OpenAPI docs check, demo seed script, screenshots
