# MediFind — Phase 5 Walkthrough

## What Was Built

### 1. Reproducible ML Training Pipelines (`/ml/pipelines/`)
- **Demand Forecasting ([train_forecast.py](file:///z:/Antigravity/ml/pipelines/train_forecast.py)):**
  - Aggregates `daily_inventory_sales.csv` (`1.91M` rows) to weekly `(pharmacy_id, product_id, week_start)` demand (`220,236` train weeks `< 2026-09-03`, `85,852` test weeks `>= 2026-09-03`) using strictly causal lag/rolling features and zero `gt_*` columns.
  - Compares **LinearRegression (Ridge)** (`MAE=5.0712`, `RMSE=8.2623`), **RandomForest** (`MAE=5.1303`, `RMSE=8.4854`), **XGBoost** (`MAE=5.2953`, `RMSE=8.6919`), and **`statsmodels` ExponentialSmoothing** (`MAE=5.8043`, `RMSE=11.6965`).
  - Saves best model bundle to `ml/models/forecast_best_v1.joblib`, metrics to [forecast_metrics.json](file:///z:/Antigravity/ml/reports/forecast_metrics.json), and comparison chart to [forecast_comparison.png](file:///z:/Antigravity/ml/reports/forecast_comparison.png).
- **Stock Anomaly Detection ([train_anomaly.py](file:///z:/Antigravity/ml/pipelines/train_anomaly.py)):**
  - Fits `IsolationForest` on `1,404,736` pre-`2026-09-01` rows using observable features (`abs_balance_diff`, `stock_balance_diff`, `closing_ratio`, causal 14-day `sales_zscore`, `sudden_zero_flag`, `tenx_jump_flag`, `units_sold`).
  - Evaluates against `gt_anomaly_type` on `508,115` holdout rows (`1,154` anomalies): **Hybrid (`IsolationForest + RuleBased`)** achieves **91.94% recall** (`100%` on `entry_error_x10`, `entry_error_zero`, `stock_shrinkage`; `77.75%` on `bulk_purchase`).
  - Saves `ml/models/anomaly_iforest_v1.joblib`, [anomaly_metrics.json](file:///z:/Antigravity/ml/reports/anomaly_metrics.json), and [anomaly_evaluation.png](file:///z:/Antigravity/ml/reports/anomaly_evaluation.png).
- **Regional Shortage Risk Intelligence ([train_shortage.py](file:///z:/Antigravity/ml/pipelines/train_shortage.py)):**
  - Trains on `region_weekly_molecule.csv` (`7,791` train `<= 2026-07-31`, `3,371` test `>= 2026-08-15` with a 2-week gap; excluding `gt_event_active`).
  - **RandomForest** achieves **PR-AUC 0.3207** (vs `0.0187` prevalence), **ROC-AUC 0.8172** (`LogisticRegression` `ROC-AUC 0.8318`, `41.27%` recall in top 5% alerts).
  - Saves `ml/models/shortage_risk_v1.joblib`, [shortage_metrics.json](file:///z:/Antigravity/ml/reports/shortage_metrics.json), and [shortage_pr_roc.png](file:///z:/Antigravity/ml/reports/shortage_pr_roc.png).

### 2. Notebooks & Academic ML Report
- Created 4 notebooks in `/ml/notebooks/`: `01_eda.ipynb`, `02_forecasting.ipynb`, `03_anomaly_detection.ipynb`, and `04_shortage_risk.ipynb`.
- Authored [ml_report.md](file:///z:/Antigravity/docs/ml_report.md) documenting datasets, anti-leakage design, metric tables, plots, and limitations.

### 3. ML Serving APIs (`/api/v1/ml/*`)
- Implemented [ml.py (schemas)](file:///z:/Antigravity/backend/app/schemas/ml.py), [ml_service.py](file:///z:/Antigravity/backend/app/services/ml_service.py), and [ml.py (router)](file:///z:/Antigravity/backend/app/routers/ml.py):
  - `GET /api/v1/ml/forecast` (labelled `is_prediction=True` + disclaimer)
  - `GET /api/v1/ml/anomalies`, `POST /api/v1/ml/anomalies/scan` (vectorized IsolationForest + rules), `PATCH /api/v1/ml/anomalies/{id}/review`
  - `GET /api/v1/ml/shortages` (`low`/`medium`/`high` risk indicators + disclaimer)
  - `GET /api/v1/ml/metrics` (`admin` only)
- Populated `1,567` real anomaly alerts in `medifind.db` from recent stock movements.

---

## Known Issues
- `statsmodels` ETS runs per-series and fits slowly on thousands of sparse series (~40s in offline training); the served `/ml/forecast` endpoint uses the serialized `forecast_best_v1.joblib` model for millisecond responses.
- Frontend dashboards visualizing these ML predictions, Recharts graphs, and review queues are scheduled for **Phase 6**.
