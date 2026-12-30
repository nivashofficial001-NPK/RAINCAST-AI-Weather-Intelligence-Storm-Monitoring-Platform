"""Open-Meteo weather forecast, geocoding, and historical archive provider adapter (CC BY 4.0)."""

from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.core.time_utils import utc_now
from app.providers.base import ProviderResult, WeatherProvider, fetch_json_with_retry
from app.providers.validation import degrees_to_compass, validate_coordinates, validate_weather_record
from app.schemas.weather import ProviderStatus

WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

CURRENT_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "is_day",
    "precipitation",
    "rain",
    "showers",
    "weather_code",
    "cloud_cover",
    "pressure_msl",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
]

HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation_probability",
    "precipitation",
    "rain",
    "showers",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "uv_index",
    "shortwave_radiation",
    "pressure_msl",
    "visibility",
    "weather_code",
]

DAILY_VARS = [
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "precipitation_probability_max",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
    "sunrise",
    "sunset",
    "daylight_duration",
    "uv_index_max",
]


def describe_wmo_code(code: int | None) -> str:
    if code is None:
        return "Unavailable"
    return WMO_WEATHER_CODES.get(code, f"Weather code {code}")


class OpenMeteoProvider(WeatherProvider):
    """Open-Meteo adapter using a structured query builder (never hardcoded URLs)."""

    provider_name = "open_meteo"
    attribution = "Weather data by Open-Meteo.com (CC BY 4.0) — Free non-commercial tier."

    def __init__(self):
        self.settings = get_settings()

    def build_forecast_params(
        self,
        latitude: float,
        longitude: float,
        forecast_days: int = 7,
        timezone: str = "UTC",
        past_days: int = 1,
    ) -> dict[str, Any]:
        return {
            "latitude": round(latitude, 4),
            "longitude": round(longitude, 4),
            "current": ",".join(CURRENT_VARS),
            "hourly": ",".join(HOURLY_VARS),
            "daily": ",".join(DAILY_VARS),
            "timezone": timezone,
            "forecast_days": max(1, min(16, forecast_days)),
            "past_days": max(0, min(7, past_days)),
            "wind_speed_unit": "kmh",
        }

    def build_archive_params(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
    ) -> dict[str, Any]:
        return {
            "latitude": round(latitude, 4),
            "longitude": round(longitude, 4),
            "start_date": start_date,
            "end_date": end_date,
            "daily": ",".join([
                "temperature_2m_max",
                "temperature_2m_min",
                "temperature_2m_mean",
                "precipitation_sum",
                "wind_speed_10m_max",
                "relative_humidity_2m_mean",
                "surface_pressure_mean",
                "shortwave_radiation_sum",
            ]),
            "timezone": "Asia/Kolkata",
            "wind_speed_unit": "kmh",
        }

    async def get_weather_bundle(
        self, latitude: float, longitude: float, forecast_days: int = 7
    ) -> ProviderResult[dict[str, Any]]:
        ok, err = validate_coordinates(latitude, longitude)
        if not ok:
            return ProviderResult(status=ProviderStatus.INVALID_RESPONSE, message=err)

        params = self.build_forecast_params(latitude, longitude, forecast_days=forecast_days, timezone="UTC")
        status, raw, error = await fetch_json_with_retry(
            self.settings.open_meteo_base_url,
            params=params,
            timeout=self.settings.http_timeout_seconds,
            max_retries=self.settings.http_max_retries,
        )
        fetched_at = utc_now()
        if status != ProviderStatus.CONNECTED or not isinstance(raw, dict):
            return ProviderResult(
                status=status,
                message=error or "Failed to fetch forecast data from Open-Meteo.",
                fetched_at=fetched_at,
                source_url=self.settings.open_meteo_base_url,
            )

        validation_errors: list[str] = []
        current_raw = raw.get("current") or {}
        current_norm, curr_issues = validate_weather_record({
            "time": current_raw.get("time"),
            "temperature": current_raw.get("temperature_2m"),
            "feels_like": current_raw.get("apparent_temperature"),
            "humidity": current_raw.get("relative_humidity_2m"),
            "pressure": current_raw.get("pressure_msl"),
            "surface_pressure": current_raw.get("surface_pressure"),
            "wind_speed": current_raw.get("wind_speed_10m"),
            "wind_direction": current_raw.get("wind_direction_10m"),
            "wind_gust": current_raw.get("wind_gusts_10m"),
            "precipitation": current_raw.get("precipitation"),
            "rain": current_raw.get("rain"),
            "showers": current_raw.get("showers"),
            "cloud_cover": current_raw.get("cloud_cover"),
            "weather_code": current_raw.get("weather_code"),
            "is_day": current_raw.get("is_day"),
        })
        current_norm["wind_compass"] = degrees_to_compass(current_norm.get("wind_direction"))
        current_norm["weather_description"] = describe_wmo_code(current_norm.get("weather_code"))
        validation_errors.extend(curr_issues)

        # Normalize hourly array
        hourly_raw = raw.get("hourly") or {}
        times = hourly_raw.get("time") or []
        hourly_list: list[dict[str, Any]] = []
        for idx, t in enumerate(times):
            def _pick(field: str, i: int = idx):
                arr = hourly_raw.get(field)
                return arr[i] if isinstance(arr, list) and i < len(arr) else None

            item, item_issues = validate_weather_record({
                "timestamp": t,
                "temperature": _pick("temperature_2m"),
                "humidity": _pick("relative_humidity_2m"),
                "precipitation_probability": _pick("precipitation_probability"),
                "precipitation": _pick("precipitation"),
                "rain": _pick("rain"),
                "showers": _pick("showers"),
                "cloud_cover": _pick("cloud_cover"),
                "wind_speed": _pick("wind_speed_10m"),
                "wind_direction": _pick("wind_direction_10m"),
                "wind_gust": _pick("wind_gusts_10m"),
                "uv_index": _pick("uv_index"),
                "solar_radiation": _pick("shortwave_radiation"),
                "pressure": _pick("pressure_msl"),
                "visibility": _pick("visibility"),
                "weather_code": _pick("weather_code"),
            })
            item["wind_compass"] = degrees_to_compass(item.get("wind_direction"))
            if item_issues:
                validation_errors.extend(item_issues[:3])
            hourly_list.append(item)

        # Normalize daily array
        daily_raw = raw.get("daily") or {}
        d_times = daily_raw.get("time") or []
        daily_list: list[dict[str, Any]] = []
        for idx, d in enumerate(d_times):
            def _dpick(field: str, i: int = idx):
                arr = daily_raw.get(field)
                return arr[i] if isinstance(arr, list) and i < len(arr) else None

            wcode = _dpick("weather_code")
            daily_list.append({
                "date": d,
                "weather_code": wcode,
                "weather_description": describe_wmo_code(wcode),
                "temperature_max": _dpick("temperature_2m_max"),
                "temperature_min": _dpick("temperature_2m_min"),
                "precipitation_sum": _dpick("precipitation_sum"),
                "precipitation_probability_max": _dpick("precipitation_probability_max"),
                "wind_speed_max": _dpick("wind_speed_10m_max"),
                "wind_gust_max": _dpick("wind_gusts_10m_max"),
                "sunrise": _dpick("sunrise"),
                "sunset": _dpick("sunset"),
                "daylight_duration_seconds": _dpick("daylight_duration"),
                "uv_index_max": _dpick("uv_index_max"),
            })

        # Compute approximate past 24h forecast/reanalysis rainfall sum from hourly past_days=1
        now_utc = datetime.now(UTC)
        past_24h_vals = []
        for h in hourly_list:
            try:
                ht = datetime.fromisoformat(h["timestamp"].replace("Z", "+00:00"))
                if ht.tzinfo is None:
                    ht = ht.replace(tzinfo=UTC)
                age_hours = (now_utc - ht).total_seconds() / 3600.0
                if 0 <= age_hours <= 24 and h.get("precipitation") is not None:
                    past_24h_vals.append(float(h["precipitation"]))
            except Exception:
                continue
        rainfall_24h = round(sum(past_24h_vals), 2) if past_24h_vals else None

        bundle = {
            "latitude": raw.get("latitude", latitude),
            "longitude": raw.get("longitude", longitude),
            "elevation": raw.get("elevation"),
            "current": current_norm,
            "hourly": hourly_list,
            "daily": daily_list,
            "rainfall_last_24h_mm": rainfall_24h,
            "fetched_at": fetched_at.isoformat(),
        }
        return ProviderResult(
            status=ProviderStatus.CONNECTED,
            data=bundle,
            fetched_at=fetched_at,
            source_url=self.settings.open_meteo_base_url,
            errors=validation_errors[:20],
        )

    async def get_historical_weather(
        self, latitude: float, longitude: float, start_date: str, end_date: str
    ) -> ProviderResult[dict[str, Any]]:
        ok, err = validate_coordinates(latitude, longitude)
        if not ok:
            return ProviderResult(status=ProviderStatus.INVALID_RESPONSE, message=err)

        params = self.build_archive_params(latitude, longitude, start_date, end_date)
        status, raw, error = await fetch_json_with_retry(
            self.settings.open_meteo_archive_url,
            params=params,
            timeout=20.0,
            max_retries=2,
        )
        fetched_at = utc_now()
        if status != ProviderStatus.CONNECTED or not isinstance(raw, dict):
            return ProviderResult(
                status=status,
                message=error or "Failed to fetch historical archive from Open-Meteo.",
                fetched_at=fetched_at,
                source_url=self.settings.open_meteo_archive_url,
            )

        daily = raw.get("daily") or {}
        dates = daily.get("time") or []
        items: list[dict[str, Any]] = []
        missing_count = 0
        for i, dt in enumerate(dates):
            def _pick(field: str, idx: int = i):
                arr = daily.get(field)
                return arr[idx] if isinstance(arr, list) and idx < len(arr) else None

            tmax = _pick("temperature_2m_max")
            tmin = _pick("temperature_2m_min")
            precip = _pick("precipitation_sum")
            is_missing = tmax is None and tmin is None and precip is None
            if is_missing:
                missing_count += 1
            items.append({
                "timestamp": dt,
                "temperature_max": tmax,
                "temperature_min": tmin,
                "temperature_mean": _pick("temperature_2m_mean"),
                "precipitation_sum": precip,
                "wind_speed_max": _pick("wind_speed_10m_max"),
                "humidity_mean": _pick("relative_humidity_2m_mean"),
                "pressure_mean": _pick("surface_pressure_mean"),
                "solar_radiation_sum": _pick("shortwave_radiation_sum"),
                "is_missing": is_missing,
            })

        return ProviderResult(
            status=ProviderStatus.CONNECTED,
            data={
                "items": items,
                "total_days": len(items),
                "missing_days_count": missing_count,
                "start_date": start_date,
                "end_date": end_date,
            },
            fetched_at=fetched_at,
            source_url=self.settings.open_meteo_archive_url,
        )

    async def search_locations(self, query: str, count: int = 10) -> ProviderResult[list[dict[str, Any]]]:
        q = query.strip()
        if len(q) < 2:
            return ProviderResult(status=ProviderStatus.CONNECTED, data=[])

        params = {"name": q, "count": max(1, min(20, count)), "language": "en", "format": "json"}
        status, raw, error = await fetch_json_with_retry(
            self.settings.open_meteo_geocoding_url,
            params=params,
            timeout=8.0,
            max_retries=2,
        )
        fetched_at = utc_now()
        if status != ProviderStatus.CONNECTED or not isinstance(raw, dict):
            return ProviderResult(
                status=status,
                data=[],
                message=error or "Geocoding search unavailable.",
                fetched_at=fetched_at,
                source_url=self.settings.open_meteo_geocoding_url,
            )

        results = []
        for r in raw.get("results") or []:
            results.append({
                "name": r.get("name"),
                "state": r.get("admin1"),
                "district": r.get("admin2"),
                "country": r.get("country") or "Unknown",
                "latitude": r.get("latitude"),
                "longitude": r.get("longitude"),
                "location_type": r.get("feature_code") or "city",
                "population": r.get("population"),
            })
        return ProviderResult(
            status=ProviderStatus.CONNECTED,
            data=results,
            fetched_at=fetched_at,
            source_url=self.settings.open_meteo_geocoding_url,
        )
