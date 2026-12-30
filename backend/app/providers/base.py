"""Abstract provider interfaces and HTTP retry helpers."""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Generic, TypeVar

import httpx

from app.schemas.weather import ProviderStatus

logger = logging.getLogger(__name__)
T = TypeVar("T")


@dataclass
class ProviderResult(Generic[T]):
    status: ProviderStatus
    data: T | None = None
    message: str | None = None
    fetched_at: datetime | None = None
    source_url: str | None = None
    errors: list[str] = field(default_factory=list)


async def fetch_json_with_retry(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 12.0,
    max_retries: int = 3,
) -> tuple[ProviderStatus, dict[str, Any] | list[Any] | None, str | None]:
    """HTTP GET JSON with bounded exponential backoff. Never logs secret headers."""
    delay = 0.6
    last_error = "Request failed"
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        for attempt in range(1, max_retries + 1):
            try:
                resp = await client.get(url, params=params, headers=headers)
                if resp.status_code in (401, 403):
                    return (
                        ProviderStatus.AUTH_REQUIRED,
                        None,
                        f"Upstream returned HTTP {resp.status_code}: authorization/IP whitelisting required.",
                    )
                if resp.status_code == 429:
                    last_error = "Upstream rate limit exceeded (HTTP 429)."
                    if attempt < max_retries:
                        await asyncio.sleep(delay)
                        delay *= 2
                        continue
                    return ProviderStatus.DELAYED, None, last_error
                if resp.status_code >= 500:
                    last_error = f"Upstream server error (HTTP {resp.status_code})."
                    if attempt < max_retries:
                        await asyncio.sleep(delay)
                        delay *= 2
                        continue
                    return ProviderStatus.UNAVAILABLE, None, last_error
                if resp.status_code >= 400:
                    return (
                        ProviderStatus.INVALID_RESPONSE,
                        None,
                        f"Upstream returned HTTP {resp.status_code}.",
                    )
                try:
                    data = resp.json()
                except ValueError:
                    return ProviderStatus.INVALID_RESPONSE, None, "Upstream returned invalid JSON."
                return ProviderStatus.CONNECTED, data, None
            except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as exc:
                last_error = f"Network error: {type(exc).__name__}"
                logger.warning("Upstream fetch attempt %d/%d failed for %s: %s", attempt, max_retries, url, last_error)
                if attempt < max_retries:
                    await asyncio.sleep(delay)
                    delay *= 2
                    continue
                return ProviderStatus.UNAVAILABLE, None, last_error
    return ProviderStatus.UNAVAILABLE, None, last_error


class WeatherProvider(ABC):
    provider_name: str

    @abstractmethod
    async def get_weather_bundle(self, latitude: float, longitude: float, forecast_days: int = 7) -> ProviderResult[dict[str, Any]]:
        """Fetch current + hourly + daily weather bundle."""

    @abstractmethod
    async def get_historical_weather(
        self, latitude: float, longitude: float, start_date: str, end_date: str
    ) -> ProviderResult[dict[str, Any]]:
        """Fetch historical weather series."""


class WarningProvider(ABC):
    provider_name: str

    @abstractmethod
    async def get_district_warnings(self, district_id: str | None = None) -> ProviderResult[list[dict[str, Any]]]:
        """Fetch official district warnings."""

    @abstractmethod
    async def get_district_nowcast(self, district_id: str | None = None) -> ProviderResult[list[dict[str, Any]]]:
        """Fetch official district nowcasts."""


class CycloneProvider(ABC):
    provider_name: str

    @abstractmethod
    async def get_cyclone_track(self) -> ProviderResult[list[dict[str, Any]]]:
        """Fetch official cyclone events and track points."""

    @abstractmethod
    async def get_cyclone_wind_warning(self) -> ProviderResult[dict[str, Any]]:
        """Fetch official cyclone wind warnings."""

    @abstractmethod
    async def get_cyclone_uncertainty_cone(self) -> ProviderResult[dict[str, Any]]:
        """Fetch official cyclone cone of uncertainty polygons."""


class RadarProvider(ABC):
    provider_name: str

    @abstractmethod
    async def get_radar_metadata(self) -> ProviderResult[dict[str, Any]]:
        """Fetch radar timeline metadata and frame tile paths."""
