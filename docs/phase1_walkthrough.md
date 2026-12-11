# MediFind — Phase 1 Walkthrough

## What Was Built

### 1. Project Scaffold, Environment & Docker Compose
- Created monorepo structure under `z:\Antigravity\`: `backend/`, `frontend/`, `ml/`, and `docs/`.
- Added [.env.example](file:///z:/Antigravity/.env.example) and generated a gitignored `.env` with a 64-char random `JWT_SECRET_KEY` and `USE_SQLITE=true` for immediate local execution.
- Added [docker-compose.yml](file:///z:/Antigravity/docker-compose.yml), [backend/Dockerfile](file:///z:/Antigravity/backend/Dockerfile), and [frontend/Dockerfile](file:///z:/Antigravity/frontend/Dockerfile) targeting PostgreSQL 16 + FastAPI + React/Vite.

### 2. Database Schema & Alembic Migrations
- Implemented SQLAlchemy 2.x ORM models in `backend/app/models/`:
  - `User` ([user.py](file:///z:/Antigravity/backend/app/models/user.py)), `Pharmacy` ([pharmacy.py](file:///z:/Antigravity/backend/app/models/pharmacy.py)), `Medicine` ([medicine.py](file:///z:/Antigravity/backend/app/models/medicine.py))
  - `InventoryItem`, `StockMovement` ([inventory.py](file:///z:/Antigravity/backend/app/models/inventory.py))
  - `Reservation` ([reservation.py](file:///z:/Antigravity/backend/app/models/reservation.py))
  - `SearchLog`, `AnomalyAlert`, `ShortageRiskScore` ([analytics.py](file:///z:/Antigravity/backend/app/models/analytics.py))
- Configured [alembic.ini](file:///z:/Antigravity/backend/alembic.ini) and [alembic/env.py](file:///z:/Antigravity/backend/alembic/env.py) (with `render_as_batch` for SQLite) and generated initial migration [e65b53afbee6_initial_schema.py](file:///z:/Antigravity/backend/alembic/versions/e65b53afbee6_initial_schema.py), applied cleanly via `alembic upgrade head`.

### 3. Auth, RBAC, Rate Limiting & Pharmacy Registration
- Layered FastAPI backend in `backend/app/`:
  - Security ([security.py](file:///z:/Antigravity/backend/app/core/security.py)): `bcrypt` password hashing + `PyJWT` access/refresh tokens.
  - Rate limiting ([rate_limit.py](file:///z:/Antigravity/backend/app/core/rate_limit.py)): `slowapi` limiter on `/api/v1/auth/*` endpoints.
  - RBAC dependencies ([deps.py](file:///z:/Antigravity/backend/app/core/deps.py)): `get_current_user` and `require_roles(...)` enforcing `customer`, `pharmacy_owner`, and `admin` separation.
  - Routers: [health.py](file:///z:/Antigravity/backend/app/routers/health.py), [auth.py](file:///z:/Antigravity/backend/app/routers/auth.py), [pharmacies.py](file:///z:/Antigravity/backend/app/routers/pharmacies.py), [admin.py](file:///z:/Antigravity/backend/app/routers/admin.py).

### 4. React + Vite + TypeScript + Tailwind Frontend Shell
- Built `frontend/src/` with `AuthProvider` ([AuthContext.tsx](file:///z:/Antigravity/frontend/src/context/AuthContext.tsx)), persistent [SafetyBanner.tsx](file:///z:/Antigravity/frontend/src/components/SafetyBanner.tsx), [Navbar.tsx](file:///z:/Antigravity/frontend/src/components/Navbar.tsx), [HomePage.tsx](file:///z:/Antigravity/frontend/src/pages/HomePage.tsx), [LoginPage.tsx](file:///z:/Antigravity/frontend/src/pages/LoginPage.tsx), and [RegisterPage.tsx](file:///z:/Antigravity/frontend/src/pages/RegisterPage.tsx) (supporting inline pharmacy profile registration with coordinates).

### 5. Academic Deliverable
- Created [SRS.md](file:///z:/Antigravity/docs/SRS.md) documenting actors, FR-1 through FR-10, NFR-1 through NFR-6, safety guardrails, and use cases.

---

## How to Run Locally

### Backend
```powershell
Push-Location z:\Antigravity\backend
& "$env:LOCALAPPDATA\medifind_venv\Scripts\alembic.exe" upgrade head
& "$env:LOCALAPPDATA\medifind_venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```

### Frontend (via local NTFS sync to avoid mapped `Z:` UNC path bug in Vite/Vitest)
```powershell
$localFe = "$env:LOCALAPPDATA\medifind_frontend"
robocopy z:\Antigravity\frontend $localFe /MIR /XD node_modules dist /NFL /NDL /NJH /NJS | Out-Null
Push-Location $localFe
& "$env:LOCALAPPDATA\Programs\nodejs\npx.cmd" vite --host 127.0.0.1 --port 5173
```

---

## Known Issues & Environment Notes
1. **Chrome DevTools MCP Unavailable:** The `browser` subagent reported that the `chrome_devtools` MCP server was not connected in this session, so interactive Chrome click-through could not run. Live `uvicorn` (`:8000`) + `vite` (`:5173`) servers were instead verified via `httpx` end-to-end requests and Vitest DOM tests.
2. **Vite/Vitest on Mapped Network Drive (`Z:`):** Node's `fs.realpathSync` on the `Z:` UNC share causes Vite/Rollup to truncate the UNC prefix. Syncing `frontend/` to `%LOCALAPPDATA%\medifind_frontend` resolves `vite build`, `vite dev`, and `vitest run` cleanly.
3. **Node v26 `localStorage` in jsdom:** Node v26 exposes an experimental unconfigured `localStorage` getter; added `safeGetToken`/`safeSetToken` guards in `AuthContext.tsx` and a `localStorage` polyfill in [setup.ts](file:///z:/Antigravity/frontend/src/tests/setup.ts).
