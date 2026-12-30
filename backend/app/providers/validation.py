"""Data quality validation checks — reject corrupt readings instead of fabricating plausible values."""

from datetime import datetime
from typing import Any

from app.core.time_utils import ensure_utc, utc_now

VALID_RANGES: dict[str, tuple[float, float]] = {
    "temperature": (-60.0, 62.0),
    "feels_like": (-75.0, 75.0),
    "humidity": (0.0, 100.0),
    "pressure": (850.0, 1090.0),
    "wind_speed": (0.0, 420.0),
    "wind_gust": (0.0, 460.0),
    "wind_direction": (0.0, 360.0),
    "precipitation": (0.0, 2000.0),
    "rainfall_24h": (0.0, 2500.0),
    "cloud_cover": (0.0, 100.0),
    "uv_index": (0.0, 20.0),
    "solar_radiation": (0.0, 1600.0),
    "precipitation_probability": (0.0, 100.0),
}


def validate_coordinates(latitude: float, longitude: float) -> tuple[bool, str | None]:
    if not (-90.0 <= latitude <= 90.0):
        return False, f"Invalid latitude {latitude}: must be between -90 and 90."
    if not (-180.0 <= longitude <= 180.0):
        return False, f"Invalid longitude {longitude}: must be between -180 and 180."
    return True, None


def validate_metric(metric: str, value: Any) -> tuple[float | None, str | None]:
    """Validate a single numeric reading against physical bounds. Returns (value_or_None, error_or_None)."""
    if value is None or value == "":
        return None, None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None, f"{metric}: non-numeric value {value!r}"
    if num != num:  # NaN
        return None, f"{metric}: NaN value rejected"
    bounds = VALID_RANGES.get(metric)
    if bounds and not (bounds[0] <= num <= bounds[1]):
        return None, f"{metric}: {num} outside physical range {bounds}"
    return num, None


def validate_weather_record(record: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Validate weather dict; set invalid fields to None and return list of rejection reasons."""
    cleaned: dict[str, Any] = dict(record)
    issues: list[str] = []
    for key in VALID_RANGES:
        if key in record:
            val, err = validate_metric(key, record[key])
            cleaned[key] = val
            if err:
                issues.append(err)
    return cleaned, issues


def validate_timestamp(ts: datetime | None, allow_future_days: int = 16) -> tuple[bool, str | None]:
    if ts is None:
        return False, "Missing timestamp"
    utc_ts = ensure_utc(ts)
    if utc_ts.year < 1900:
        return False, f"Unrealistic timestamp year: {utc_ts.year}"
    if (utc_ts - utc_now()).days > allow_future_days:
        return False, f"Timestamp too far in future: {utc_ts.isoformat()}"
    return True, None


def degrees_to_compass(degrees: float | None) -> str | None:
    """Convert wind direction degrees (FROM convention) to 16-point compass notation."""
    if degrees is None:
        return None
    dirs = [
        "N", "NNE", "NE", "ENE",
        "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW",
        "W", "WNW", "NW", "NNW",
    ]
    idx = int(((degrees % 360) + 11.25) / 22.5) % 16
    return dirs[idx]
