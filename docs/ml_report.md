# MediWare — Machine Learning Experiment Report (`/docs/ml_report.md`)

**Project:** MediWare — Intelligent Medicine Availability and Shortage Prediction Platform  
**Reproducibility Seed:** `SEED = 42`  
**Saved Model Artifacts:** `/ml/models/forecast_best_v1.joblib`, `/ml/models/anomaly_iforest_v1.joblib`, `/ml/models/shortage_risk_v1.joblib`

---

## 1. Datasets & Leakage Prevention

All ML models are trained and evaluated on the seeded 365-day dataset (`2025-12-11` to `2026-12-10`) built from `indian_pharmaceutical_products_clean.csv` (`253,973` catalogue products -> `253,821` cleaned rows, `461` stocked SKUs across `36` pharmacies in Bengaluru, Chennai, and Hyderabad).

**Strict Anti-Leakage Discipline:**
- Ground-truth simulation columns prefixed with `gt_` (`gt_unmet_demand`, `gt_anomaly_type`, `gt_reporting_reliability`, `gt_event_active`, `gt_typo_type`, `gt_intended_*`) are **never** included as input features.
- `gt_anomaly_type` is used solely as the holdout evaluation label for anomaly detection, and `gt_event_active` is excluded from shortage risk models.
- All supervised evaluations use **strict chronological splits** (never random shuffling).

---

## 2. Task A — Intelligent Medicine Search & Matching (`eval_search.py`)

**Pipeline:** Text normalisation (`omniclav375` -> `omniclav 375`) -> RapidFuzz typo detection (`"Did you mean...?"`) & candidate recall -> `sentence-transformers/all-MiniLM-L6-v2` semantic reranking -> location/stock ranking.

**Benchmark (`200` queries sampled from `search_logs.csv`, [search_benchmark.json](file:///z:/Antigravity/ml/reports/search_benchmark.json)):**

| Metric | Score |
|---|---|
| **Molecule Top-1 Accuracy** | **95.50%** |
| **Molecule Top-5 Accuracy** | **97.00%** |
| **Product Top-1 Accuracy** (`n=134`) | **86.57%** |
| **Product Top-5 Accuracy** (`n=134`) | **94.03%** |

**Molecule Top-5 Accuracy by Typo Type:** `deletion` 100.0% (`n=18`), `duplication` 100.0% (`n=11`), `insertion` 100.0% (`n=10`), `phonetic` 100.0% (`n=7`), `vowel_swap` 100.0% (`n=7`), `transposition` 80.0% (`n=10`), `none` 97.08% (`n=137`).

---

## 3. Task B — Weekly Demand Forecasting (`train_forecast.py`)

- **Grain:** Weekly `units_sold` per `(pharmacy_id, product_id, week_start)`
- **Time Split:** Train `< 2026-09-03` (`220,236` rows) | Test `>= 2026-09-03` (`85,852` rows)
- **Features:** Causal lags (`lag_1w`, `lag_2w`, `lag_4w`), rolling 4-week mean & std (`shift(1)`), prior week sync count, `month`, `week_of_year`, `city_code`, `size_tier_code`, `category_code`, `mrp_inr`.

| Model | MAE | RMSE | MAPE (%) | sMAPE (%) |
|---|---:|---:|---:|---:|
| **LinearRegression (Ridge)** *(Best)* | **5.0712** | **8.2623** | 87.39% | 54.53% |
| RandomForest | 5.1303 | 8.4854 | 87.26% | **54.31%** |
| XGBoost | 5.2953 | 8.6919 | 94.00% | 55.28% |
| Statsmodels (`ExponentialSmoothing`) | 5.8043 | 11.6965 | **86.59%** | 56.00% |

**Plot:** [forecast_comparison.png](file:///z:/Antigravity/ml/reports/forecast_comparison.png)  
**Observation:** Ridge Linear Regression achieved the lowest MAE (`5.07`) and RMSE (`8.26`) because weekly SKU demand exhibits strong linear autoregressive persistence (`lag_1w`–`lag_4w`) under over-dispersed Gamma-Poisson noise, whereas tree ensembles slightly overfit mid-year seasonal surges.

---

## 4. Task C — Stock Anomaly Detection (`train_anomaly.py`)

- **Time Split:** Train `< 2026-09-01` (`1,404,736` rows) | Test `>= 2026-09-01` (`508,115` rows; `1,154` positive injected anomalies across `bulk_purchase`, `entry_error_x10`, `entry_error_zero`, `stock_shrinkage`)
- **Observable Features:** `abs_balance_diff` (`closing - (opening + received - sold)`), `stock_balance_diff`, `closing_ratio`, causal 14-day rolling `sales_zscore`, `sudden_zero_flag`, `tenx_jump_flag`, `units_sold`.

| Detector | Precision | Recall | F1 | Flagged Rows |
|---|---:|---:|---:|---:|
| IsolationForest (unsupervised) | 0.1024 | 0.1135 | 0.1077 | 1,279 |
| **Rule-Based Checks** | **0.3162** | 0.9168 | **0.4702** | 3,346 |
| **Hybrid (IsolationForest + Rules)** | 0.2492 | **0.9194** | 0.3921 | 4,258 |

**Recall by Injected Anomaly Type (Hybrid):**
- `entry_error_x10` (`n=222`): **100.0%**
- `entry_error_zero` (`n=316`): **100.0%**
- `stock_shrinkage` (`n=198`): **100.0%**
- `bulk_purchase` (`n=418`): **77.75%**

**Plot:** [anomaly_evaluation.png](file:///z:/Antigravity/ml/reports/anomaly_evaluation.png)  
**Observation:** Unsupervised IsolationForest alone misses sparse accounting discrepancies because `abs_balance_diff` is zero on 99.9% of rows; pairing IsolationForest with deterministic stock-balance and z-score rules achieves **91.94% recall** while surfacing human-readable flags (`sudden_zero_stock`, `extreme_stock_jump`, `unusual_demand_drop`, `iforest_outlier`) for pharmacy review.

---

## 5. Task D — Local Shortage Risk Intelligence (`train_shortage.py`)

- **Grain:** Weekly `(region, molecule)` from `region_weekly_molecule.csv` (`11,902` rows)
- **Target:** `shortage_next_2w` (positive prevalence `1.87%` in test split)
- **Time Split with 2-Week Horizon Gap:** Train `<= 2026-07-31` (`7,791` rows) | Test `>= 2026-08-15` (`3,371` rows)
- **Features:** Reporting pharmacy count, SKU count, units sold, 4-week demand ratio, average days of cover + 1-week delta, SKU stockout share + lag, search volume & unavailable search share + lag, neighboring-city molecule stockout pressure (`molecule_global_stockout_share`), month, category.

| Model | ROC-AUC | PR-AUC | F1 (@0.5) | Recall @ Top 5% Alerts |
|---|---:|---:|---:|---:|
| LogisticRegression (`balanced`) | **0.8318** | 0.3094 | 0.1001 | **41.27%** |
| **RandomForest (`balanced`)** *(Saved)* | 0.8172 | **0.3207** | **0.1400** | 34.92% |
| XGBoost (`scale_pos_weight`) | 0.7868 | 0.3169 | 0.1333 | 36.51% |

**Plot:** [shortage_pr_roc.png](file:///z:/Antigravity/ml/reports/shortage_pr_roc.png)  
**Interpretation:** RandomForest achieves **PR-AUC 0.3207** (over **17×** the `0.0187` random baseline) and LogisticRegression captures **41.27%** of upcoming shortages within the top 5% alert tier. Outputs are mapped to `low` / `medium` / `high` risk scores and strictly labelled as **risk indicators, never guarantees**.

---

## 6. Limitations
1. **Synthetic Demand & Events:** Pharmacy transactions, searches, reservations, and shortage events are simulated (`SEED=42`); real-world pharmacy feeds exhibit unmodeled noise, distributor contracts, and batch recalls.
2. **Single Annual Cycle:** `365` days across `3` cities (`36` pharmacies, `461` stocked SKUs) provides one seasonal cycle; multi-year training data would improve seasonal ETS stability.
3. **Censored Demand:** Observed `units_sold` is capped when inventory hits zero (`gt_unmet_demand` is excluded from features), meaning true unconstrained demand during stockouts is underestimated.
4. **Safety Scope:** Molecule grouping is strictly for shortage risk aggregation—MediWare never recommends therapeutic substitutes or clinical dosage advice.
