"""Train and evaluate regional weekly molecule shortage risk models with a 2-week gap split."""

import argparse
import json
import zipfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

SEED = 42
TRAIN_END = "2026-07-31"
TEST_START = "2026-08-15"


def _read_csv(source: Path, name: str) -> pd.DataFrame:
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source, "r") as zf:
            match = next(n for n in zf.namelist() if n.endswith(name))
            with zf.open(match) as f:
                return pd.read_csv(f)
    return pd.read_csv(source / name)


def _eval_classifier(y_true: np.ndarray, probs: np.ndarray, threshold: float = 0.5) -> dict:
    roc = float(roc_auc_score(y_true, probs))
    pr = float(average_precision_score(y_true, probs))
    pred = (probs >= threshold).astype(int)
    f1 = float(f1_score(y_true, pred, zero_division=0))
    # Recall at top 5% highest-risk alerts
    k = max(1, int(0.05 * len(probs)))
    top_idx = np.argsort(probs)[::-1][:k]
    recall_at_5pct = float(y_true[top_idx].sum() / max(1, y_true.sum()))
    return {
        "roc_auc": round(roc, 4),
        "pr_auc": round(pr, 4),
        "f1_at_0_5": round(f1, 4),
        "recall_at_top5pct_alerts": round(recall_at_5pct, 4),
    }


def train_shortage_model(source: Path, model_dir: Path, report_dir: Path) -> dict:
    np.random.seed(SEED)
    df = _read_csv(source, "region_weekly_molecule.csv")
    df = df.dropna(subset=["shortage_next_2w"]).copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df.sort_values(["region", "molecule", "week_start"]).reset_index(drop=True)

    # Strictly exclude gt_event_active to avoid leakage
    df["demand_ratio_vs_prior4w"] = df["demand_ratio_vs_prior4w"].fillna(1.0)
    df["unavailable_search_share"] = df["unavailable_search_share"].fillna(0.0)

    grp = df.groupby(["region", "molecule"])
    df["cover_lag1"] = grp["avg_days_of_cover"].shift(1).fillna(df["avg_days_of_cover"])
    df["cover_delta_1w"] = df["avg_days_of_cover"] - df["cover_lag1"]
    df["stockout_lag1"] = grp["sku_stockout_share"].shift(1).fillna(df["sku_stockout_share"])
    df["unavail_search_lag1"] = grp["unavailable_search_share"].shift(1).fillna(0.0)
    df["units_sold_ma4"] = grp["units_sold"].transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean()).fillna(df["units_sold"])
    df["units_sold_ratio_ma4"] = df["units_sold"] / df["units_sold_ma4"].clip(lower=1.0)

    # Neighboring-region stockout pressure for the same molecule & week
    mol_week_stockout = df.groupby(["week_start", "molecule"])["sku_stockout_share"].transform("mean")
    df["molecule_global_stockout_share"] = mol_week_stockout
    df["month"] = df["week_start"].dt.month
    cat_categories = sorted(df["category"].fillna("Other").unique())
    cat_map = {c: i for i, c in enumerate(cat_categories)}
    df["category_code"] = df["category"].fillna("Other").map(cat_map).astype(int)

    feature_cols = [
        "n_pharmacies_reporting",
        "n_skus_tracked",
        "units_sold",
        "demand_ratio_vs_prior4w",
        "avg_days_of_cover",
        "sku_stockout_share",
        "searches",
        "unavailable_search_share",
        "shortage_observed",
        "cover_delta_1w",
        "stockout_lag1",
        "unavail_search_lag1",
        "units_sold_ratio_ma4",
        "molecule_global_stockout_share",
        "month",
        "category_code",
    ]

    train_df = df[df["week_start"] <= pd.Timestamp(TRAIN_END)].copy()
    test_df = df[df["week_start"] >= pd.Timestamp(TEST_START)].copy()

    X_train = train_df[feature_cols].to_numpy(dtype=float)
    y_train = train_df["shortage_next_2w"].to_numpy(dtype=int)
    X_test = test_df[feature_cols].to_numpy(dtype=float)
    y_test = test_df["shortage_next_2w"].to_numpy(dtype=int)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    pos_weight = float((len(y_train) - y_train.sum()) / max(1, y_train.sum()))

    lr = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED)
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=8, min_samples_leaf=4, class_weight="balanced", random_state=SEED, n_jobs=-1
    )
    xgb = XGBClassifier(
        n_estimators=180,
        max_depth=4,
        learning_rate=0.05,
        scale_pos_weight=pos_weight,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=SEED,
        n_jobs=-1,
    )

    lr.fit(X_train_s, y_train)
    rf.fit(X_train, y_train)
    xgb.fit(X_train, y_train)

    probs_map = {
        "LogisticRegression": lr.predict_proba(X_test_s)[:, 1],
        "RandomForest": rf.predict_proba(X_test)[:, 1],
        "XGBoost": xgb.predict_proba(X_test)[:, 1],
    }

    results = {name: _eval_classifier(y_test, p) for name, p in probs_map.items()}
    best_name = max(results, key=lambda k: results[k]["pr_auc"])
    best_model = {"LogisticRegression": lr, "RandomForest": rf, "XGBoost": xgb}[best_name]

    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model_name": best_name,
            "model": best_model,
            "scaler": scaler if best_name == "LogisticRegression" else None,
            "feature_cols": feature_cols,
            "cat_map": cat_map,
            "seed": SEED,
            "metrics": results,
        },
        model_dir / "shortage_risk_v1.joblib",
    )

    summary = {
        "train_end": TRAIN_END,
        "test_start": TEST_START,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "test_positive_rate": round(float(y_test.mean()), 4),
        "best_model": best_name,
        "models": results,
    }
    (report_dir / "shortage_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for name, p in probs_map.items():
        fpr, tpr, _ = roc_curve(y_test, p)
        axes[0].plot(fpr, tpr, label=f"{name} (AUC={results[name]['roc_auc']:.3f})")
        prec, rec, _ = precision_recall_curve(y_test, p)
        axes[1].plot(rec, prec, label=f"{name} (PR-AUC={results[name]['pr_auc']:.3f})")

    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.4)
    axes[0].set_title("Shortage Risk Prediction — ROC Curves")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate")
    axes[0].legend(fontsize=8)

    axes[1].set_title("Shortage Risk Prediction — Precision-Recall Curves")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(report_dir / "shortage_pr_roc.png", dpi=140)
    plt.close(fig)

    print("Shortage risk metrics:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MediFind regional shortage risk models.")
    parser.add_argument("--source", required=True, help="Path to pharmacy_dataset.zip or folder")
    parser.add_argument("--model-dir", default=str(Path(__file__).resolve().parents[1] / "models"))
    parser.add_argument("--report-dir", default=str(Path(__file__).resolve().parents[1] / "reports"))
    args = parser.parse_args()
    train_shortage_model(Path(args.source), Path(args.model_dir), Path(args.report_dir))
