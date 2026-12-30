"""India Meteorological Department (IMD) API provider adapter.

Officially documented portal: https://api.imd.gov.in/public/api_reference.html
Auth model: Portal registration + API Key + static IP whitelisting + JWT Bearer token.
Never fabricates responses when credentials or IP whitelisting are absent.
"""

from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.core.time_utils import utc_now
from app.providers.base import CycloneProvider, ProviderResult, WarningProvider, fetch_json_with_retry
from app.providers.validation import validate_weather_record
from app.schemas.weather import ProviderStatus

IMD_SETUP_STEPS = [
    "Register an account at https://api.imd.gov.in/public/index.php",
    "Request DEV/PROD API keys for weather, warning, and cyclone modules.",
    "Whitelist your backend server's static public IP address on the IMD portal.",
    "Generate a JWT Bearer token using your registered account credentials.",
    "Set IMD_ACCESS_MODE=jwt_and_key, IMD_API_TOKEN, and IMD_API_KEY in backend .env (never in frontend).",
    "Confirm endpoint paths against your downloaded IMD API reference PDF and restart the backend.",
]

IMD_COLOR_MAP = {
    "1": "GREEN",
    "2": "YELLOW",
    "3": "ORANGE",
    "4": "RED",
    "GREEN": "GREEN",
    "YELLOW": "YELLOW",
    "ORANGE": "ORANGE",
    "RED": "RED",
}


def _normalize_severity(raw_code: Any) -> str:
    if raw_code is None:
        return "UNKNOWN"
    text = str(raw_code).strip().upper()
    return IMD_COLOR_MAP.get(text, "UNKNOWN")


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d-%m-%Y %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


class IMDProvider(WarningProvider, CycloneProvider):
    """Auth-aware adapter for official IMD API endpoints."""

    provider_name = "imd"
    attribution = (
        "Official weather data and warnings courtesy of India Meteorological Department (IMD), "
        "Ministry of Earth Sciences, Government of India."
    )

    def __init__(self):
        self.settings = get_settings()

    def _build_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        mode = self.settings.imd_access_mode
        if mode in ("jwt_and_key", "bearer_jwt") and self.settings.imd_api_token:
            headers["Authorization"] = f"Bearer {self.settings.imd_api_token}"
        if mode in ("jwt_and_key", "api_key") and self.settings.imd_api_key:
            headers[self.settings.imd_api_key_header] = self.settings.imd_api_key
        return headers

    def _auth_required_result(self, endpoint_label: str) -> ProviderResult[Any]:
        return ProviderResult(
            status=ProviderStatus.AUTH_REQUIRED,
            data=None,
            message=(
                f"IMD API credentials are not configured for {endpoint_label}. "
                "Official IMD data requires portal registration, JWT Bearer token, API key, "
                "and static IP whitelisting at https://api.imd.gov.in/public/."
            ),
            fetched_at=utc_now(),
            source_url=f"{self.settings.imd_base_url}{endpoint_label}",
        )

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> ProviderResult[Any]:
        if not self.settings.imd_configured:
            return self._auth_required_result(path)
        url = f"{self.settings.imd_base_url.rstrip('/')}/{path.lstrip('/')}"
        status, data, error = await fetch_json_with_retry(
            url,
            params=params,
            headers=self._build_headers(),
            timeout=self.settings.http_timeout_seconds,
            max_retries=2,
        )
        return ProviderResult(
            status=status,
            data=data,
            message=error,
            fetched_at=utc_now(),
            source_url=url,
        )

    async def get_current_wx(self, station_id: str | None = None) -> ProviderResult[list[dict[str, Any]]]:
        params = {"id": station_id} if station_id else None
        res = await self._get(self.settings.imd_current_wx_path, params=params)
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            return res
        rows = res.data if isinstance(res.data, list) else [res.data]
        normalized = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            cleaned, _ = validate_weather_record({
                "station": row.get("Station") or row.get("station_name"),
                "station_id": row.get("Station Id") or row.get("station_id"),
                "observed_at": _parse_dt(
                    f"{row.get('Date of Observation', '')} {row.get('Time of Observation', '')}".strip()
                ),
                "temperature": row.get("Temperature") or row.get("temp"),
                "humidity": row.get("Humidity") or row.get("humidity"),
                "pressure": row.get("M.S.L.P") or row.get("mslp"),
                "wind_speed": row.get("Wind Speed") or row.get("wind_speed"),
                "wind_direction": row.get("Wind Direction") or row.get("wind_direction"),
                "rainfall_24h": row.get("Last 24 hrs Rainfall") or row.get("rainfall_24h"),
                "cloud_cover": row.get("Nebulosity"),
                "weather_code": row.get("Weather Code"),
                "raw": row,
            })
            normalized.append(cleaned)
        res.data = normalized
        return res

    async def get_city_forecast(self, station_id: str | None = None) -> ProviderResult[Any]:
        params = {"id": station_id} if station_id else None
        return await self._get(self.settings.imd_city_forecast_path, params=params)

    async def get_city_forecast_by_loc(self, lat: float, lon: float) -> ProviderResult[Any]:
        return await self._get(self.settings.imd_city_forecast_loc_path, params={"lat": lat, "lon": lon})

    async def get_aws_data(self, station_id: str | None = None) -> ProviderResult[Any]:
        params = {"id": station_id} if station_id else None
        return await self._get(self.settings.imd_aws_data_path, params=params)

    async def get_district_rainfall(self, district_id: str | None = None) -> ProviderResult[Any]:
        params = {"id": district_id} if district_id else None
        return await self._get(self.settings.imd_district_rainfall_path, params=params)

    async def get_district_warnings(self, district_id: str | None = None) -> ProviderResult[list[dict[str, Any]]]:
        params = {"id": district_id} if district_id else None
        res = await self._get(self.settings.imd_district_warning_path, params=params)
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            return res
        rows = res.data if isinstance(res.data, list) else [res.data]
        normalized = []
        for idx, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            ext_id = str(row.get("id") or row.get("obj_id") or f"imd-warn-{row.get('District', idx)}-{idx}")
            severity = _normalize_severity(row.get("Color") or row.get("color") or row.get("severity"))
            normalized.append({
                "external_alert_id": ext_id,
                "title": row.get("Warning") or row.get("title") or "IMD District Weather Warning",
                "warning_category": row.get("Category") or row.get("warning_type") or "District Warning",
                "description": row.get("Message") or row.get("description") or str(row.get("Warning", "")),
                "severity": severity,
                "district": row.get("District") or row.get("district"),
                "state": row.get("State") or row.get("state"),
                "issued_at": _parse_dt(row.get("Issue Time") or row.get("issued_at")),
                "valid_from": _parse_dt(row.get("Valid From") or row.get("valid_from")),
                "valid_until": _parse_dt(row.get("Valid Upto") or row.get("valid_until")),
                "geometry_geojson": row.get("geometry") or row.get("geojson"),
                "official_source_url": "https://mausam.imd.gov.in/",
                "status": "active",
            })
        res.data = normalized
        return res

    async def get_district_nowcast(self, district_id: str | None = None) -> ProviderResult[list[dict[str, Any]]]:
        params = {"id": district_id} if district_id else None
        res = await self._get(self.settings.imd_district_nowcast_path, params=params)
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            return res
        rows = res.data if isinstance(res.data, list) else [res.data]
        normalized = []
        for idx, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            normalized.append({
                "external_alert_id": str(row.get("id") or f"imd-nowcast-{idx}"),
                "title": row.get("Nowcast") or "IMD District Nowcast",
                "warning_category": "Nowcast",
                "description": row.get("Message") or row.get("Nowcast") or "",
                "severity": _normalize_severity(row.get("Color") or row.get("color")),
                "district": row.get("District") or row.get("district"),
                "state": row.get("State") or row.get("state"),
                "issued_at": _parse_dt(row.get("toi") or row.get("issued_at")),
                "valid_until": _parse_dt(row.get("vupto") or row.get("valid_until")),
                "official_source_url": "https://mausam.imd.gov.in/",
                "status": "active",
            })
        res.data = normalized
        return res

    async def get_cyclone_track(self) -> ProviderResult[list[dict[str, Any]]]:
        res = await self._get(self.settings.imd_cyclone_track_path)
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            return res
        rows = res.data if isinstance(res.data, list) else [res.data]
        events = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = row.get("storm_name") or row.get("Name") or row.get("name")
            if not name:
                continue
            events.append(row)
        res.data = events
        return res

    async def get_cyclone_wind_warning(self) -> ProviderResult[dict[str, Any]]:
        return await self._get(self.settings.imd_cyclone_wind_path)

    async def get_cyclone_uncertainty_cone(self) -> ProviderResult[dict[str, Any]]:
        return await self._get(self.settings.imd_cyclone_cone_path)

    async def get_radar(self) -> ProviderResult[dict[str, Any]]:
        return await self._get(self.settings.imd_radar_path)

    async def get_lightning(self) -> ProviderResult[dict[str, Any]]:
        return await self._get(self.settings.imd_lightning_path)

    async def get_sunmoon(self, station_id: str | None = None) -> ProviderResult[dict[str, Any]]:
        params = {"id": station_id} if station_id else None
        return await self._get(self.settings.imd_sunmoon_path, params=params)
