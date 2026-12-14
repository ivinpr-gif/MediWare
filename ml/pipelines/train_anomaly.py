"""Train and evaluate IsolationForest + rule-based stock anomaly detection against gt_anomaly_type."""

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
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler

SEED = 42
SPLIT_DATE = "2026-09-01"


def _read_csv(source: Path, name: str) -> pd.DataFrame:
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source, "r") as zf:
            match = next(n for n in zf.namelist() if n.endswith(name))
            with zf.open(match) as f:
                return pd.read_csv(f)
    return pd.read_csv(source / name)


def build_observable_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute non-leaky anomaly features strictly from observable stock/sales columns."""
    out = df.sort_values(["pharmacy_id", "product_id", "date"]).copy()
    expected_closing = np.maximum(0.0, out["opening_stock"] + out["units_received"] - out["units_sold"])
    out["stock_balance_diff"] = out["closing_stock"] - expected_closing
    out["abs_balance_diff"] = np.abs(out["stock_balance_diff"])
    out["closing_ratio"] = (out["closing_stock"] + 1.0) / (expected_closing + 1.0)

    grp_sales = out.groupby(["pharmacy_id", "product_id"])["units_sold"]
    roll_mean = grp_sales.transform(lambda s: s.shift(1).rolling(14, min_periods=3).mean()).fillna(out["units_sold"].median())
    roll_std = grp_sales.transform(lambda s: s.shift(1).rolling(14, min_periods=3).std()).fillna(1.0).clip(lower=1.0)
    out["sales_zscore"] = (out["units_sold"] - roll_mean) / roll_std

    out["sudden_zero_flag"] = ((expected_closing >= 4) & (out["closing_stock"] == 0)).astype(float)
    out["tenx_jump_flag"] = ((out["closing_stock"] >= 5.0 * np.maximum(1.0, expected_closing)) & (out["abs_balance_diff"] >= 5)).astype(float)
    return out


def _eval_binary(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "flagged_count": int(np.sum(y_pred)),
    }


def train_anomaly_detector(source: Path, model_dir: Path, report_dir: Path) -> dict:
    np.random.seed(SEED)
    print("Loading daily_inventory_sales.csv for anomaly detection...")
    df = _read_csv(source, "daily_inventory_sales.csv")
    df = build_observable_features(df)

    # Ground-truth label used ONLY for offline evaluation (never as a feature)
    df["is_anomaly_gt"] = (df["gt_anomaly_type"].fillna("none") != "none").astype(int)

    feature_cols = [
        "abs_balance_diff",
        "stock_balance_diff",
        "closing_ratio",
        "sales_zscore",
        "sudden_zero_flag",
        "tenx_jump_flag",
        "units_sold",
    ]

    train_df = df[df["date"] < SPLIT_DATE].copy()
    test_df = df[df["date"] >= SPLIT_DATE].copy()

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train_df[feature_cols].to_numpy(dtype=float))
    X_test = scaler.transform(test_df[feature_cols].to_numpy(dtype=float))

    print(f"Fitting IsolationForest on {len(train_df):,} pre-{SPLIT_DATE} rows...")
    iforest = IsolationForest(
        n_estimators=120,
        contamination=0.0025,
        random_state=SEED,
        n_jobs=-1,
    )
    iforest.fit(X_train)

    y_test = test_df["is_anomaly_gt"].to_numpy()
    if_pred = (iforest.predict(X_test) == -1).astype(int)

    # Rule-based checks: equation mismatch OR sudden zero stock OR extreme sales z-score (>= 4.0)
    rule_pred = (
        (test_df["abs_balance_diff"] > 0)
        | (test_df["sudden_zero_flag"] == 1.0)
        | (test_df["sales_zscore"] >= 4.0)
    ).astype(int).to_numpy()

    hybrid_pred = ((if_pred == 1) | (rule_pred == 1)).astype(int)

    # Per-anomaly-type recall breakdown for Hybrid and IsolationForest
    by_type = {}
    for atype, grp in test_df.groupby("gt_anomaly_type"):
        if atype == "none":
            continue
        idx = grp.index
        mask = test_df.index.isin(idx)
        by_type[atype] = {
            "count": int(len(grp)),
            "iforest_recall": round(float(if_pred[mask].mean()), 4),
            "rule_recall": round(float(rule_pred[mask].mean()), 4),
            "hybrid_recall": round(float(hybrid_pred[mask].mean()), 4),
        }

    metrics = {
        "split_date": SPLIT_DATE,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "test_positive_count": int(y_test.sum()),
        "models": {
            "IsolationForest": _eval_binary(y_test, if_pred),
            "RuleBased": _eval_binary(y_test, rule_pred),
            "Hybrid_IForest_Plus_Rules": _eval_binary(y_test, hybrid_pred),
        },
        "recall_by_anomaly_type": by_type,
    }

    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "scaler": scaler,
            "iforest": iforest,
            "feature_cols": feature_cols,
            "zscore_threshold": 4.0,
            "seed": SEED,
            "metrics": metrics,
        },
        model_dir / "anomaly_iforest_v1.joblib",
    )
    (report_dir / "anomaly_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot Precision/Recall/F1 + per-type recall
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    m_names = ["IsolationForest", "RuleBased", "Hybrid_IForest_Plus_Rules"]
    precs = [metrics["models"][m]["precision"] for m in m_names]
    recs = [metrics["models"][m]["recall"] for m in m_names]
    f1s = [metrics["models"][m]["f1"] for m in m_names]
    x = np.arange(len(m_names))
    axes[0].bar(x - 0.25, precs, width=0.25, label="Precision", color="#0284c7")
    axes[0].bar(x, recs, width=0.25, label="Recall", color="#0d9488")
    axes[0].bar(x + 0.25, f1s, width=0.25, label="F1", color="#4f46e5")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["IsolationForest", "Rule-Based", "Hybrid"], rotation=10)
    axes[0].set_ylim(0, 1.05)
    axes[0].set_title("Anomaly Detection Evaluation (Test Split)")
    axes[0].legend()

    atypes = list(by_type.keys())
    if_rec = [by_type[t]["iforest_recall"] for t in atypes]
    hy_rec = [by_type[t]["hybrid_recall"] for t in atypes]
    x2 = np.arange(len(atypes))
    axes[1].bar(x2 - 0.18, if_rec, width=0.35, label="IsolationForest Recall", color="#0284c7")
    axes[1].bar(x2 + 0.18, hy_rec, width=0.35, label="Hybrid Recall", color="#0d9488")
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(atypes, rotation=15, ha="right")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_title("Detection Recall by Injected Anomaly Type")
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(report_dir / "anomaly_evaluation.png", dpi=140)
    plt.close(fig)

    print("Anomaly metrics:", json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MediFind stock anomaly detection models.")
    parser.add_argument("--source", required=True, help="Path to pharmacy_dataset.zip or folder")
    parser.add_argument("--model-dir", default=str(Path(__file__).resolve().parents[1] / "models"))
    parser.add_argument("--report-dir", default=str(Path(__file__).resolve().parents[1] / "reports"))
    args = parser.parse_args()
    train_anomaly_detector(Path(args.source), Path(args.model_dir), Path(args.report_dir))
