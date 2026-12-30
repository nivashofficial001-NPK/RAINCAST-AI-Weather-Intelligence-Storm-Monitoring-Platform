"""RainViewer public radar metadata adapter.

Verified current public API rules (https://www.rainviewer.com/api.html):
- Endpoint: https://api.rainviewer.com/public/weather-maps.json
- Provides past radar frames (radar.past, typically ~2 hours in 10-min intervals).
- Nowcast/future radar and Satellite IR discontinued on free public API.
- Tile URL format: {host}{path}/{size}/{z}/{x}/{y}/2/1_1.png (Universal Blue ID 2 only).
- Max zoom level: z <= 7. Rate limit: 100 req/min/IP.
"""

from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.core.time_utils import to_ist_iso, utc_now
from app.providers.base import ProviderResult, RadarProvider, fetch_json_with_retry
from app.schemas.weather import ProviderStatus


class RainViewerProvider(RadarProvider):
    provider_name = "rainviewer"
    attribution = "Weather data by RainViewer"
    max_zoom = 7
    color_id = 2  # Universal Blue (only color scheme permitted on free public API)
    tile_size = 256
    tile_options = "1_1"  # smooth + snow

    def __init__(self):
        self.settings = get_settings()

    async def get_radar_metadata(self) -> ProviderResult[dict[str, Any]]:
        status, raw, error = await fetch_json_with_retry(
            self.settings.rainviewer_metadata_url,
            timeout=10.0,
            max_retries=2,
        )
        fetched_at = utc_now()
        if status != ProviderStatus.CONNECTED or not isinstance(raw, dict):
            return ProviderResult(
                status=status,
                data=None,
                message=error or "Radar data currently unavailable.",
                fetched_at=fetched_at,
                source_url=self.settings.rainviewer_metadata_url,
            )

        host = str(raw.get("host") or "").rstrip("/")
        radar = raw.get("radar") or {}
        past_frames = radar.get("past") or []
        nowcast_frames = radar.get("nowcast") or []

        if not host or (not past_frames and not nowcast_frames):
            return ProviderResult(
                status=ProviderStatus.INVALID_RESPONSE,
                data=None,
                message="Radar data currently unavailable.",
                fetched_at=fetched_at,
                source_url=self.settings.rainviewer_metadata_url,
            )

        frames: list[dict[str, Any]] = []
        for entry in past_frames:
            if not isinstance(entry, dict) or not entry.get("path") or not entry.get("time"):
                continue
            ts = int(entry["time"])
            path = str(entry["path"])
            dt = datetime.fromtimestamp(ts, tz=UTC)
            tile_url = f"{host}{path}/{self.tile_size}/{{z}}/{{x}}/{{y}}/{self.color_id}/{self.tile_options}.png"
            frames.append({
                "frame_timestamp": dt,
                "frame_timestamp_ist": to_ist_iso(dt),
                "unix_time": ts,
                "tile_path": path,
                "tile_url_template": tile_url,
                "frame_type": "past",
            })

        # Include nowcast frames ONLY if the provider actually returns them
        for entry in nowcast_frames:
            if not isinstance(entry, dict) or not entry.get("path") or not entry.get("time"):
                continue
            ts = int(entry["time"])
            path = str(entry["path"])
            dt = datetime.fromtimestamp(ts, tz=UTC)
            tile_url = f"{host}{path}/{self.tile_size}/{{z}}/{{x}}/{{y}}/{self.color_id}/{self.tile_options}.png"
            frames.append({
                "frame_timestamp": dt,
                "frame_timestamp_ist": to_ist_iso(dt),
                "unix_time": ts,
                "tile_path": path,
                "tile_url_template": tile_url,
                "frame_type": "nowcast",
            })

        frames.sort(key=lambda f: f["unix_time"])
        return ProviderResult(
            status=ProviderStatus.CONNECTED,
            data={
                "host": host,
                "max_zoom": self.max_zoom,
                "color_scheme": "Universal Blue (ID 2)",
                "nowcast_supported": bool(nowcast_frames),
                "frames": frames,
                "fetched_at": fetched_at,
            },
            fetched_at=fetched_at,
            source_url=self.settings.rainviewer_metadata_url,
        )
