# MediFind — Project Task List

- [x] **Phase 0:** Workspace & `pharmacy_dataset.zip` inspection, data quality audit, Implementation Plan, pushed to GitHub
- [x] **Phase 1:** Project scaffold, `.env.example`, `docker-compose.yml`, SQLAlchemy 2.x models, Alembic initial migration, JWT + bcrypt + RBAC + rate limiting, frontend shell, `/docs/SRS.md`, pushed to GitHub
- [x] **Phase 2:** Catalogue cleaner (`253,821` rows) + `catalog_quality_report.json`, `/ml/data_gen/` generator & seeder, inventory CRUD + CSV upload + `stock_movements`, Pharmacy Inventory UI, pushed to GitHub
- [x] **Phase 3:** 4-stage hybrid search (normalisation -> RapidFuzz -> `sentence-transformers`), 200-query `search_logs.csv` benchmark, availability staleness separation, Customer Search + Leaflet Map UI, pushed to GitHub
- [x] **Phase 4:** Two-step reservation state machine (`requested`, `accepted`, `rejected`, `completed`, `expired`), atomic stock deduction on completion, Customer & Pharmacy reservation UIs, pushed to GitHub
- [x] **Phase 5:** Demand forecasting comparison (`LinearRegression`, `RandomForest`, `XGBoost`, `statsmodels` ETS), `IsolationForest` + rules anomaly detection, regional shortage risk model, 4 notebooks, 3 plots, `/docs/ml_report.md`, `/api/v1/ml/*` APIs, pushed to GitHub
- [x] **Phase 6:** Pharmacy & Admin Recharts dashboards, Shortage Risk Intelligence explorer, accessibility & responsive mobile navigation polish, `/docs/design.md`, pushed to GitHub
- [x] **Phase 7:** One-command demo seed script (`seed_demo.py`), OpenAPI & rate-limiting tests, `/docs/test_plan.md`, `/docs/API.md`, final `README.md`, 5 live headless Chrome screenshots, final `pytest` (`22/22`, `91%` coverage), `Vitest` (`9/9`), and `vite build`
