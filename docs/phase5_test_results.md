# MediFind — Phase 5 Test Results

## 1. Backend Test Suite (`pytest` + `httpx`)
- **Command:** `pytest --cov=app --cov-report=term-missing`
- **Result:** **18 passed, 0 failed** (duration: `13.30s`)
- **Core Backend Coverage:** **90%** (`2,067` statements, `200` missed)

| Test Case | Status | Verified Behavior |
|---|---|---|
| Phase 1–4 suites (16 tests) | PASSED | Auth, RBAC, catalogue cleaner, inventory CRUD/CSV, search/availability, reservations |
| `test_forecast_and_shortage_endpoints_and_rbac` | PASSED | `customer` blocked (`403`) from `/ml/forecast`; `pharmacy_owner` blocked (`403`) from `/ml/metrics`; `/ml/forecast` returns `is_prediction=True` + disclaimer; `/ml/shortages` returns risk indicators + disclaimer; `admin` retrieves `/ml/metrics` |
| `test_anomaly_scan_and_review_workflow` | PASSED | `POST /ml/anomalies/scan` detects sudden-zero movement; `customer` blocked (`403`) from review; `pharmacy_owner` confirms alert with notes (`review_status="confirmed"`) |

---

## 2. Offline Chronological ML Evaluation Results
- **Forecasting (`< 2026-09-03` vs `>= 2026-09-03`):**
  - `LinearRegression`: MAE `5.0712`, RMSE `8.2623`, MAPE `87.39%`, sMAPE `54.53%`
  - `RandomForest`: MAE `5.1303`, RMSE `8.4854`, MAPE `87.26%`, sMAPE `54.31%`
  - `XGBoost`: MAE `5.2953`, RMSE `8.6919`, MAPE `94.00%`, sMAPE `55.28%`
  - `Statsmodels_ETS`: MAE `5.8043`, RMSE `11.6965`, MAPE `86.59%`, sMAPE `56.00%`
- **Anomaly Detection (`>= 2026-09-01`, `508,115` rows, `1,154` positives):**
  - `IsolationForest`: Precision `0.1024`, Recall `0.1135`, F1 `0.1077`
  - `RuleBased`: Precision `0.3162`, Recall `0.9168`, F1 `0.4702`
  - `Hybrid_IForest_Plus_Rules`: Precision `0.2492`, Recall `0.9194`, F1 `0.3921` (`100%` on `entry_error_x10`/`entry_error_zero`/`stock_shrinkage`, `77.75%` on `bulk_purchase`)
- **Shortage Risk (`<= 2026-07-31` train, `>= 2026-08-15` test, `1.87%` positive rate):**
  - `LogisticRegression`: ROC-AUC `0.8318`, PR-AUC `0.3094`, Recall@5% `0.4127`
  - `RandomForest`: ROC-AUC `0.8172`, PR-AUC `0.3207`, Recall@5% `0.3492`
  - `XGBoost`: ROC-AUC `0.7868`, PR-AUC `0.3169`, Recall@5% `0.3651`

---

## 3. Live ML API Verification (`uvicorn` against seeded `medifind.db`)
- `GET /api/v1/ml/forecast?horizon_weeks=2` -> `200` (`5` series, `model: LinearRegression`, `2` prediction points each)
- `GET /api/v1/ml/anomalies?limit=5` -> `200` (`5` alerts from `1,567` persisted alerts, flags e.g. `extreme_stock_jump`)
- `GET /api/v1/ml/shortages?limit=5` -> `200` (`Chennai Folic Acid high`)
- `GET /api/v1/ml/metrics` (`admin`) -> `200` (`['forecast', 'anomaly', 'shortage', 'search']`)
