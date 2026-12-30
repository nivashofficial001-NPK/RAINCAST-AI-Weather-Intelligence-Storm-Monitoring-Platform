"""ML data leakage prevention, anomaly detection, and reproducibility tests."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from app.ml.anomaly import detect_anomalies_in_series
from ml.features.engineer import FEATURE_COLUMNS, TARGET_COLUMN, build_features, chronological_split


def _make_sample_archive(days: int = 120) -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", periods=days, freq="D")
    rng = np.random.default_rng(42)
    return pd.DataFrame({
        "time": dates.strftime("%Y-%m-%d"),
        "station_name": ["Chennai"] * days,
        "latitude": [13.0827] * days,
        "longitude": [80.2707] * days,
        "temperature_2m_mean": 28 + rng.normal(0, 2, days),
        "temperature_2m_max": 32 + rng.normal(0, 2, days),
        "temperature_2m_min": 24 + rng.normal(0, 2, days),
        "precipitation_sum": np.maximum(0, rng.exponential(3.0, days)),
        "relative_humidity_2m_mean": np.clip(70 + rng.normal(0, 8, days), 20, 100),
        "surface_pressure_mean": 1010 + rng.normal(0, 3, days),
        "wind_speed_10m_max": np.maximum(2, 16 + rng.normal(0, 4, days)),
        "wind_direction_10m_dominant": rng.uniform(0, 360, days),
        "cloud_cover_mean": np.clip(45 + rng.normal(0, 20, days), 0, 100),
    })


def test_chronological_split_has_zero_future_leakage():
    raw = _make_sample_archive(180)
    feat = build_features(raw)
    assert all(c in feat.columns for c in FEATURE_COLUMNS)
    assert TARGET_COLUMN in feat.columns

    train_df, val_df, test_df = chronological_split(feat)
    assert train_df["date"].max() < val_df["date"].min()
    assert val_df["date"].max() < test_df["date"].min()
    assert len(train_df) > 0 and len(val_df) > 0 and len(test_df) > 0


def test_target_is_strictly_next_day_rainfall():
    raw = _make_sample_archive(20)
    feat = build_features(raw)
    # Row 0 after dropping lag_2d NaN corresponds to original index 1
    assert np.isclose(feat.loc[0, TARGET_COLUMN], raw.loc[2, "precipitation_sum"])
    assert np.isclose(feat.loc[0, "rain_lag_1d"], raw.loc[1, "precipitation_sum"])
    assert np.isclose(feat.loc[0, "rain_lag_2d"], raw.loc[0, "precipitation_sum"])


def test_anomaly_detection_flags_extreme_rainfall():
    series = [
        {
            "timestamp": f"2026-12-01T{h:02d}:00:00Z",
            "temperature": 28.0,
            "wind_speed": 15.0,
            "pressure": 1012.0,
            "precipitation": 0.2,
        }
        for h in range(24)
    ]
    series.append({
        "timestamp": "2026-12-02T00:00:00Z",
        "temperature": 27.0,
        "wind_speed": 75.0,  # exceeds threshold 62 km/h
        "pressure": 988.0,   # below threshold 995 hPa
        "precipitation": 85.0,  # exceeds threshold 64.5 mm
    })
    anomalies = detect_anomalies_in_series("Chennai", series)
    metrics_flagged = {a["metric"] for a in anomalies}
    assert "precipitation" in metrics_flagged
    assert "wind_speed" in metrics_flagged
    assert "pressure" in metrics_flagged
