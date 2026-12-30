"""Weather anomaly detection using Isolation Forest, rolling z-score, and threshold validation.

Always labels outputs as "data anomaly" / "unusual weather pattern".
Never claims that anomaly detection predicts cyclone formation.
"""

from datetime import UTC, datetime
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from app.core.time_utils import utc_now
from app.models.weather import AnomalyEvent

METRIC_THRESHOLDS: dict[str, dict[str, Any]] = {
    "temperature": {"unit": "°C", "low": 5.0, "high": 45.0},
    "wind_speed": {"unit": "km/h", "low": 0.0, "high": 62.0},
    "pressure": {"unit": "hPa", "low": 995.0, "high": 1030.0},
    "precipitation": {"unit": "mm", "low": 0.0, "high": 64.5},  # IMD heavy rain daily ref
}


def detect_anomalies_in_series(
    location_name: str,
    series: list[dict[str, Any]],
    *,
    metric_keys: tuple[str, ...] = ("temperature", "wind_speed", "pressure", "precipitation"),
) -> list[dict[str, Any]]:
    """Run rolling z-score + physical threshold + Isolation Forest across a chronological weather series."""
    if len(series) < 8:
        return []

    anomalies: list[dict[str, Any]] = []
    now = utc_now()

    # 1. Per-metric rolling-window z-score & threshold validation
    for metric in metric_keys:
        cfg = METRIC_THRESHOLDS.get(metric)
        if not cfg:
            continue
        values: list[tuple[int, float, str | None]] = []
        for idx, row in enumerate(series):
            val = row.get(metric)
            if val is None:
                continue
            try:
                fval = float(val)
                if np.isfinite(fval):
                    values.append((idx, fval, row.get("timestamp")))
            except (TypeError, ValueError):
                continue

        if len(values) < 8:
            continue

        arr = np.array([v[1] for v in values], dtype=float)
        baseline_mean = float(np.mean(arr))
        baseline_std = float(np.std(arr))

        for pos, (_idx, val, ts_str) in enumerate(values):
            # Rolling window uses strictly PRIOR points (no future leakage)
            win_start = max(0, pos - 24)
            window = arr[win_start:pos] if pos >= 6 else arr
            w_mean = float(np.mean(window))
            w_std = float(np.std(window))
            z = abs(val - w_mean) / w_std if w_std > 1e-6 else 0.0
            threshold_hit = val > cfg["high"] or val < cfg["low"]

            if z >= 3.0 or threshold_hit:
                method = "threshold_and_rolling_zscore" if (z >= 3.0 and threshold_hit) else (
                    "threshold_validation" if threshold_hit else "rolling_zscore"
                )
                score = round(min(1.0, max(z / 5.0, 0.72 if threshold_hit else 0.0)), 3)
                ts_dt = None
                if ts_str:
                    try:
                        ts_dt = datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
                        if ts_dt.tzinfo is None:
                            ts_dt = ts_dt.replace(tzinfo=UTC)
                    except ValueError:
                        ts_dt = None
                anomalies.append({
                    "location_name": location_name,
                    "metric": metric,
                    "observed_value": round(val, 2),
                    "expected_value": round(w_mean if pos >= 6 else baseline_mean, 2),
                    "unit": cfg["unit"],
                    "anomaly_score": score,
                    "severity_label": "notable" if score >= 0.75 else "unusual",
                    "detected_at": now,
                    "data_timestamp": ts_dt,
                    "method": method,
                    "details_json": {
                        "z_score": round(z, 2),
                        "baseline_std": round(w_std if pos >= 6 else baseline_std, 2),
                        "threshold_high": cfg["high"],
                        "threshold_low": cfg["low"],
                    },
                })

    # 2. Multivariate Isolation Forest across available numeric features
    matrix_rows: list[list[float]] = []
    meta_rows: list[dict[str, Any]] = []
    for row in series:
        vals = [row.get(k) for k in metric_keys]
        if all(v is not None for v in vals):
            try:
                fvals = [float(v) for v in vals]
                if all(np.isfinite(x) for x in fvals):
                    matrix_rows.append(fvals)
                    meta_rows.append(row)
            except (TypeError, ValueError):
                continue

    if len(matrix_rows) >= 24:
        X = np.array(matrix_rows, dtype=float)
        iso = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
        preds = iso.fit_predict(X)
        scores = -iso.score_samples(X)  # higher = more anomalous
        medians = np.median(X, axis=0)
        for i, pred in enumerate(preds):
            if pred == -1:
                # Identify metric deviating most from median
                diffs = np.abs(X[i] - medians) / (np.std(X, axis=0) + 1e-6)
                top_idx = int(np.argmax(diffs))
                metric = metric_keys[top_idx]
                cfg = METRIC_THRESHOLDS[metric]
                ts_str = meta_rows[i].get("timestamp")
                ts_dt = None
                if ts_str:
                    try:
                        ts_dt = datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
                        if ts_dt.tzinfo is None:
                            ts_dt = ts_dt.replace(tzinfo=UTC)
                    except ValueError:
                        ts_dt = None
                norm_score = round(float(min(1.0, max(0.3, (scores[i] - 0.3) * 1.6))), 3)
                anomalies.append({
                    "location_name": location_name,
                    "metric": metric,
                    "observed_value": round(float(X[i, top_idx]), 2),
                    "expected_value": round(float(medians[top_idx]), 2),
                    "unit": cfg["unit"],
                    "anomaly_score": norm_score,
                    "severity_label": "notable" if norm_score >= 0.72 else "unusual",
                    "detected_at": now,
                    "data_timestamp": ts_dt,
                    "method": "isolation_forest",
                    "details_json": {
                        "raw_iso_score": round(float(scores[i]), 4),
                        "features_evaluated": list(metric_keys),
                    },
                })

    # Deduplicate by (metric, data_timestamp) keeping highest anomaly score
    dedup: dict[tuple[str, str], dict[str, Any]] = {}
    for a in anomalies:
        key = (a["metric"], a["data_timestamp"].isoformat() if a["data_timestamp"] else "none")
        if key not in dedup or a["anomaly_score"] > dedup[key]["anomaly_score"]:
            dedup[key] = a
    result = sorted(dedup.values(), key=lambda x: x["anomaly_score"], reverse=True)
    return result[:25]


def persist_anomalies(db: Session, location_id: int | None, anomalies: list[dict[str, Any]]) -> list[AnomalyEvent]:
    saved: list[AnomalyEvent] = []
    for a in anomalies[:10]:
        ev = AnomalyEvent(
            location_id=location_id,
            location_name=a["location_name"],
            metric=a["metric"],
            observed_value=a["observed_value"],
            expected_value=a["expected_value"],
            unit=a["unit"],
            anomaly_score=a["anomaly_score"],
            severity_label=a["severity_label"],
            detected_at=a["detected_at"],
            data_timestamp=a.get("data_timestamp"),
            method=a["method"],
            details_json=a.get("details_json"),
        )
        db.add(ev)
        saved.append(ev)
    if saved:
        db.commit()
    return saved
