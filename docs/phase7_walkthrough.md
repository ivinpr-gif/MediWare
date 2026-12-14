# MediFind — Phase 7 Final Walkthrough

## What Was Built in Phase 7

### 1. One-Command Demo Seed Script
- Implemented [seed_demo.py](file:///z:/Antigravity/backend/app/scripts/seed_demo.py) supporting both full dataset seeding (`python -m app.scripts.seed_demo --source <pharmacy_dataset.zip>`) and zero-dependency standalone demo seeding (`python -m app.scripts.seed_demo`), including automatic anomaly alert scanning.

### 2. Documentation & Academic Deliverables
- [README.md](file:///z:/Antigravity/README.md) — Complete project overview, safety guardrails, Docker Compose & local SQLite quickstart, demo credentials, ML reproduction commands, and testing instructions.
- [SRS.md](file:///z:/Antigravity/docs/SRS.md) — Functional & non-functional requirements and use cases.
- [design.md](file:///z:/Antigravity/docs/design.md) — Architecture, ER schema, and Mermaid sequence diagrams for search and reservations.
- [ml_report.md](file:///z:/Antigravity/docs/ml_report.md) — Dataset anti-leakage design, model comparisons, evaluation metrics, plots, and limitations.
- [test_plan.md](file:///z:/Antigravity/docs/test_plan.md) — Unit, integration, ML, RBAC, rate-limit, and UI test plan.
- [API.md](file:///z:/Antigravity/docs/API.md) — Complete REST endpoint reference aligned with `/openapi.json`.

### 3. Live Headless Chrome Screenshots (`docs/screenshots/`)

````carousel
![MediFind Home](C:/Users/ivinpr.bca2428/.gemini/antigravity/brain/b86db57a-5036-425b-b580-6a80e7bd3045/screenshots/home.png)
<!-- slide -->
![Typo-Tolerant Search](C:/Users/ivinpr.bca2428/.gemini/antigravity/brain/b86db57a-5036-425b-b580-6a80e7bd3045/screenshots/search_paracetmol.png)
<!-- slide -->
![Availability & Leaflet Map](C:/Users/ivinpr.bca2428/.gemini/antigravity/brain/b86db57a-5036-425b-b580-6a80e7bd3045/screenshots/medicine_availability.png)
<!-- slide -->
![Local Shortage Risk Intelligence](C:/Users/ivinpr.bca2428/.gemini/antigravity/brain/b86db57a-5036-425b-b580-6a80e7bd3045/screenshots/shortages.png)
<!-- slide -->
![Swagger OpenAPI Docs](C:/Users/ivinpr.bca2428/.gemini/antigravity/brain/b86db57a-5036-425b-b580-6a80e7bd3045/screenshots/swagger_docs.png)
````

---

## Known Issues & Host Notes
- **Mapped Network Drive (`Z:\`) for Vite/Vitest:** On Windows SMB mapped drives, Node's `realpath` resolution truncates the UNC prefix in Vite/Rollup; running Vite/Vitest from a local NTFS directory (`%LOCALAPPDATA%\medifind_frontend`) runs cleanly.
- **Docker Desktop / PostgreSQL:** WSL2 is not installed on this lab host, so local runs used `USE_SQLITE=true`, while [docker-compose.yml](file:///z:/Antigravity/docker-compose.yml) and `psycopg` PostgreSQL support are included for containerized deployment.
