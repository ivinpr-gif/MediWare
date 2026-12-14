# MediFind — Project Task List

## Phase 0–5: Completed
- [x] Phase 0: Workspace & dataset inspection, Implementation Plan, pushed to GitHub
- [x] Phase 1: Scaffold, Docker Compose, DB schema & Alembic migration, JWT auth, RBAC, `/docs/SRS.md`, pushed to GitHub
- [x] Phase 2: Catalogue cleaner (`253,821` rows), `/ml/data_gen/`, DB seeder, inventory CRUD + CSV upload, pushed to GitHub
- [x] Phase 3: 4-stage hybrid search, availability staleness separation, Customer Search + Leaflet UI, 200-query benchmark, pushed to GitHub
- [x] Phase 4: Reservation state machine, transactional stock deduction on completion, Customer & Pharmacy reservation UIs, pushed to GitHub
- [x] Phase 5: Demand forecasting, IsolationForest anomaly detection, shortage risk scoring, notebooks, plots, `/docs/ml_report.md`, ML APIs, pushed to GitHub

## Phase 6: Dashboards, Accessibility & Responsive Design
- [x] Implement `DashboardService`, `GET /api/v1/pharmacies/me/dashboard`, `GET /api/v1/admin/overview`, `GET /api/v1/admin/pharmacies`, `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}/active`
- [x] Build Pharmacy Dashboard (`PharmacyDashboardPage.tsx`) with Recharts stock-by-category chart, AI demand forecast chart, low-stock watchlist, and anomaly review queue
- [x] Build Admin Dashboard (`AdminDashboardPage.tsx`) with locality availability chart, most searched / commonly unavailable medicines, shortage risk trends, and pharmacy/user management
- [x] Build public Shortage Risk Intelligence explorer (`ShortagesPage.tsx`) and responsive/accessible Navbar (skip link, mobile drawer, ARIA landmarks)
- [x] Author `/docs/design.md` (architecture, ER diagram, search & reservation sequence diagrams)
- [x] Verify `pytest` (19/19, 91% coverage), `Vitest` (9/9), `vite build`, and live dashboard endpoints
- [ ] **GATE:** User approval to proceed to Phase 7

## Phase 7: Final Verification, Docs & Packaging
- [ ] Achieve >=70% core backend test coverage + complete Vitest suite
- [ ] Write `/docs/test_plan.md`, `README.md`, OpenAPI docs check, demo seed script, screenshots
