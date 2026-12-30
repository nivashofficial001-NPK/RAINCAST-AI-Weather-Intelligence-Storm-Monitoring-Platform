"""Fetch permitted historical weather dataset from Open-Meteo Archive API (CC BY 4.0)."""

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = PROJECT_ROOT / "ml" / "datasets"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_STATIONS = [
    {"name": "Chennai", "latitude": 13.0827, "longitude": 80.2707},
    {"name": "Bengaluru", "latitude": 12.9716, "longitude": 77.5946},
    {"name": "Mumbai", "latitude": 19.0760, "longitude": 72.8777},
    {"name": "Kolkata", "latitude": 22.5726, "longitude": 88.3639},
]

DAILY_VARS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "surface_pressure_mean",
    "wind_speed_10m_max",
    "wind_direction_10m_dominant",
    "cloud_cover_mean",
]


def fetch_station_archive(
    name: str, latitude: float, longitude: float, start_date: str, end_date: str
) -> pd.DataFrame:
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(DAILY_VARS),
        "timezone": "Asia/Kolkata",
        "wind_speed_unit": "kmh",
    }
    resp = httpx.get(url, params=params, timeout=30.0)
    resp.raise_for_status()
    payload = resp.json()
    daily = payload.get("daily", {})
    df = pd.DataFrame(daily)
    df["station_name"] = name
    df["latitude"] = latitude
    df["longitude"] = longitude
    return df


def main() -> int:
    end_dt = (datetime.now(UTC).date() - timedelta(days=7))
    start_dt = end_dt - timedelta(days=365 * 5)  # 5 years daily history
    start_date = start_dt.isoformat()
    end_date = end_dt.isoformat()

    frames = []
    for st in DEFAULT_STATIONS:
        print(f"Fetching {st['name']} ({start_date} -> {end_date})...")
        df = fetch_station_archive(st["name"], st["latitude"], st["longitude"], start_date, end_date)
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    out_csv = DATASETS_DIR / "india_daily_weather_archive.csv"
    combined.to_csv(out_csv, index=False)

    meta = {
        "dataset_name": "india_daily_weather_archive",
        "provider": "Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis)",
        "license": "CC BY 4.0 (https://open-meteo.com/en/terms) — non-commercial free tier",
        "download_date_utc": datetime.now(UTC).isoformat(),
        "version": "1.0.0",
        "geographic_coverage": [s["name"] for s in DEFAULT_STATIONS],
        "temporal_resolution": "daily",
        "time_coverage": {"start_date": start_date, "end_date": end_date},
        "row_count": int(len(combined)),
        "units": {
            "temperature": "°C",
            "precipitation_sum": "mm/day",
            "relative_humidity_2m_mean": "%",
            "surface_pressure_mean": "hPa",
            "wind_speed_10m_max": "km/h",
            "wind_direction_10m_dominant": "degrees (FROM)",
            "cloud_cover_mean": "%",
        },
        "note": "Reanalysis gridded dataset; not direct rain-gauge station observations.",
    }
    meta_path = DATASETS_DIR / "india_daily_weather_archive.metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved {len(combined)} rows to {out_csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
