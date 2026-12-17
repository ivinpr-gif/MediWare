# MediWare — Intelligent Medicine Availability & Shortage Prediction Platform

> **Final-Year BCA (AI Specialization) Capstone Project**

MediWare connects customers with nearby pharmacies, separates verified from stale medicine stock listings, manages pharmacy-confirmed reservation workflows, and uses machine learning for demand forecasting, stock anomaly detection, and regional shortage risk scoring.

---

## Key Features
- **3-Role Auth & RBAC:** Customer, Pharmacy Owner (with coordinates), and Admin (`bcrypt` + JWT access/refresh + `slowapi` rate limiting).
- **Cleaned 253,821-Product Medicine Catalogue:** Ingested and deduplicated from `indian_pharmaceutical_products_clean.csv` with automated data quality reporting.
- **4-Stage Intelligent Search:** Query normalisation -> RapidFuzz typo tolerance (`"Did you mean...?"`) -> `sentence-transformers/all-MiniLM-L6-v2` semantic reranking -> location radius & price/distance sorting.
- **Availability Staleness Separation:** Explicitly groups listings into **Confirmed Available** (`<= 48h`), **Stale / Unverified** (`> 48h`), and **Out of Stock** (`qty == 0`) on an interactive Leaflet map.
- **Two-Step Reservation State Machine:** `requested` -> `accepted` / `rejected` / `expired` -> `completed`. Reservations are never confirmed until accepted by the pharmacy, and inventory is updated atomically on pickup completion.
- **AI/ML Intelligence (`/ml`):**
  - **Demand Forecasting:** Ridge Linear Regression, Random Forest, XGBoost, and `statsmodels` Exponential Smoothing compared on chronological splits (`MAE=5.07`, `RMSE=8.26`).
  - **Anomaly Detection:** `IsolationForest` + deterministic stock-balance & z-score rules achieving `91.94%` recall across injected anomalies (`100%` on shrinkage/entry errors).
  - **Shortage Risk Scoring:** Regional weekly molecule risk (`low`/`medium`/`high`) trained with a 2-week horizon gap (`PR-AUC=0.3207`, `ROC-AUC=0.8318`).
- **Role Dashboards:** Recharts-powered Pharmacy Operations Dashboard and Admin Intelligence Console.

---

## Safety & Product Guardrails
- MediWare **never** recommends substitutes or claims two medicines are medically equivalent. Any mention of alternatives displays strictly: *"Please consult a doctor or pharmacist before using any alternative."*
- MediWare **never** provides medical advice or dosage guidance.
- Demand forecasts and shortage risk scores are strictly labelled as **AI predictions / risk indicators**, never guarantees.

---

## Quickstart

### Option A: Docker Compose (PostgreSQL 16 + FastAPI + React)
```bash
cp .env.example .env
# Edit .env and set a strong random JWT_SECRET_KEY and USE_SQLITE=false
docker compose up --build
```

### Option B: Local Development (SQLite Fallback)
1. **Configure Environment:**
   ```bash
   cp .env.example .env
   # Keep USE_SQLITE=true for zero-setup SQLite local dev
   ```
2. **Backend Setup & Migrations:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   alembic upgrade head
   ```
3. **Seed Demo Data (one command):**
   ```bash
   # With full dataset zip:
   python -m app.scripts.seed_demo --source /path/to/pharmacy_dataset.zip
   # Or standalone lightweight demo:
   python -m app.scripts.seed_demo
   ```
4. **Run Backend API (`http://localhost:8000`):**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
5. **Run Frontend (`http://localhost:5173`):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Seeded Demo Credentials
| Role | Email | Password |
|---|---|---|
| **Customer** | `customer@medifind.org` | `Customer123!` |
| **Pharmacy Owner** (`Metro Chemists - Indiranagar`) | `owner3001@medifind.org` | `DemoPass123!` |
| **Administrator** | `admin@medifind.org` | `Admin123!` |

*(Note: On Windows mapped network drives like `Z:\`, Vite/Vitest may hit a Node `realpath` UNC bug; running Vite/Vitest from a local NTFS directory such as `%LOCALAPPDATA%\medifind_frontend` avoids this.)*

---

## Reproducing ML Training & Benchmarks
```bash
python ml/pipelines/train_forecast.py --source /path/to/pharmacy_dataset.zip
python ml/pipelines/train_anomaly.py --source /path/to/pharmacy_dataset.zip
python ml/pipelines/train_shortage.py --source /path/to/pharmacy_dataset.zip
python ml/pipelines/eval_search.py --source /path/to/pharmacy_dataset.zip --sample 200
```
Saved model artifacts live in `ml/models/`, evaluation JSON & PNG plots in `ml/reports/`, and exploratory notebooks in `ml/notebooks/`.

---

## Testing
```bash
# Backend pytest + coverage (>=70% required, ~91% achieved)
cd backend && pytest --cov=app --cov-report=term-missing

# Frontend Vitest + production build
cd frontend && npm test && npm run build
```

---

## Academic Deliverables
- [Software Requirements Specification (SRS)](docs/SRS.md)
- [System Design Document](docs/design.md)
- [ML Experiment Report](docs/ml_report.md)
- [Test Plan](docs/test_plan.md)
- [API Reference](docs/API.md)
