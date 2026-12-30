"""Weather, radar, alert, and cyclone orchestration service with caching and DB persistence."""

import logging
import time
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.cache import shared_cache
from app.core.config import get_settings
from app.core.time_utils import ensure_utc, is_stale, to_ist_iso, utc_now
from app.models.weather import (
    CycloneEvent,
    CycloneTrackPoint,
    IngestionLog,
    Location,
    RadarFrame,
    UserPreference,
    WeatherAlert,
    WeatherForecast,
    WeatherSource,
)
from app.providers.imd.provider import IMD_SETUP_STEPS, IMDProvider
from app.providers.open_meteo.provider import OpenMeteoProvider, describe_wmo_code
from app.providers.rainviewer.provider import RainViewerProvider
from app.providers.validation import degrees_to_compass
from app.schemas.weather import (
    DataType,
    MetricReading,
    ProviderHealthResponse,
    ProviderStatus,
    QualityStatus,
    SourceMetadata,
)

logger = logging.getLogger(__name__)


def _round_coord(val: float) -> float:
    return round(float(val), 3)


def _update_source_status(
    db: Session,
    provider_name: str,
    status: ProviderStatus,
    message: str | None = None,
    success: bool = False,
) -> WeatherSource | None:
    src = db.query(WeatherSource).filter(WeatherSource.provider_name == provider_name).first()
    if not src:
        return None
    src.status = status.value
    src.status_message = message
    now = utc_now()
    if success:
        src.last_success_at = now
    elif status in (ProviderStatus.UNAVAILABLE, ProviderStatus.INVALID_RESPONSE, ProviderStatus.DELAYED):
        src.last_failure_at = now
    db.commit()
    return src


def _log_ingestion(
    db: Session,
    provider_name: str,
    job_name: str,
    status: str,
    records_processed: int = 0,
    records_rejected: int = 0,
    duration_ms: int | None = None,
    error_message: str | None = None,
) -> None:
    try:
        db.add(
            IngestionLog(
                provider_name=provider_name,
                job_name=job_name,
                status=status,
                records_processed=records_processed,
                records_rejected=records_rejected,
                duration_ms=duration_ms,
                error_message=error_message[:500] if error_message else None,
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def _get_or_create_location(
    db: Session, latitude: float, longitude: float, name: str | None = None
) -> Location:
    lat_r = round(latitude, 4)
    lon_r = round(longitude, 4)
    # Match nearest existing location within ~5km
    candidates = db.query(Location).all()
    best: Location | None = None
    best_dist = 999.0
    for c in candidates:
        d = ((c.latitude - lat_r) ** 2 + (c.longitude - lon_r) ** 2) ** 0.5
        if d < best_dist:
            best_dist = d
            best = c
    if best and best_dist <= 0.05:
        return best

    loc = Location(
        name=name or f"Point ({lat_r:.3f}, {lon_r:.3f})",
        country="Unknown",
        latitude=lat_r,
        longitude=lon_r,
        location_type="coordinate",
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc


def is_demo_mode(db: Session) -> bool:
    settings = get_settings()
    if settings.demo_mode:
        return True
    prefs = db.query(UserPreference).filter(UserPreference.profile_key == "default").first()
    return bool(prefs and prefs.demo_mode)


class WeatherService:
    """High-level coordinator keeping upstream calls cached, validated, and persisted."""

    def __init__(self):
        self.settings = get_settings()
        self.open_meteo = OpenMeteoProvider()
        self.imd = IMDProvider()
        self.rainviewer = RainViewerProvider()

    async def get_weather_bundle(
        self, db: Session, latitude: float, longitude: float, location_name: str | None = None, force_refresh: bool = False
    ) -> dict[str, Any]:
        cache_key = f"om_bundle:{_round_coord(latitude)}:{_round_coord(longitude)}"
        if not force_refresh:
            cached = shared_cache.get(cache_key)
            if cached:
                return cached

        t0 = time.monotonic()
        res = await self.open_meteo.get_weather_bundle(latitude, longitude, forecast_days=7)
        duration_ms = int((time.monotonic() - t0) * 1000)

        if res.status == ProviderStatus.CONNECTED and res.data:
            _update_source_status(
                db,
                "open_meteo",
                ProviderStatus.CONNECTED,
                "Forecast data retrieved successfully from Open-Meteo.",
                success=True,
            )
            loc = _get_or_create_location(db, latitude, longitude, name=location_name)
            src = db.query(WeatherSource).filter(WeatherSource.provider_name == "open_meteo").first()
            if src:
                self._persist_forecasts(db, loc, src, res.data)
            _log_ingestion(
                db,
                "open_meteo",
                "fetch_weather_bundle",
                "SUCCESS",
                records_processed=len(res.data.get("hourly", [])) + len(res.data.get("daily", [])),
                records_rejected=len(res.errors),
                duration_ms=duration_ms,
            )
            shared_cache.set(cache_key, res.data, self.settings.weather_cache_ttl)
            return res.data

        # Upstream failed — record status and fall back to latest cached DB records if any
        _update_source_status(
            db,
            "open_meteo",
            res.status,
            res.message or "Failed to fetch forecast data.",
            success=False,
        )
        _log_ingestion(
            db,
            "open_meteo",
            "fetch_weather_bundle",
            "FAILED",
            duration_ms=duration_ms,
            error_message=res.message,
        )
        fallback = self._load_bundle_from_db(db, latitude, longitude)
        if fallback:
            fallback["is_stale"] = True
            fallback["stale_message"] = (
                f"Upstream unavailable ({res.message}). Showing last stored data — Data may be outdated."
            )
            return fallback

        return {
            "unavailable": True,
            "error": res.message or "Weather provider currently unavailable.",
            "latitude": latitude,
            "longitude": longitude,
            "current": {},
            "hourly": [],
            "daily": [],
            "fetched_at": None,
        }

    def _persist_forecasts(self, db: Session, loc: Location, src: WeatherSource, bundle: dict[str, Any]) -> None:
        now = utc_now()
        try:
            # Persist up to next 72 hourly points for fast DB fallback & analytics
            for h in bundle.get("hourly", [])[:96]:
                ts_str = h.get("timestamp")
                if not ts_str:
                    continue
                try:
                    dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=UTC)
                except ValueError:
                    continue
                existing = (
                    db.query(WeatherForecast)
                    .filter(
                        WeatherForecast.location_id == loc.id,
                        WeatherForecast.source_id == src.id,
                        WeatherForecast.forecast_for == dt,
                        WeatherForecast.horizon_type == "hourly",
                    )
                    .first()
                )
                if existing:
                    existing.generated_at = now
                    existing.temperature = h.get("temperature")
                    existing.humidity = h.get("humidity")
                    existing.precipitation = h.get("precipitation")
                    existing.precipitation_probability = h.get("precipitation_probability")
                    existing.wind_speed = h.get("wind_speed")
                    existing.wind_direction = h.get("wind_direction")
                    existing.wind_gust = h.get("wind_gust")
                    existing.pressure = h.get("pressure")
                    existing.cloud_cover = h.get("cloud_cover")
                    existing.uv_index = h.get("uv_index")
                    existing.solar_radiation = h.get("solar_radiation")
                    existing.weather_code = h.get("weather_code")
                else:
                    db.add(
                        WeatherForecast(
                            location_id=loc.id,
                            source_id=src.id,
                            generated_at=now,
                            forecast_for=dt,
                            horizon_type="hourly",
                            temperature=h.get("temperature"),
                            humidity=h.get("humidity"),
                            precipitation=h.get("precipitation"),
                            precipitation_probability=h.get("precipitation_probability"),
                            wind_speed=h.get("wind_speed"),
                            wind_direction=h.get("wind_direction"),
                            wind_gust=h.get("wind_gust"),
                            pressure=h.get("pressure"),
                            cloud_cover=h.get("cloud_cover"),
                            uv_index=h.get("uv_index"),
                            solar_radiation=h.get("solar_radiation"),
                            weather_code=h.get("weather_code"),
                        )
                    )
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("Forecast persistence skipped due to DB error: %s", exc)

    def _load_bundle_from_db(self, db: Session, latitude: float, longitude: float) -> dict[str, Any] | None:
        loc = _get_or_create_location(db, latitude, longitude)
        rows = (
            db.query(WeatherForecast)
            .filter(WeatherForecast.location_id == loc.id, WeatherForecast.horizon_type == "hourly")
            .order_by(WeatherForecast.forecast_for.asc())
            .all()
        )
        if not rows:
            return None
        latest_gen = max(r.generated_at for r in rows)
        now = utc_now()
        closest = min(rows, key=lambda r: abs((ensure_utc(r.forecast_for) - now).total_seconds()))
        hourly = [
            {
                "timestamp": ensure_utc(r.forecast_for).isoformat(),
                "temperature": r.temperature,
                "humidity": r.humidity,
                "precipitation_probability": r.precipitation_probability,
                "precipitation": r.precipitation,
                "cloud_cover": r.cloud_cover,
                "wind_speed": r.wind_speed,
                "wind_direction": r.wind_direction,
                "wind_compass": degrees_to_compass(r.wind_direction),
                "wind_gust": r.wind_gust,
                "uv_index": r.uv_index,
                "solar_radiation": r.solar_radiation,
                "pressure": r.pressure,
                "weather_code": r.weather_code,
            }
            for r in rows
        ]
        return {
            "latitude": loc.latitude,
            "longitude": loc.longitude,
            "current": {
                "time": ensure_utc(closest.forecast_for).isoformat(),
                "temperature": closest.temperature,
                "humidity": closest.humidity,
                "pressure": closest.pressure,
                "wind_speed": closest.wind_speed,
                "wind_direction": closest.wind_direction,
                "wind_compass": degrees_to_compass(closest.wind_direction),
                "wind_gust": closest.wind_gust,
                "precipitation": closest.precipitation,
                "cloud_cover": closest.cloud_cover,
                "weather_code": closest.weather_code,
                "weather_description": describe_wmo_code(closest.weather_code),
            },
            "hourly": hourly,
            "daily": [],
            "rainfall_last_24h_mm": None,
            "fetched_at": ensure_utc(latest_gen).isoformat(),
            "from_db_cache": True,
        }

    def build_current_response(
        self, db: Session, loc: Location, bundle: dict[str, Any]
    ) -> dict[str, Any]:
        demo = is_demo_mode(db)
        fetched_raw = bundle.get("fetched_at")
        fetched_dt = None
        if fetched_raw:
            try:
                fetched_dt = datetime.fromisoformat(str(fetched_raw).replace("Z", "+00:00"))
            except ValueError:
                fetched_dt = None
        stale = bool(bundle.get("is_stale")) or is_stale(fetched_dt, self.settings.stale_weather_minutes)
        curr = bundle.get("current") or {}
        daily = bundle.get("daily") or []
        today_daily = daily[1] if len(daily) > 1 else (daily[0] if daily else {})
        # Pick current hour UV / solar radiation / visibility from hourly array
        hourly = bundle.get("hourly") or []
        now = utc_now()
        current_hour = None
        best_diff = 9e9
        for h in hourly:
            ts_str = h.get("timestamp")
            if not ts_str:
                continue
            try:
                ht = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if ht.tzinfo is None:
                    ht = ht.replace(tzinfo=UTC)
                diff = abs((ht - now).total_seconds())
                if diff < best_diff:
                    best_diff = diff
                    current_hour = h
            except ValueError:
                continue

        uv_val = current_hour.get("uv_index") if current_hour else None
        solar_val = current_hour.get("solar_radiation") if current_hour else None
        vis_m = current_hour.get("visibility") if current_hour else None
        vis_km = round(vis_m / 1000.0, 1) if isinstance(vis_m, (int, float)) else None

        source_name = "open_meteo"
        data_type = DataType.FORECAST  # Model-estimated current conditions — NOT station sensor!
        updated_at = fetched_dt

        def _m(val, unit, note=None):
            return MetricReading(
                value=val,
                unit=unit,
                data_type=data_type,
                source_name=source_name,
                availability="available" if val is not None else "unavailable",
                updated_at=updated_at,
                note=note or "Model-estimated current condition (Open-Meteo NWP)",
            )

        metrics = {
            "temperature": _m(curr.get("temperature"), "°C"),
            "feels_like": _m(curr.get("feels_like"), "°C"),
            "temp_min": _m(today_daily.get("temperature_min"), "°C", "Daily forecast minimum"),
            "temp_max": _m(today_daily.get("temperature_max"), "°C", "Daily forecast maximum"),
            "humidity": _m(curr.get("humidity"), "%"),
            "wind_speed": _m(curr.get("wind_speed"), "km/h"),
            "wind_direction": _m(
                curr.get("wind_direction"),
                "°",
                f"Direction FROM which wind blows ({curr.get('wind_compass') or 'N/A'})",
            ),
            "wind_gust": _m(curr.get("wind_gust"), "km/h"),
            "pressure": _m(curr.get("pressure"), "hPa", "Mean sea-level pressure"),
            "cloud_cover": _m(curr.get("cloud_cover"), "%"),
            "precipitation": _m(curr.get("precipitation"), "mm"),
            "rainfall_24h": _m(
                bundle.get("rainfall_last_24h_mm"),
                "mm",
                "Sum of past 24h model precipitation (not rain-gauge observation)",
            ),
            "uv_index": _m(uv_val, "UV"),
            "solar_radiation": _m(solar_val, "W/m²"),
            "visibility": _m(vis_km, "km"),
        }

        obs_status = (
            "IMD API credentials configured — awaiting station observation polling."
            if self.settings.imd_configured
            else "No authorized physical station observation available (IMD API credentials not configured)."
        )

        unavailable = bool(bundle.get("unavailable"))
        stale_msg = bundle.get("stale_message")
        if unavailable:
            stale_msg = bundle.get("error") or "Weather provider currently unavailable."
        elif stale and not stale_msg:
            stale_msg = "Data may be outdated."

        return {
            "location": {
                "id": loc.id,
                "name": loc.name,
                "state": loc.state,
                "district": loc.district,
                "country": loc.country,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "location_type": loc.location_type,
                "imd_station_id": loc.imd_station_id,
            },
            "observation": None,
            "observation_status": obs_status,
            "forecast_current": {
                **curr,
                "uv_index": uv_val,
                "solar_radiation": solar_val,
                "visibility_km": vis_km,
            },
            "metrics": metrics,
            "weather_description": curr.get("weather_description"),
            "weather_code": curr.get("weather_code"),
            "sunrise": today_daily.get("sunrise"),
            "sunset": today_daily.get("sunset"),
            "daylight_duration_seconds": today_daily.get("daylight_duration_seconds"),
            "rainfall_last_24h_mm": bundle.get("rainfall_last_24h_mm"),
            "rainfall_24h_data_type": DataType.FORECAST if bundle.get("rainfall_last_24h_mm") is not None else None,
            "source": SourceMetadata(
                source_name=source_name,
                source_type=data_type,
                source_url="https://open-meteo.com/en/docs",
                attribution=self.open_meteo.attribution,
                fetched_at=fetched_dt,
                observed_at=None,
                quality_status=QualityStatus.UNAVAILABLE if unavailable else (QualityStatus.STALE if stale else QualityStatus.VALID),
                is_stale=stale or unavailable,
                stale_message=stale_msg,
                raw_source_reference="/v1/forecast",
            ),
            "data_type": data_type,
            "demo_mode": demo,
            "demo_banner": "DEMO MODE active — verify source timestamps before interpreting data." if demo else None,
        }

    async def get_radar(self, db: Session, force_refresh: bool = False) -> dict[str, Any]:
        cache_key = "rainviewer_radar"
        if not force_refresh:
            cached = shared_cache.get(cache_key)
            if cached:
                return cached

        t0 = time.monotonic()
        res = await self.rainviewer.get_radar_metadata()
        duration_ms = int((time.monotonic() - t0) * 1000)

        if res.status == ProviderStatus.CONNECTED and res.data:
            _update_source_status(
                db, "rainviewer", ProviderStatus.CONNECTED, "Radar metadata retrieved.", success=True
            )
            frames = res.data["frames"]
            # Persist radar frames idempotently
            try:
                for f in frames:
                    exists = (
                        db.query(RadarFrame)
                        .filter(
                            RadarFrame.provider == "rainviewer",
                            RadarFrame.frame_timestamp == f["frame_timestamp"],
                            RadarFrame.frame_type == f["frame_type"],
                        )
                        .first()
                    )
                    if not exists:
                        db.add(
                            RadarFrame(
                                provider="rainviewer",
                                frame_timestamp=f["frame_timestamp"],
                                tile_path=f["tile_path"],
                                tile_url_template=f["tile_url_template"],
                                frame_type=f["frame_type"],
                                fetched_at=res.data["fetched_at"],
                            )
                        )
                db.commit()
            except Exception:
                db.rollback()

            _log_ingestion(
                db, "rainviewer", "fetch_radar_metadata", "SUCCESS", records_processed=len(frames), duration_ms=duration_ms
            )
            payload = {
                "available": True,
                "message": None,
                "provider": "rainviewer",
                "host": res.data["host"],
                "max_zoom": res.data["max_zoom"],
                "color_scheme": res.data["color_scheme"],
                "nowcast_supported": res.data["nowcast_supported"],
                "fetched_at": res.data["fetched_at"],
                "is_stale": False,
                "attribution": self.rainviewer.attribution,
                "frames": frames,
            }
            shared_cache.set(cache_key, payload, self.settings.radar_cache_ttl)
            return payload

        _update_source_status(
            db, "rainviewer", res.status, res.message or "Radar data currently unavailable.", success=False
        )
        _log_ingestion(
            db, "rainviewer", "fetch_radar_metadata", "FAILED", duration_ms=duration_ms, error_message=res.message
        )
        return {
            "available": False,
            "message": "Radar data currently unavailable.",
            "provider": "rainviewer",
            "host": None,
            "max_zoom": 7,
            "color_scheme": "Universal Blue (ID 2)",
            "nowcast_supported": False,
            "fetched_at": None,
            "is_stale": True,
            "attribution": self.rainviewer.attribution,
            "frames": [],
        }

    async def refresh_alerts(self, db: Session) -> tuple[ProviderStatus, str | None, int]:
        res = await self.imd.get_district_warnings()
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            _update_source_status(db, "imd", res.status, res.message, success=False)
            return res.status, res.message, 0

        _update_source_status(db, "imd", ProviderStatus.CONNECTED, "IMD warnings updated.", success=True)
        src = db.query(WeatherSource).filter(WeatherSource.provider_name == "imd").first()
        count = 0
        if src:
            for item in res.data:
                existing = (
                    db.query(WeatherAlert)
                    .filter(
                        WeatherAlert.source_id == src.id,
                        WeatherAlert.external_alert_id == item["external_alert_id"],
                    )
                    .first()
                )
                if existing:
                    existing.title = item["title"]
                    existing.description = item["description"]
                    existing.severity = item["severity"]
                    existing.valid_until = item.get("valid_until")
                    existing.geometry_geojson = item.get("geometry_geojson")
                    existing.fetched_at = utc_now()
                else:
                    db.add(
                        WeatherAlert(
                            source_id=src.id,
                            external_alert_id=item["external_alert_id"],
                            title=item["title"],
                            warning_category=item.get("warning_category"),
                            description=item["description"],
                            severity=item["severity"],
                            district=item.get("district"),
                            state=item.get("state"),
                            issued_at=item.get("issued_at"),
                            valid_from=item.get("valid_from"),
                            valid_until=item.get("valid_until"),
                            geometry_geojson=item.get("geometry_geojson"),
                            official_source_url=item.get("official_source_url"),
                            status="active",
                            fetched_at=utc_now(),
                        )
                    )
                count += 1
            db.commit()
        return ProviderStatus.CONNECTED, None, count

    async def refresh_cyclones(self, db: Session) -> tuple[ProviderStatus, str | None, int]:
        res = await self.imd.get_cyclone_track()
        if res.status != ProviderStatus.CONNECTED or res.data is None:
            return res.status, res.message, 0
        # Persist official cyclone track points only when IMD supplies structured data
        src = db.query(WeatherSource).filter(WeatherSource.provider_name == "imd").first()
        count = 0
        if src:
            for ev in res.data:
                ext_id = str(ev.get("id") or ev.get("storm_id") or ev.get("storm_name"))
                event = (
                    db.query(CycloneEvent)
                    .filter(CycloneEvent.source_id == src.id, CycloneEvent.external_event_id == ext_id)
                    .first()
                )
                if not event:
                    event = CycloneEvent(
                        source_id=src.id,
                        external_event_id=ext_id,
                        storm_name=ev.get("storm_name") or ev.get("Name") or ext_id,
                        classification=ev.get("classification") or ev.get("category"),
                        movement_direction=ev.get("movement_direction"),
                        affected_regions=ev.get("affected_regions"),
                        bulletin_summary=ev.get("bulletin_summary"),
                        source_bulletin_url="https://rsmcnewdelhi.imd.gov.in/",
                        status="active",
                        last_updated_at=utc_now(),
                    )
                    db.add(event)
                    db.flush()
                count += 1
                # Track points parsed if supplied
                for pt in ev.get("track_points") or []:
                    if not isinstance(pt, dict) or pt.get("lat") is None or pt.get("lon") is None:
                        continue
                    ts_val = pt.get("timestamp")
                    try:
                        ts = datetime.fromisoformat(str(ts_val).replace("Z", "+00:00")) if ts_val else utc_now()
                    except ValueError:
                        ts = utc_now()
                    db.add(
                        CycloneTrackPoint(
                            cyclone_id=event.id,
                            point_type="OFFICIAL_FORECAST" if str(pt.get("type", "")).upper().startswith("FORECAST") else "OBSERVED",
                            latitude=float(pt["lat"]),
                            longitude=float(pt["lon"]),
                            timestamp=ts,
                            wind_speed=float(pt["wind_speed"]) if pt.get("wind_speed") is not None else None,
                            category=pt.get("category"),
                        )
                    )
            db.commit()
        return ProviderStatus.CONNECTED, None, count

    def get_provider_health(self, db: Session) -> list[ProviderHealthResponse]:
        sources = db.query(WeatherSource).order_by(WeatherSource.id.asc()).all()
        items: list[ProviderHealthResponse] = []
        for s in sources:
            try:
                status_enum = ProviderStatus(s.status)
            except ValueError:
                status_enum = ProviderStatus.UNAVAILABLE
            if s.provider_name == "imd" and not self.settings.imd_configured:
                status_enum = ProviderStatus.AUTH_REQUIRED
            stale = False
            if s.provider_name == "open_meteo" and s.last_success_at:
                stale = is_stale(s.last_success_at, self.settings.stale_weather_minutes)
            elif s.provider_name == "rainviewer" and s.last_success_at:
                stale = is_stale(s.last_success_at, self.settings.stale_radar_minutes)

            items.append(
                ProviderHealthResponse(
                    provider_name=s.provider_name,
                    display_name=s.display_name,
                    source_type=s.source_type,
                    status=status_enum,
                    status_message=s.status_message,
                    source_url=s.source_url,
                    attribution=s.attribution,
                    license_note=s.license_note,
                    last_success_at=s.last_success_at,
                    last_failure_at=s.last_failure_at,
                    is_stale=stale,
                    setup_required=(s.provider_name == "imd" and not self.settings.imd_configured),
                    setup_steps=IMD_SETUP_STEPS if s.provider_name == "imd" else [],
                )
            )
        return items

    def get_wind_samples_metadata(self, db: Session) -> list[dict[str, Any]]:
        """Return multi-point wind snapshots stored in DB for honest vector visualization."""
        locs = db.query(Location).filter(Location.country == "India").all()
        out: list[dict[str, Any]] = []
        now = utc_now()
        window_start = now - timedelta(hours=3)
        window_end = now + timedelta(hours=3)
        for loc in locs:
            row = (
                db.query(WeatherForecast)
                .filter(
                    WeatherForecast.location_id == loc.id,
                    WeatherForecast.horizon_type == "hourly",
                    WeatherForecast.forecast_for >= window_start,
                    WeatherForecast.forecast_for <= window_end,
                    WeatherForecast.wind_speed.isnot(None),
                )
                .order_by(WeatherForecast.forecast_for.asc())
                .first()
            )
            if not row:
                continue
            out.append({
                "location_id": loc.id,
                "name": loc.name,
                "state": loc.state,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "wind_speed_kmh": row.wind_speed,
                "wind_direction_from_deg": row.wind_direction,
                "wind_compass": degrees_to_compass(row.wind_direction),
                "wind_gust_kmh": row.wind_gust,
                "timestamp": ensure_utc(row.forecast_for).isoformat(),
                "timestamp_ist": to_ist_iso(row.forecast_for),
                "data_type": DataType.FORECAST.value,
                "source": "open_meteo",
                "convention": "FROM (meteorological convention)",
            })
        return out


weather_service = WeatherService()
