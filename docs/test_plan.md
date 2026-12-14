# Test Plan (`/docs/test_plan.md`) — MediFind

**Project:** MediFind — Intelligent Medicine Availability and Shortage Prediction Platform  
**Test Frameworks:** `pytest` + `httpx` (`pytest-cov`), `Vitest` + `@testing-library/react` (`jsdom`)

---

## 1. Objectives & Quality Gates
- **Backend Core Coverage Gate:** >= 70% statement coverage across `backend/app/` (excluding CLI scripts).
- **Security & RBAC:** Zero unauthenticated access to protected routes (`401`); strict `403` separation across `customer`, `pharmacy_owner`, and `admin`; rate limiting (`429`) on `/auth/*` and `/search/*`.
- **Safety Invariants:** Every medicine/search/availability response includes *"Please consult a doctor or pharmacist before using any alternative."* ML forecast & shortage outputs explicitly carry prediction/risk disclaimers.
- **ML Validation:** Strict chronological train/test splits with zero `gt_*` feature leakage.

---

## 2. Test Matrix

| Suite / File | Scope | Key Assertions |
|---|---|---|
| `backend/tests/test_auth_and_rbac.py` | Auth, JWT, RBAC, Pharmacy Onboarding | Register/login (`201`/`200`), duplicate email (`409`), bad password (`401`), block self-register `admin` (`422`), role guards (`403`), refresh token validation, coordinate bounds (`422`). |
| `backend/tests/test_catalog_and_inventory.py` | Catalogue Cleaning, Inventory CRUD, CSV Bulk Upload, Audit Trail | Deduplication keeping `in_inventory_universe=True`, non-positive MRP nullified, multi-CSV zip selection, owner-scoped inventory mutations, `StockMovement` opening/closing deltas, partial CSV validation error list. |
| `backend/tests/test_search_and_availability.py` | Intelligent Search & Staleness Separation | Query normalization (`Omniclav375` -> `omniclav 375`), `"Paracetmol"` -> `"paracetamol"` Did-You-Mean suggestion, Haversine radius filter, distance/price sorting, `confirmed_available` vs `stale_unverified` vs `out_of_stock` separation. |
| `backend/tests/test_reservations.py` | Two-Step Reservation State Machine | `requested` leaves inventory untouched, customer/cross-owner blocked, `accept` confirms hold, `complete` atomically decrements inventory + writes `StockMovement`, `reject`, `cancel`, overdue `expired`. |
| `backend/tests/test_ml_endpoints.py` | ML Forecast, Anomaly Scan/Review, Shortages, Metrics | Role guards on `/ml/forecast` and `/ml/metrics`, prediction/risk disclaimers, `POST /ml/anomalies/scan` flags sudden-zero drop, `PATCH /ml/anomalies/{id}/review` persists `confirmed`. |
| `backend/tests/test_dashboards_and_admin.py` | Pharmacy & Admin Dashboards + User/Pharmacy Mgmt | Category stock aggregation, low-stock watchlist, locality availability, unavailable search stats, self-deactivation guard (`400`), user toggle. |
| `backend/tests/test_phase7_ops.py` | OpenAPI, Rate Limiting, Demo Seeding | All core endpoints exported in `/openapi.json`, SlowAPI triggers `429` after threshold, standalone `seed_demo` idempotency. |
| `frontend/src/tests/*.test.tsx` | React UI & Component Behavior (`Vitest`) | Safety disclaimer banner, dynamic Pharmacy Owner signup fields, `/pharmacy/inventory` guard, `"Did you mean"` UI, separated availability lists, `"Awaiting Pharmacy Confirmation"` reservation status, Recharts dashboard & Shortages risk page. |

---

## 3. ML Offline Evaluation Benchmarks
- **Search Benchmark (`eval_search.py`, 200 queries):** Molecule Top-1 `95.5%`, Top-5 `97.0%`; Product Top-5 `94.03%`.
- **Forecasting (`train_forecast.py`, split `2026-09-03`):** Ridge `MAE=5.07`, `RMSE=8.26` vs RandomForest (`8.49`), XGBoost (`8.69`), `statsmodels` ETS (`11.70`).
- **Anomaly Detection (`train_anomaly.py`, `>= 2026-09-01`):** Hybrid IsolationForest + Rules `Recall=91.94%`, `100%` recall on `entry_error_x10`, `entry_error_zero`, and `stock_shrinkage`.
- **Shortage Risk (`train_shortage.py`, 2-week gap):** RandomForest `PR-AUC=0.3207` (`17x` over `0.0187` prevalence), LogisticRegression `ROC-AUC=0.8318`, `41.27%` recall in top 5% alerts.

---

## 4. Execution Commands

```powershell
# Backend Tests + Coverage
Push-Location backend
pytest --cov=app --cov-report=term-missing

# Frontend Tests + TypeScript/Production Build
npm test
npm run build
```
