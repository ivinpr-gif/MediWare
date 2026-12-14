"""Train and compare weekly demand forecasting models with chronological train/test split."""

import argparse
import json
import warnings
import zipfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing
from xgboost import XGBRegressor

SEED = 42
SPLIT_WEEK = "2026-09-03"


def _read_csv(source: Path, name: str, usecols=None) -> pd.DataFrame:
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source, "r") as zf:
            match = next(n for n in zf.namelist() if n.endswith(name))
            with zf.open(match) as f:
                return pd.read_csv(f, usecols=usecols)
    return pd.read_csv(source / name, usecols=usecols)


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_pred = np.clip(y_pred, 0.0, None)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    # Bounded MAPE over positive actuals + sMAPE across all rows
    pos_mask = y_true > 0
    mape = float(np.mean(np.abs(y_true[pos_mask] - y_pred[pos_mask]) / y_true[pos_mask]) * 100.0) if pos_mask.any() else 0.0
    denom = np.abs(y_true) + np.abs(y_pred)
    smape = float(np.mean(np.where(denom > 0, 200.0 * np.abs(y_true - y_pred) / denom, 0.0)))
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "mape": round(mape, 2), "smape": round(smape, 2)}


def _fit_statsmodels_forecast(weekly: pd.DataFrame, split_dt: pd.Timestamp) -> np.ndarray:
    """Fit per-series Holt-Winters / SimpleExpSmoothing on train weeks and predict test horizon."""
    preds = []
    # Pre-group by (pharmacy_id, product_id)
    test_groups = weekly[weekly["week_start"] >= split_dt].groupby(["pharmacy_id", "product_id"], sort=False)
    train_groups = {
        k: g.sort_values("week_start")["units_sold"].to_numpy(dtype=float)
        for k, g in weekly[weekly["week_start"] < split_dt].groupby(["pharmacy_id", "product_id"], sort=False)
    }

    series_preds = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for key, test_grp in test_groups:
            hist = train_groups.get(key)
            horizon = len(test_grp)
            if hist is None or len(hist) < 4:
                fc = np.full(horizon, float(np.mean(hist)) if hist is not None and len(hist) else 1.0)
            else:
                try:
                    if len(hist) >= 12 and np.std(hist) > 0:
                        model = ExponentialSmoothing(hist, trend="add", damped_trend=True, initialization_method="estimated").fit()
                    else:
                        model = SimpleExpSmoothing(hist, initialization_method="estimated").fit()
                    fc = np.clip(model.forecast(horizon), 0.0, None)
                except Exception:
                    fc = np.full(horizon, float(np.mean(hist[-4:])))
            series_preds[key] = dict(zip(test_grp.index, fc))

    test_df = weekly[weekly["week_start"] >= split_dt]
    for idx, row in test_df.iterrows():
        preds.append(series_preds[(row["pharmacy_id"], row["product_id"])][idx])
    return np.array(preds, dtype=float)


def train_forecasting(source: Path, model_dir: Path, report_dir: Path) -> dict:
    np.random.seed(SEED)
    print("Loading daily_inventory_sales, pharmacies, and catalog...")
    sales = _read_csv(source, "daily_inventory_sales.csv", usecols=["date", "pharmacy_id", "product_id", "units_sold"])
    pharmacies = _read_csv(source, "pharmacies.csv", usecols=["pharmacy_id", "city", "size_tier"])
    catalog = _read_csv(source, "medicine_catalog.csv", usecols=["product_id", "category", "mrp_inr"])

    sales["date"] = pd.to_datetime(sales["date"])
    sales["week_start"] = sales["date"] - pd.to_timedelta(sales["date"].dt.weekday, unit="D")

    weekly = (
        sales.groupby(["pharmacy_id", "product_id", "week_start"], as_index=False)
        .agg(units_sold=("units_sold", "sum"), days_reported=("date", "count"))
        .sort_values(["pharmacy_id", "product_id", "week_start"])
        .reset_index(drop=True)
    )

    # Encode static metadata
    pharmacies["city_code"] = pharmacies["city"].astype("category").cat.codes
    size_map = {"small": 0, "medium": 1, "large": 2}
    pharmacies["size_tier_code"] = pharmacies["size_tier"].map(size_map).fillna(1).astype(int)
    catalog["category"] = catalog["category"].fillna("General / Other")
    cat_categories = sorted(catalog["category"].unique())
    cat_map = {c: i for i, c in enumerate(cat_categories)}
    catalog["category_code"] = catalog["category"].map(cat_map).astype(int)
    catalog["mrp_inr"] = catalog["mrp_inr"].fillna(catalog["mrp_inr"].median())

    weekly = weekly.merge(pharmacies[["pharmacy_id", "city_code", "size_tier_code"]], on="pharmacy_id", how="left")
    weekly = weekly.merge(catalog[["product_id", "category_code", "mrp_inr"]], on="product_id", how="left")

    # Strict causal lag features (shifted so no target leakage)
    grp = weekly.groupby(["pharmacy_id", "product_id"])["units_sold"]
    weekly["lag_1w"] = grp.shift(1)
    weekly["lag_2w"] = grp.shift(2)
    weekly["lag_4w"] = grp.shift(4)
    weekly["roll_mean_4w"] = grp.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    weekly["roll_std_4w"] = grp.transform(lambda s: s.shift(1).rolling(4, min_periods=1).std()).fillna(0.0)
    weekly["prev_days_reported"] = weekly.groupby(["pharmacy_id", "product_id"])["days_reported"].shift(1).fillna(7)
    weekly["month"] = weekly["week_start"].dt.month
    weekly["week_of_year"] = weekly["week_start"].dt.isocalendar().week.astype(int)

    weekly = weekly.dropna(subset=["lag_1w", "lag_2w", "lag_4w"]).reset_index(drop=True)

    feature_cols = [
        "lag_1w",
        "lag_2w",
        "lag_4w",
        "roll_mean_4w",
        "roll_std_4w",
        "prev_days_reported",
        "month",
        "week_of_year",
        "city_code",
        "size_tier_code",
        "category_code",
        "mrp_inr",
    ]

    split_dt = pd.Timestamp(SPLIT_WEEK)
    train_df = weekly[weekly["week_start"] < split_dt].copy()
    test_df = weekly[weekly["week_start"] >= split_dt].copy()

    X_train, y_train = train_df[feature_cols].to_numpy(dtype=float), train_df["units_sold"].to_numpy(dtype=float)
    X_test, y_test = test_df[feature_cols].to_numpy(dtype=float), test_df["units_sold"].to_numpy(dtype=float)

    print(f"Train rows: {len(train_df):,} (< {SPLIT_WEEK}) | Test rows: {len(test_df):,} (>= {SPLIT_WEEK})")

    models = {
        "LinearRegression": Ridge(alpha=1.0, random_state=SEED),
        "RandomForest": RandomForestRegressor(n_estimators=80, max_depth=12, min_samples_leaf=5, random_state=SEED, n_jobs=-1),
        "XGBoost": XGBRegressor(
            n_estimators=180,
            max_depth=6,
            learning_rate=0.07,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=SEED,
            n_jobs=-1,
        ),
    }

    results = {}
    preds_by_model = {}
    for name, mdl in models.items():
        print(f"Training {name}...")
        mdl.fit(X_train, y_train)
        pred = np.clip(mdl.predict(X_test), 0.0, None)
        preds_by_model[name] = pred
        results[name] = compute_metrics(y_test, pred)

    print("Evaluating statsmodels ExponentialSmoothing time-series baseline...")
    ts_pred = _fit_statsmodels_forecast(weekly, split_dt)
    preds_by_model["Statsmodels_ETS"] = ts_pred
    results["Statsmodels_ETS"] = compute_metrics(y_test, ts_pred)

    best_name = min(
        [k for k in results if k != "Statsmodels_ETS"],
        key=lambda k: results[k]["rmse"],
    )
    overall_best = min(results, key=lambda k: results[k]["rmse"])

    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    artifact_path = model_dir / "forecast_best_v1.joblib"
    joblib.dump(
        {
            "model_name": best_name,
            "model": models[best_name],
            "feature_cols": feature_cols,
            "city_map": {c: int(i) for i, c in enumerate(pharmacies["city"].astype("category").cat.categories)},
            "size_map": size_map,
            "cat_map": cat_map,
            "split_week": SPLIT_WEEK,
            "seed": SEED,
            "metrics": results,
        },
        artifact_path,
    )

    payload = {
        "split_week": SPLIT_WEEK,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "best_tabular_model": best_name,
        "overall_best_model": overall_best,
        "models": results,
    }
    (report_dir / "forecast_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Plot comparison
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    names = list(results.keys())
    maes = [results[n]["mae"] for n in names]
    rmses = [results[n]["rmse"] for n in names]
    x = np.arange(len(names))
    axes[0].bar(x - 0.18, maes, width=0.36, label="MAE", color="#0d9488")
    axes[0].bar(x + 0.18, rmses, width=0.36, label="RMSE", color="#1e40af")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(names, rotation=15, ha="right")
    axes[0].set_ylabel("Weekly Units Error")
    axes[0].set_title("Demand Forecast Model Comparison (Test Split)")
    axes[0].legend()

    test_df["best_pred"] = preds_by_model[overall_best]
    agg = test_df.groupby("week_start")[["units_sold", "best_pred"]].sum()
    axes[1].plot(agg.index, agg["units_sold"], marker="o", label="Actual Total Demand", color="#0f172a")
    axes[1].plot(agg.index, agg["best_pred"], marker="x", linestyle="--", label=f"Predicted ({overall_best})", color="#0d9488")
    axes[1].set_title("Aggregate Weekly Demand: Actual vs Predicted")
    axes[1].tick_params(axis="x", rotation=25)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(report_dir / "forecast_comparison.png", dpi=140)
    plt.close(fig)

    print("Forecasting metrics:", json.dumps(payload, indent=2))
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MediFind demand forecasting models.")
    parser.add_argument("--source", required=True, help="Path to pharmacy_dataset.zip or folder")
    parser.add_argument("--model-dir", default=str(Path(__file__).resolve().parents[1] / "models"))
    parser.add_argument("--report-dir", default=str(Path(__file__).resolve().parents[1] / "reports"))
    args = parser.parse_args()
    train_forecasting(Path(args.source), Path(args.model_dir), Path(args.report_dir))
