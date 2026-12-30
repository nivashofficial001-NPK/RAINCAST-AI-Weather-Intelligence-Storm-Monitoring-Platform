"""ML model registry loader and experimental rainfall prediction inference wrapper."""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.time_utils import to_ist_iso, utc_now
from app.models.weather import MLModel, MLPrediction, WeatherSource

logger = logging.getLogger(__name__)


def sync_registered_models(db: Session) -> int:
    """Sync trained model artifacts from ml/reports/evaluation_report.json into the ml_models table."""
    settings = get_settings()
    report_path = Path(settings.ml_reports_dir) / "evaluation_report.json"
    if not report_path.exists():
        return 0

    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to parse evaluation_report.json: %s", exc)
        return 0

    version = report.get("version", "v1.0.0")
    dataset_name = report.get("dataset", {}).get("name", "unknown")
    horizon_h = int(report.get("forecast_horizon_hours", 24))
    feature_cols = report.get("feature_columns", [])
    best_name = report.get("best_model_name")
    train_dt_str = report.get("trained_at")
    try:
        train_dt = datetime.fromisoformat(train_dt_str.replace("Z", "+00:00")) if train_dt_str else utc_now()
    except Exception:
        train_dt = utc_now()

    count = 0
    for m in report.get("models", []):
        m_name = m["model_name"]
        m_path = m.get("model_path", "")
        if m_path and not Path(m_path).is_absolute():
            m_path = str((Path(settings.ml_models_dir).parents[1] / m_path).resolve())
        existing = (
            db.query(MLModel)
            .filter(MLModel.model_name == m_name, MLModel.version == version)
            .first()
        )
        status = "active" if m_name == best_name else "evaluated"
        if existing:
            existing.evaluation_metrics_json = m["metrics"]
            existing.feature_columns_json = feature_cols
            existing.model_path = m_path
            existing.training_date = train_dt
            existing.training_dataset = dataset_name
            existing.status = status
        else:
            db.add(
                MLModel(
                    model_name=m_name,
                    version=version,
                    algorithm=m.get("algorithm", m_name),
                    forecast_horizon_hours=horizon_h,
                    training_dataset=dataset_name,
                    training_date=train_dt,
                    evaluation_metrics_json=m["metrics"],
                    feature_columns_json=feature_cols,
                    model_path=m_path,
                    status=status,
                )
            )
        count += 1

    src = db.query(WeatherSource).filter(WeatherSource.provider_name == "raincast_ml").first()
    if src and count > 0:
        src.status = "CONNECTED"
        src.status_message = f"Loaded {count} trained rainfall model(s) (active: {best_name})."
        src.last_success_at = utc_now()

    db.commit()
    return count


def predict_rainfall(
    db: Session,
    *,
    latitude: float,
    longitude: float,
    location_id: int | None,
    features: dict[str, Any],
    input_source_note: str,
    model_name: str | None = None,
) -> dict[str, Any]:
    """Run CPU inference using the active trained model artifact. Never fabricates accuracy or values."""
    sync_registered_models(db)
    query = db.query(MLModel)
    if model_name:
        model_row = query.filter(MLModel.model_name == model_name).order_by(MLModel.training_date.desc()).first()
    else:
        model_row = (
            query.filter(MLModel.status == "active").order_by(MLModel.training_date.desc()).first()
            or query.order_by(MLModel.training_date.desc()).first()
        )
    if not model_row:
        raise FileNotFoundError(
            "No trained rainfall prediction model is available yet. "
            "Run `python ml/training/train_models.py` to train and register models."
        )

    artifact_path = Path(model_row.model_path)
    if not artifact_path.exists():
        raise FileNotFoundError(f"Model artifact file missing: {artifact_path.name}")

    artifact = joblib.load(artifact_path)
    estimator = artifact["estimator"]
    feature_cols: list[str] = artifact.get("feature_columns") or model_row.feature_columns_json or []
    medians: dict[str, float] = artifact.get("feature_medians", {})
    residual_std: float | None = artifact.get("residual_std")

    now = utc_now()
    row_dict: dict[str, float] = {}
    for col in feature_cols:
        raw_val = features.get(col)
        if raw_val is None:
            raw_val = medians.get(col, 0.0)
        try:
            fval = float(raw_val)
            row_dict[col] = fval if np.isfinite(fval) else float(medians.get(col, 0.0))
        except (TypeError, ValueError):
            row_dict[col] = float(medians.get(col, 0.0))

    X_df = pd.DataFrame([row_dict], columns=feature_cols)
    raw_pred = float(estimator.predict(X_df)[0])
    pred_mm = round(max(0.0, raw_pred), 2)

    low_mm = None
    high_mm = None
    uncertainty_method = None
    if residual_std is not None and np.isfinite(residual_std) and residual_std > 0:
        # Approximate 80% normal residual band from chronological validation residuals
        margin = 1.28 * float(residual_std)
        low_mm = round(max(0.0, pred_mm - margin), 2)
        high_mm = round(pred_mm + margin, 2)
        uncertainty_method = "±1.28 × validation residual std (approximate 80% interval)"

    pred_for = now + timedelta(hours=model_row.forecast_horizon_hours)
    interval_label = f"Next {model_row.forecast_horizon_hours} hours (daily total)"

    rec = MLPrediction(
        model_id=model_row.id,
        location_id=location_id,
        latitude=latitude,
        longitude=longitude,
        generated_at=now,
        prediction_for=pred_for,
        interval_label=interval_label,
        predicted_rainfall=pred_mm,
        prediction_interval_low=low_mm,
        prediction_interval_high=high_mm,
        model_metadata_json={
            "model_name": model_row.model_name,
            "model_version": model_row.version,
            "algorithm": model_row.algorithm,
            "inputs_used": row_dict,
            "input_source_note": input_source_note,
            "uncertainty_method": uncertainty_method,
        },
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return {
        "data_type": "AI_PREDICTION",
        "disclaimer": "Experimental AI rainfall prediction — not an official forecast.",
        "prediction_id": rec.id,
        "predicted_rainfall_mm": pred_mm,
        "interval_label": interval_label,
        "prediction_for": pred_for,
        "prediction_for_ist": to_ist_iso(pred_for),
        "prediction_interval_low_mm": low_mm,
        "prediction_interval_high_mm": high_mm,
        "uncertainty_method": uncertainty_method,
        "model_name": model_row.model_name,
        "model_version": model_row.version,
        "algorithm": model_row.algorithm,
        "last_training_date": model_row.training_date,
        "evaluation_metrics": model_row.evaluation_metrics_json,
        "inputs_used": row_dict,
        "input_source_note": input_source_note,
    }
