# MediFind — Phase 0 Implementation Plan

> **Project:** MediFind — Intelligent Medicine Availability and Shortage Prediction Platform  
> **Scope:** Final-Year BCA (AI Specialization) Capstone Project  
> **Phase Status:** Phase 0 (Inspection & Planning) — Awaiting Approval before Phase 1

---

## 1. Workspace, Environment & Dataset Inspection Findings

### 1.1 Workspace & Host Environment
- **Workspace (`z:\Antigravity`):** Currently empty; greenfield repository ready for Phase 1 scaffolding.
- **Installed Runtime:** `Python 3.13.0` (`C:\Program Files\Python313\python.exe`, `pip 24.2`). No third-party packages are installed globally yet (we will create an isolated `.venv` in Phase 1).
- **Missing Host Tools:** `node`, `npm`, `docker`, `docker-compose`, and `git` are **not** currently present on `PATH` or standard `Program Files` paths (`winget` is available).
  - **Impact & Mitigation:**
    - Backend + SQLite fallback (`USE_SQLITE=true`) + Python ML + pytest can run natively immediately via `.venv`.
    - Building and running the React/Vite/Tailwind frontend and Vitest requires **Node.js (v20+ LTS)**; containerized PostgreSQL/one-command deployment requires **Docker Desktop** (or local PostgreSQL). We will highlight installing Node.js LTS (and optionally Docker Desktop) via `winget` or manual installer before Phase 1/3 frontend execution.

### 1.2 Uploaded Dataset Inspection (`pharmacy_dataset.zip`)
The uploaded archive (`pharmacy_dataset.zip`, 19.3 MB) contains 9 CSV files, `generate_dataset.py` (seeded with `SEED=42`), and `README.md`. Key inspection results:

| File | Rows | Key Columns & Observations |
|---|---:|---|
| `medicine_catalog.csv` | 253,973 | Derived from `indian_pharmaceutical_products_clean.csv`; 15 columns (`product_id`, `brand_name`, `manufacturer`, `dosage_form`, `pack_size`, `pack_unit`, `mrp_inr`, `generic_name`, `strength`, `num_active_ingredients`, `therapeutic_class`, `is_discontinued`, `composition`, `category`, `in_inventory_universe`). |
| `users.csv` | 3,038 | `3,000` `customer`, `36` `pharmacy_owner`, `2` `administrator` (2 admin rows have blank `locality`, `latitude`, `longitude`). |
| `pharmacies.csv` | 36 | 12 pharmacies each in Bengaluru, Chennai, Hyderabad across 12 localities; includes `size_tier`, `is_verified`, `gt_reporting_reliability`. |
| `inventory_snapshot.csv` | 6,565 | Current stock (`2026-12-10`) across 36 pharmacies & 461 stocked products; `verification_status`: `verified` (5,066), `stale` (742), `unverified` (757); `nearest_expiry_date` blank in 1,288 rows (~19.6%). |
| `daily_inventory_sales.csv` | 1,912,851 | 365 days (`2025-12-11` to `2026-12-10`); includes `gt_unmet_demand` and `gt_anomaly_type` (`none`: 1,908,743; `bulk_purchase`: 1,540; `entry_error_zero`: 1,086; `stock_shrinkage`: 744; `entry_error_x10`: 738). |
| `search_logs.csv` | 45,000 | Query strings across 7 `query_kind` patterns and 6 `gt_typo_type` categories (~30.9% contain typos), plus `gt_intended_product_id` and `gt_intended_molecule`. |
| `reservations.csv` | 4,813 | `completed` (3,156), `no_response_expired` (881), `accepted_not_collected` (466), `rejected_other` (181), `rejected_out_of_stock` (129). |
| `region_weekly_molecule.csv` | 11,902 | 52 weeks × 3 cities × up to 82 molecules; target `shortage_next_2w` (~2% positive), `shortage_observed`, `gt_event_active`. |
| `shortage_events.csv` | 15 | Ground-truth `demand_surge` and `supply_disruption` events across Bengaluru, Chennai, Hyderabad. |

### 1.3 Data Quality Issues Found in `medicine_catalog.csv`
1. **Sparse `composition` and `category`:** Both are populated for only **461** rows (`in_inventory_universe=True`) and blank for **253,512** rows (99.8%). Our catalogue cleaning pipeline will derive normalized search text from `brand_name + generic_name + strength + dosage_form + composition` and map `therapeutic_class` to display categories when `category` is blank.
2. **Duplicate Brand Names & Pairs:** 4,628 rows share duplicate lowercased `brand_name` values (e.g., `ns 0.9% infusion` ×12, `ringer lactate infusion` ×9, `azilife 500mg tablet` ×5), and 2,941 rows share duplicate `(brand_name, manufacturer)` pairs. Deduplication will preserve distinct `pack_size`/`strength`/`dosage_form` variants while flagging/removing exact normalized duplicates (`brand_name`, `manufacturer`, `dosage_form`, `strength`, `pack_size`, `pack_unit`).
3. **Missing Strengths & Pack Metadata:** `strength` is empty in 25,198 rows (9.9%); `pack_size` and `pack_unit` are empty in 22,330 rows (8.8%).
4. **Generic `therapeutic_class`:** 144,119 rows (56.7%) are labelled `"other"`.
5. **Discontinued Products & MRP Outliers:** 7,905 rows (3.1%) have `is_discontinued=True` (kept with `is_discontinued` flag, excluded from active default search unless requested); 4 rows have `mrp_inr <= 0` and 868 rows have `mrp_inr > 10,000` (clamped/flagged during validation).
6. **Role & Status Normalization:** `users.csv` uses `"administrator"` (mapped to `"admin"`), and `reservations.csv` uses granular sub-statuses (`no_response_expired`, `accepted_not_collected`, `rejected_other`, `rejected_out_of_stock`) which we will map to the canonical lifecycle states (`requested`, `accepted`, `rejected`, `completed`, `expired`) plus a `status_detail`/`rejection_reason` field.
7. **Leakage Prevention (`gt_*`):** Columns prefixed with `gt_` (`gt_unmet_demand`, `gt_anomaly_type`, `gt_reporting_reliability`, `gt_typo_type`, `gt_intended_*`, `gt_event_active`) are simulator ground truth and **must never be used as model inference features**—only for offline evaluation and test metrics.

---

## 2. Tech Stack & Justified Adjustments

| Layer | Planned Stack | Justification / Notes |
|---|---|---|
| **Backend** | Python 3.13 (host) / 3.11+ compatible, **FastAPI**, **SQLAlchemy 2.x**, **Alembic**, **Pydantic v2** | Host has Python 3.13.0 installed. FastAPI + SQLAlchemy 2.x + Pydantic v2 work cleanly on Python 3.11–3.13. |
| **Database** | **PostgreSQL 16** (Docker) + **SQLite** fallback (`USE_SQLITE=true`) | Matches prompt. SQLite with SQLAlchemy 2.x enables instant local dev & CI testing without Docker. |
| **Auth & Security** | **JWT** (`python-jose` or `PyJWT`), **bcrypt** (`passlib` / `bcrypt`), **slowapi** rate limiting | Role-based dependencies (`customer`, `pharmacy_owner`, `admin`); rate limits on `/auth/*` and `/search/*`. |
| **Frontend** | **React + Vite + TypeScript + Tailwind CSS**, **TanStack React Query**, **Recharts**, **Leaflet** (`react-leaflet`) | Matches prompt exactly. Requires installing Node.js 20 LTS on Windows before frontend build/Vitest. |
| **ML & Time Series** | **pandas**, **numpy**, **scikit-learn**, **XGBoost**, **`statsmodels`** (SARIMAX / Holt-Winters), **IsolationForest** | **Justification (`statsmodels` over `Prophet`):** `prophet` requires `cmdstanpy`/C++ compilation which frequently fails on Windows + Python 3.13, whereas `statsmodels` ships prebuilt wheels and supports seasonal ARIMA/Exponential Smoothing directly in Python. |
| **Search & NLP** | Unicode/regex normalization + **RapidFuzz** + **sentence-transformers** (`all-MiniLM-L6-v2` / FAISS or NumPy cosine index) | Hybrid pipeline: exact/prefix SQL -> RapidFuzz candidate recall + typo correction ("Did you mean...?") -> semantic reranking over normalized catalogue vectors (with graceful TF-IDF fallback if model download is offline). |
| **Testing & Infra** | **pytest**, **httpx**, **pytest-cov** (>=70% core backend coverage), **Vitest** + Testing Library, **Docker Compose** | Matches prompt. |

---

## 3. System Architecture Diagram

```mermaid
flowchart TD
    subgraph Client["Frontend (React + Vite + TypeScript + Tailwind)"]
        UI_Cust["Customer Search, Map & Reservations (Leaflet)"]
        UI_Pharm["Pharmacy Portal & Inventory CRUD"]
        UI_Admin["Admin & Shortage Analytics (Recharts)"]
    end

    subgraph API["FastAPI Backend (Layered Architecture)"]
        RL["Rate Limiter & JWT Auth Middleware"]
        Routers["Routers (auth, medicines, pharmacies, inventory, search, reservations, ml, admin)"]
        Services["Services (Auth, SearchPipeline, Availability, Reservation, Inventory, Analytics)"]
        Repos["Repositories (SQLAlchemy 2.x Async/Sync)"]
    end

    subgraph SearchEngine["Hybrid Search Index"]
        Norm["Query Normalizer"]
        Fuzzy["RapidFuzz Token & Edit Scorer"]
        Embed["Sentence-Transformers Vector Index"]
    end

    subgraph ML["ML Engine (/ml)"]
        DataGen["Synthetic Generator & CSV Ingestor"]
        Forecast["Demand Forecasting (LR, RF, XGBoost, statsmodels)"]
        Anomaly["Anomaly Detection (IsolationForest + Rules)"]
        Shortage["Shortage Risk Scorer (Low / Medium / High)"]
        Artifacts["Versioned Artifacts (/ml/models/*.joblib, meta.json)"]
    end

    subgraph Storage["Persistence"]
        DB[("PostgreSQL 16 / SQLite Fallback")]
    end

    UI_Cust --> RL
    UI_Pharm --> RL
    UI_Admin --> RL
    RL --> Routers
    Routers --> Services
    Services --> Repos
    Repos --> DB
    Services --> SearchEngine
    Services --> Artifacts
    DataGen --> DB
    DB --> Forecast
    DB --> Anomaly
    DB --> Shortage
    Forecast --> Artifacts
    Anomaly --> Artifacts
    Shortage --> Artifacts
```

---

## 4. Folder Structure

```text
z:\Antigravity\
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config, database, security, rate_limit, logging
│   │   ├── models/          # SQLAlchemy 2.x ORM models
│   │   ├── schemas/         # Pydantic v2 request/response DTOs
│   │   ├── repositories/    # Data-access layer
│   │   ├── services/        # Business logic (search, availability, reservations, ML serving)
│   │   ├── routers/         # FastAPI endpoints (v1)
│   │   └── scripts/         # seed_db.py, ingest_catalog.py, build_search_index.py
│   └── tests/               # pytest + httpx unit & integration tests
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── api/             # Axios/fetch client & React Query hooks
│       ├── components/      # Shared UI, MapView, Disclaimers, StatusBadges
│       ├── context/         # AuthContext (JWT + role guard)
│       ├── pages/
│       │   ├── customer/    # SearchPage, MedicineDetailPage, ReservationsPage
│       │   ├── pharmacy/    # PharmacyDashboard, InventoryPage, AlertsPage, ReservationsPage
│       │   └── admin/       # AdminDashboard, ShortageMapPage, ManagementPage
│       └── tests/           # Vitest unit/component tests
├── ml/
│   ├── data_gen/            # generate_dataset.py (adapted & documented), load_zip_dataset.py
│   ├── pipelines/           # train_forecast.py, train_anomaly.py, train_shortage.py, eval_search.py
│   ├── notebooks/           # 01_eda.ipynb, 02_forecasting.ipynb, 03_anomaly.ipynb, 04_shortage.ipynb
│   ├── models/              # Saved model artifacts (.joblib, metrics.json, search_index/)
│   └── reports/             # Generated plots (PNG) and evaluation tables
└── docs/
    ├── SRS.md
    ├── design.md
    ├── ml_report.md
    └── test_plan.md
```

---

## 5. Database Schema (ER Diagram)

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role "customer | pharmacy_owner | admin"
        string city
        string locality
        float latitude
        float longitude
        bool is_active
        datetime created_at
    }

    PHARMACIES {
        int id PK
        int owner_id FK
        string name
        string city
        string locality
        string address
        float latitude
        float longitude
        string size_tier "small | medium | large"
        bool is_verified
        datetime created_at
    }

    MEDICINES {
        int id PK
        int source_product_id UK
        string brand_name
        string normalized_name
        string manufacturer
        string dosage_form
        float pack_size
        string pack_unit
        float mrp_inr
        string generic_name
        string strength
        int num_active_ingredients
        string therapeutic_class
        string category
        string composition
        bool is_discontinued
        bool in_inventory_universe
    }

    INVENTORY_ITEMS {
        int id PK
        int pharmacy_id FK
        int medicine_id FK
        int quantity
        float mrp_inr
        float selling_price_inr
        date expiry_date
        datetime last_updated
        string verification_status "verified | stale | unverified"
    }

    STOCK_MOVEMENTS {
        int id PK
        int pharmacy_id FK
        int medicine_id FK
        string movement_type "restock | sale | reservation_hold | reservation_complete | adjustment | csv_upload | daily_sync"
        int quantity_delta
        int opening_stock
        int closing_stock
        string source
        string gt_anomaly_type "nullable eval label only"
        datetime recorded_at
    }

    RESERVATIONS {
        int id PK
        int customer_id FK
        int pharmacy_id FK
        int medicine_id FK
        int quantity
        string status "requested | accepted | rejected | completed | expired"
        string status_detail
        float distance_km
        datetime requested_at
        datetime responded_at
        datetime completed_at
        datetime expires_at
    }

    SEARCH_LOGS {
        int id PK
        int user_id FK "nullable"
        string query_text
        string matched_query
        int matched_medicine_id FK "nullable"
        string city
        float latitude
        float longitude
        int results_count
        string result_status "available | unavailable"
        datetime searched_at
    }

    ANOMALY_ALERTS {
        int id PK
        int pharmacy_id FK
        int medicine_id FK
        date event_date
        float anomaly_score
        string rule_flags
        string severity "low | medium | high"
        string review_status "pending | confirmed | dismissed"
        string notes
        datetime created_at
    }

    SHORTAGE_RISK_SCORES {
        int id PK
        date week_start
        string region
        string molecule
        string category
        float risk_score
        string risk_level "low | medium | high"
        float avg_days_of_cover
        float sku_stockout_share
        float unavailable_search_share
        bool is_prediction
        datetime computed_at
    }

    USERS ||--o{ PHARMACIES : "owns"
    USERS ||--o{ RESERVATIONS : "requests"
    USERS ||--o{ SEARCH_LOGS : "performs"
    PHARMACIES ||--o{ INVENTORY_ITEMS : "stocks"
    MEDICINES ||--o{ INVENTORY_ITEMS : "listed_in"
    PHARMACIES ||--o{ STOCK_MOVEMENTS : "logs"
    MEDICINES ||--o{ STOCK_MOVEMENTS : "tracked_in"
    PHARMACIES ||--o{ RESERVATIONS : "receives"
    MEDICINES ||--o{ RESERVATIONS : "reserved_for"
    PHARMACIES ||--o{ ANOMALY_ALERTS : "flagged_for"
    MEDICINES ||--o{ ANOMALY_ALERTS : "involved_in"
    MEDICINES ||--o{ SEARCH_LOGS : "matched_to"
```

---

## 6. REST API List (`/api/v1`)

| Group | Method & Path | Role(s) | Purpose |
|---|---|---|---|
| **Health** | `GET /health` | Public | DB & ML artifact readiness probe |
| **Auth** | `POST /auth/register` | Public | Register `customer` or `pharmacy_owner` (rate-limited) |
| | `POST /auth/login` | Public | JWT access + refresh token issuance (rate-limited) |
| | `GET /auth/me` | Authenticated | Current user profile & pharmacy info |
| **Search & Availability** | `GET /search/medicines` | Public (rate-limited) | Hybrid search (normalisation -> RapidFuzz -> sentence-transformer rerank), "Did you mean...?" suggestions, radius filter, distance/price sort |
| | `GET /medicines/{id}` | Public | Medicine details + safety disclaimer (no medical advice/substitutes) |
| | `GET /medicines/{id}/availability` | Public | Per-pharmacy availability grouped into `confirmed_available`, `stale_unverified`, `out_of_stock` |
| **Pharmacies** | `POST /pharmacies` | `pharmacy_owner` | Create/register pharmacy profile with lat/long |
| | `GET /pharmacies/{id}` | Public | Public pharmacy profile & verification badge |
| | `GET /pharmacies/me/dashboard` | `pharmacy_owner` | KPIs, low-stock items, active alerts, pending reservations |
| **Inventory** | `GET /pharmacies/me/inventory` | `pharmacy_owner` | Paginated pharmacy inventory list |
| | `POST /pharmacies/me/inventory` | `pharmacy_owner` | Add/upsert stock item + insert `stock_movements` log |
| | `PATCH /pharmacies/me/inventory/{item_id}` | `pharmacy_owner` | Update quantity/price/expiry + log movement delta |
| | `DELETE /pharmacies/me/inventory/{item_id}` | `pharmacy_owner` | Remove item + log zeroing movement |
| | `POST /pharmacies/me/inventory/bulk-csv` | `pharmacy_owner` | Validate & ingest CSV bulk inventory updates |
| **Reservations** | `POST /reservations` | `customer` | Create `requested` reservation (does NOT confirm stock) |
| | `GET /reservations/me` | `customer` | Customer's reservation list & live status |
| | `GET /reservations/pharmacy` | `pharmacy_owner` | Incoming pharmacy reservation queue |
| | `PATCH /reservations/{id}/accept` | `pharmacy_owner` | Accept (`requested` -> `accepted`) if stock sufficient |
| | `PATCH /reservations/{id}/reject` | `pharmacy_owner` | Reject (`requested` -> `rejected` with reason) |
| | `PATCH /reservations/{id}/complete` | `pharmacy_owner` | Complete pickup (`accepted` -> `completed`), decrement inventory & log movement |
| | `PATCH /reservations/{id}/cancel` | `customer` | Customer cancels `requested` reservation |
| **ML & Analytics** | `GET /ml/forecast` | `pharmacy_owner`, `admin` | 7–14 day demand prediction (labelled as prediction) |
| | `GET /ml/anomalies` | `pharmacy_owner`, `admin` | IsolationForest + rule-based stock anomaly alerts |
| | `PATCH /ml/anomalies/{id}/review` | `pharmacy_owner`, `admin` | Mark anomaly alert `confirmed` or `dismissed` |
| | `GET /ml/shortages` | Public / Auth | Per-molecule, per-locality shortage risk (`low`/`medium`/`high`, labelled as risk indicator) |
| | `GET /ml/metrics` | `admin` | Model comparison metrics (MAE, RMSE, sMAPE, PR-AUC, Precision/Recall) |
| **Admin** | `GET /admin/overview` | `admin` | System KPIs, locality availability, top searched & commonly unavailable medicines |
| | `GET /admin/pharmacies` | `admin` | List/verify/suspend pharmacies |
| | `PATCH /admin/pharmacies/{id}/verify` | `admin` | Toggle pharmacy verification |
| | `GET /admin/users` | `admin` | User & role management |

---

## 7. Hard Safety & Product Constraints Enforcement

1. **No Medical Advice / No Substitute Recommendations:** No endpoint or UI component recommends therapeutic equivalents or dosages. On zero-stock or search detail views, display strictly: *"Please consult a doctor or pharmacist before using any alternative."*
2. **Prediction & Risk Disclaimers:** Every forecast chart and shortage badge explicitly labels outputs as *"AI Prediction — not a guarantee"* or *"Shortage Risk Indicator — not confirmed unavailability"*.
3. **Configurable Staleness Threshold:** `STALE_THRESHOLD_HOURS=48` and `UNVERIFIED_THRESHOLD_HOURS=168` (7 days) configurable via `.env` so availability is cleanly split into **Confirmed Available** (`<= 48h`, `qty > 0`), **Stale / Unverified** (`> 48h`, `qty > 0`), and **Out of Stock** (`qty == 0`).
4. **Security:** Secrets loaded only via `.env` (with `.env.example` committed); bcrypt password hashing; strict role guards (`Depends(require_role(...))`); Pydantic input bounds (e.g., `quantity > 0`, valid lat/long); rate limiting via `slowapi`.

---

## 8. Phased Build & Verification Plan

- **Phase 1:** Project scaffold (`backend/`, `frontend/`, `ml/`, `docs/`), `.env.example`, `docker-compose.yml`, SQLAlchemy 2.x models, Alembic initial migration, JWT auth + RBAC + rate limiting, pytest auth tests, `/docs/SRS.md` draft.
- **Phase 2:** Catalogue cleaning/deduplication script (`253,973` rows -> cleaned `medicines` table + quality report), dataset loader / reproducible generator in `/ml/data_gen/`, pharmacy profile & inventory CRUD + CSV bulk upload + `stock_movements` audit trail, tests.
- **Phase 3:** Hybrid search pipeline (normalisation -> RapidFuzz -> sentence-transformers) + search benchmark on `search_logs.csv`, availability endpoint with staleness separation, Customer UI (React + Leaflet map + "Did you mean...?" + availability view), Vitest + pytest.
- **Phase 4:** Reservation state machine (`requested -> accepted / rejected / expired -> completed`) with transactional stock deduction on completion, expiration job/check, Customer & Pharmacy reservation UIs, tests.
- **Phase 5:** ML training & time-split evaluation (Linear Regression, Random Forest, XGBoost, `statsmodels` SARIMAX/Holt-Winters; IsolationForest + rule checks evaluated on `gt_anomaly_type`; shortage risk classifier evaluated on `region_weekly_molecule`), notebooks, plots, `/docs/ml_report.md`, ML API endpoints.
- **Phase 6:** Pharmacy & Admin Recharts dashboards, accessibility (ARIA labels, keyboard nav, contrast), responsive layout, `/docs/design.md`.
- **Phase 7:** Full test suite (>=70% backend coverage), `/docs/test_plan.md`, `README.md`, one-command demo seed script, end-to-end browser walkthrough & screenshots.

---

## 9. Risks & Mitigations

| Risk | Severity | Mitigation |
|---|---|---|
| **Node.js & Docker not installed on host** | High | Inform user immediately in Phase 0; use `USE_SQLITE=true` for immediate backend/ML progress; install Node.js 20 LTS via `winget` (with user approval) or guide install before Phase 1/3 frontend verification. |
| **Prophet C++ build failure on Python 3.13 / Windows** | Medium | Use `statsmodels` (ExponentialSmoothing / SARIMAX) as the time-series model—explicitly permitted by prompt (`statsmodels or Prophet`). |
| **254k-row embedding build time & RAM** | Medium | Compute embeddings in batched `float16`/normalized NumPy arrays for unique normalized `(brand_name, generic_name)` strings, or build a two-stage index (SQL/RapidFuzz top-200 shortlist + cached embeddings over the 254k catalogue, with TF-IDF fallback if offline). |
| **1.91M-row `daily_inventory_sales.csv` SQLite bulk-load speed** | Medium | Use chunked SQLAlchemy Core bulk inserts (`chunksize=25000`) for DB seeding, and read Parquet/CSV directly with pandas/polars in `/ml/pipelines/` for fast ML training. |
| **Data leakage from `gt_*` columns** | High | Enforce explicit column allowlists in ML feature pipelines and unit-test that zero `gt_*` columns appear in `X_train` / `X_test`. |
| **Browser sandbox (`exebox`) access denied on Windows** | Low | Commands run cleanly outside `exebox` when authorized; document exact local startup commands for verification. |
