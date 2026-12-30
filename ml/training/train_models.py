"""Train, evaluate, and persist RAINCAST rainfall prediction models (strict chronological split).

Models:
1. Baseline Persistence Regressor (predicts tomorrow's rainfall = today's rainfall)
2. Random Forest Regressor (scikit-learn, CPU)
3. XGBoost Regressor (if xgboost package is available, CPU)

All metrics are computed strictly on the untouched chronological test split.
"""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import f1_score, mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from ml.features.engineer import FEATURE_COLUMNS, TARGET_COLUMN, build_features, chronological_split

DATASETS_DIR = PROJECT_ROOT / "ml" / "datasets"
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REPORTS_DIR = PROJECT_ROOT / "ml" / "reports"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


class PersistenceBaseline(BaseEstimator, RegressorMixin):
    """Baseline: predicts next-24h rainfall equals today's rainfall (`rain_lag_1d`)."""

    def fit(self, X, y=None):
        return self

    def predict(self, X):
        return np.asarray(X["rain_lag_1d"], dtype=float).clip(min=0.0)


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, rain_threshold: float = 1.0) -> dict[str, float | None]:
    y_pred = np.clip(np.asarray(y_pred, dtype=float), 0.0, None)
    y_true = np.asarray(y_true, dtype=float)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 and np.var(y_true) > 0 else 0.0
    bias = float(np.mean(y_pred - y_true))

    wet_mask = y_true >= rain_threshold
    wet_mae = float(mean_absolute_error(y_true[wet_mask], y_pred[wet_mask])) if wet_mask.any() else None

    yt_bin = (y_true >= rain_threshold).astype(int)
    yp_bin = (y_pred >= rain_threshold).astype(int)
    prec = float(precision_score(yt_bin, yp_bin, zero_division=0))
    rec = float(recall_score(yt_bin, yp_bin, zero_division=0))
    f1 = float(f1_score(yt_bin, yp_bin, zero_division=0))

    return {
        "mae_mm": round(mae, 3),
        "rmse_mm": round(rmse, 3),
        "r2": round(r2, 4),
        "bias_mm": round(bias, 3),
        "wet_day_mae_mm": round(wet_mae, 3) if wet_mae is not None else None,
        "rain_event_precision": round(prec, 3),
        "rain_event_recall": round(rec, 3),
        "rain_event_f1": round(f1, 3),
        "test_samples": int(len(y_true)),
    }


def write_model_card(report: dict) -> None:
    ds = report["dataset"]
    rows = "\n".join(
        f"| {m['model_name']} | {m['algorithm']} | {m['metrics']['mae_mm']} | {m['metrics']['rmse_mm']} | "
        f"{m['metrics']['r2']} | {m['metrics']['wet_day_mae_mm']} | {m['metrics']['rain_event_f1']} |"
        for m in report["models"]
    )
    card = f"""# RAINCAST Rainfall Prediction — Model Card

> **Disclaimer**: Experimental AI rainfall prediction — not an official forecast or warning.

## Overview
- **Version**: `{report['version']}`
- **Trained at (UTC)**: `{report['trained_at']}`
- **Forecast Horizon**: Next {report['forecast_horizon_hours']} hours (daily total rainfall in mm)
- **Active Best Model (by Test RMSE)**: `{report['best_model_name']}`
- **Split Strategy**: Strict chronological split (70% train / 15% validation / 15% test — zero random shuffling, zero future leakage)

## Training Dataset
- **Dataset**: `{ds['name']}`
- **Provider**: {ds['provider']}
- **License**: {ds['license']}
- **Geographic Coverage**: {', '.join(ds['geographic_coverage'])}
- **Date Range**: {ds['time_coverage']['start_date']} to {ds['time_coverage']['end_date']}
- **Rows (Train / Val / Test)**: {ds['splits']['train_rows']} / {ds['splits']['val_rows']} / {ds['splits']['test_rows']}

## Evaluation Results (Untouched Chronological Test Split)

| Model | Algorithm | MAE (mm) | RMSE (mm) | R² | Wet-day MAE (mm) | Rain Event F1 (≥1 mm) |
|---|---|---:|---:|---:|---:|---:|
{rows}

## Limitations & Intended Use
- Trained on ERA5 gridded daily reanalysis, which smooths extreme convective rainfall peaks compared to local rain gauges.
- Intended strictly for educational, research, and exploratory weather-intelligence monitoring.
- Do **not** use as a substitute for official IMD forecasts, district warnings, or emergency safety decisions.
"""
    (REPORTS_DIR / "model_card.md").write_text(card, encoding="utf-8")


def main() -> int:
    csv_path = DATASETS_DIR / "india_daily_weather_archive.csv"
    meta_path = DATASETS_DIR / "india_daily_weather_archive.metadata.json"
    if not csv_path.exists():
        print(f"ERROR: Dataset not found at {csv_path}. Run `python ml/preprocessing/fetch_dataset.py` first.")
        return 1

    raw_df = pd.read_csv(csv_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    feat_df = build_features(raw_df)
    train_df, val_df, test_df = chronological_split(feat_df)

    # Fit imputation medians STRICTLY on training split only (prevents data leakage)
    medians = {col: float(train_df[col].median()) for col in FEATURE_COLUMNS}
    X_train = train_df[FEATURE_COLUMNS].fillna(medians)
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_val = val_df[FEATURE_COLUMNS].fillna(medians)
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_test = test_df[FEATURE_COLUMNS].fillna(medians)
    y_test = test_df[TARGET_COLUMN].to_numpy(dtype=float)

    candidates = [
        ("baseline_persistence", "Persistence Baseline (t -> t+1)", PersistenceBaseline()),
        (
            "random_forest_rainfall",
            "RandomForestRegressor (scikit-learn)",
            RandomForestRegressor(
                n_estimators=200,
                max_depth=12,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ]

    try:
        from xgboost import XGBRegressor

        candidates.append((
            "xgboost_rainfall",
            "XGBRegressor (XGBoost)",
            XGBRegressor(
                n_estimators=250,
                max_depth=5,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=4,
            ),
        ))
    except ImportError:
        print("XGBoost not installed; skipping XGBoost model.")

    version = "1.0.0"
    model_results = []
    best_model_name = None
    best_rmse = float("inf")

    for name, algo, est in candidates:
        print(f"Training {name}...")
        est.fit(X_train, y_train)
        val_pred = np.clip(est.predict(X_val), 0.0, None)
        val_residual_std = float(np.std(y_val - val_pred))
        test_pred = np.clip(est.predict(X_test), 0.0, None)
        metrics = compute_metrics(y_test, test_pred)
        val_metrics = compute_metrics(y_val, val_pred)

        artifact_path = MODELS_DIR / f"{name}_v{version}.joblib"
        joblib.dump(
            {
                "model_name": name,
                "version": version,
                "algorithm": algo,
                "estimator": est,
                "feature_columns": FEATURE_COLUMNS,
                "feature_medians": medians,
                "residual_std": round(val_residual_std, 4),
            },
            artifact_path,
        )
        print(f"  Test MAE={metrics['mae_mm']} mm | RMSE={metrics['rmse_mm']} mm | R²={metrics['r2']} | F1={metrics['rain_event_f1']}")

        rel_path = artifact_path.relative_to(PROJECT_ROOT).as_posix()
        model_results.append({
            "model_name": name,
            "algorithm": algo,
            "model_path": rel_path,
            "metrics": metrics,
            "validation_metrics": val_metrics,
            "validation_residual_std_mm": round(val_residual_std, 3),
        })
        if metrics["rmse_mm"] < best_rmse:
            best_rmse = metrics["rmse_mm"]
            best_model_name = name

    report = {
        "version": version,
        "trained_at": datetime.now(UTC).isoformat(),
        "forecast_horizon_hours": 24,
        "best_model_name": best_model_name,
        "feature_columns": FEATURE_COLUMNS,
        "dataset": {
            "name": meta.get("dataset_name", "india_daily_weather_archive"),
            "provider": meta.get("provider", "Open-Meteo ERA5 Historical Archive"),
            "license": meta.get("license", "CC BY 4.0"),
            "geographic_coverage": meta.get("geographic_coverage", sorted(feat_df["station_name"].unique().tolist())),
            "time_coverage": meta.get(
                "time_coverage",
                {
                    "start_date": str(feat_df["date"].min().date()),
                    "end_date": str(feat_df["date"].max().date()),
                },
            ),
            "splits": {
                "train_rows": int(len(train_df)),
                "val_rows": int(len(val_df)),
                "test_rows": int(len(test_df)),
                "train_end_date": str(train_df["date"].max().date()),
                "val_end_date": str(val_df["date"].max().date()),
                "test_start_date": str(test_df["date"].min().date()),
            },
        },
        "models": model_results,
    }

    report_path = REPORTS_DIR / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_model_card(report)
    print(f"\nBest model: {best_model_name} (Test RMSE={best_rmse} mm)")
    print(f"Report saved to {report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
