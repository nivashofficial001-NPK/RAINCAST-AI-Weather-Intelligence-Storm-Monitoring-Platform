"""Time-series-safe feature engineering for next-24h daily rainfall prediction.

CRITICAL RULE: All input features use data available at or BEFORE day t.
Target variable `target_rain_next_24h` is `precipitation_sum` on day t+1.
Never uses future values inside lag or rolling features.
"""

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "temperature_mean",
    "temp_range",
    "humidity_mean",
    "wind_speed_max",
    "wind_dir_sin",
    "wind_dir_cos",
    "pressure_mean",
    "cloud_cover",
    "rain_lag_1d",
    "rain_lag_2d",
    "rain_roll_3d",
    "rain_roll_7d",
    "pressure_diff_1d",
    "month",
    "day",
    "doy_sin",
    "doy_cos",
    "latitude",
    "longitude",
]

TARGET_COLUMN = "target_rain_next_24h"


def build_features(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw daily archive and construct strictly causal features per station."""
    df = raw_df.copy()
    df["date"] = pd.to_datetime(df["time"], errors="coerce")
    df = df.dropna(subset=["date", "precipitation_sum"]).copy()
    df = df.sort_values(["station_name", "date"]).reset_index(drop=True)

    # Rename Open-Meteo column names to internal canonical feature names
    df["temperature_mean"] = pd.to_numeric(df.get("temperature_2m_mean"), errors="coerce")
    df["temp_max"] = pd.to_numeric(df.get("temperature_2m_max"), errors="coerce")
    df["temp_min"] = pd.to_numeric(df.get("temperature_2m_min"), errors="coerce")
    df["temp_range"] = df["temp_max"] - df["temp_min"]
    df["humidity_mean"] = pd.to_numeric(df.get("relative_humidity_2m_mean"), errors="coerce")
    df["pressure_mean"] = pd.to_numeric(df.get("surface_pressure_mean"), errors="coerce")
    df["wind_speed_max"] = pd.to_numeric(df.get("wind_speed_10m_max"), errors="coerce")
    wind_dir = pd.to_numeric(df.get("wind_direction_10m_dominant"), errors="coerce").fillna(0.0)
    rad = np.deg2rad(wind_dir)
    df["wind_dir_sin"] = np.sin(rad)
    df["wind_dir_cos"] = np.cos(rad)
    df["cloud_cover"] = pd.to_numeric(df.get("cloud_cover_mean"), errors="coerce")
    df["precip_today"] = pd.to_numeric(df["precipitation_sum"], errors="coerce").clip(lower=0.0)

    # Strictly causal per-station lags and rolling windows
    grp = df.groupby("station_name", sort=False)
    df["rain_lag_1d"] = df["precip_today"]
    df["rain_lag_2d"] = grp["precip_today"].shift(1)
    df["rain_roll_3d"] = grp["precip_today"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    df["rain_roll_7d"] = grp["precip_today"].transform(lambda s: s.rolling(7, min_periods=1).sum())
    df["pressure_diff_1d"] = grp["pressure_mean"].diff(1)

    # Calendar cyclical features
    df["month"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    doy = df["date"].dt.dayofyear
    df["doy_sin"] = np.sin(2.0 * np.pi * doy / 365.25)
    df["doy_cos"] = np.cos(2.0 * np.pi * doy / 365.25)

    # Target: strictly NEXT day rainfall (t+1)
    df[TARGET_COLUMN] = grp["precip_today"].shift(-1)

    # Drop boundary rows without next-day target or lag history
    df = df.dropna(subset=[TARGET_COLUMN, "rain_lag_2d"]).reset_index(drop=True)
    return df


def chronological_split(df: pd.DataFrame, train_frac: float = 0.70, val_frac: float = 0.15):
    """Split strictly by date so no future observation ever leaks into training or validation."""
    unique_dates = np.sort(df["date"].unique())
    n = len(unique_dates)
    train_end = unique_dates[int(n * train_frac)]
    val_end = unique_dates[int(n * (train_frac + val_frac))]

    train_df = df[df["date"] < train_end].copy()
    val_df = df[(df["date"] >= train_end) & (df["date"] < val_end)].copy()
    test_df = df[df["date"] >= val_end].copy()
    return train_df, val_df, test_df
