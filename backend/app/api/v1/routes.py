"""Versioned REST API routes (/api/v1) for RAINCAST."""

import math
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.events import broadcaster
from app.core.time_utils import ensure_utc, to_ist_iso, utc_now
from app.database.seed import OFFICIAL_BULLETIN_DIRECTORY
from app.database.session import check_database_health, get_db
from app.ml.anomaly import detect_anomalies_in_series, persist_anomalies
from app.ml.inference import predict_rainfall, sync_registered_models
from app.models.weather import (
    AnomalyEvent,
    CycloneEvent,
    Location,
    MLModel,
    MLPrediction,
    UserPreference,
    WeatherAlert,
    WeatherSource,
)
from app.providers.open_meteo.provider import OpenMeteoProvider
from app.schemas.weather import (
    ActiveStormsResponse,
    AlertListResponse,
    AlertResponse,
    AnomalyResponse,
    CycloneResponse,
    CycloneTrackPointResponse,
    DataType,
    LocationResponse,
    MLModelSummary,
    ProviderStatus,
    QualityStatus,
    RadarResponse,
    RainfallPredictRequest,
    RainfallPredictResponse,
    SourceMetadata,
    UserPreferenceUpdate,
)
from app.services.weather_service import _get_or_create_location, weather_service

router = APIRouter()
open_meteo_client = OpenMeteoProvider()


def _resolve_location(
    db: Session,
    lat: float | None,
    lon: float | None,
    location_id: int | None = None,
    name: str | None = None,
) -> Location:
    settings = get_settings()
    if location_id is not None:
        loc = db.query(Location).filter(Location.id == location_id).first()
        if not loc:
            raise HTTPException(status_code=404, detail="Location not found.")
        return loc
    if lat is not None and lon is not None:
        return _get_or_create_location(db, lat, lon, name=name)
    default_loc = db.query(Location).filter(Location.name == settings.default_location_name).first()
    if default_loc:
        return default_loc
    return _get_or_create_location(db, settings.default_latitude, settings.default_longitude, name=settings.default_location_name)


# ==============================================================================
# HEALTH & LIVE SSE EVENTS
# ==============================================================================

@router.get("/health", tags=["Health"])
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "timezone": settings.app_timezone,
        "timestamp_utc": utc_now().isoformat(),
        "timestamp_ist": to_ist_iso(utc_now()),
    }


@router.get("/health/database", tags=["Health"])
def health_database():
    return check_database_health()


@router.get("/health/providers", tags=["Health"])
def health_providers(db: Session = Depends(get_db)):
    return {
        "providers": weather_service.get_provider_health(db),
        "checked_at": utc_now().isoformat(),
    }


@router.get("/events", tags=["Health"])
async def sse_events():
    return StreamingResponse(
        broadcaster.stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ==============================================================================
# LOCATIONS & GEOCODING
# ==============================================================================

@router.get("/locations", response_model=list[LocationResponse], tags=["Locations"])
def list_locations(db: Session = Depends(get_db)):
    rows = db.query(Location).filter(Location.country == "India").order_by(Location.name.asc()).all()
    return [
        LocationResponse(
            id=r.id,
            name=r.name,
            state=r.state,
            district=r.district,
            country=r.country,
            latitude=r.latitude,
            longitude=r.longitude,
            location_type=r.location_type,
            imd_station_id=r.imd_station_id,
        )
        for r in rows
    ]


@router.get("/locations/search", tags=["Locations"])
async def search_locations(q: str = Query(..., min_length=2, max_length=120), db: Session = Depends(get_db)):
    # Always include matching local Indian reference cities first
    local_matches = (
        db.query(Location)
        .filter(Location.name.ilike(f"%{q}%"))
        .limit(8)
        .all()
    )
    results = [
        {
            "name": r.name,
            "state": r.state,
            "district": r.district,
            "country": r.country,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "source": "raincast_reference",
        }
        for r in local_matches
    ]
    seen = {(r["name"].lower(), (r["state"] or "").lower()) for r in results}

    geo = await open_meteo_client.search_locations(q, count=10)
    if geo.status == ProviderStatus.CONNECTED and geo.data:
        for item in geo.data:
            key = ((item.get("name") or "").lower(), (item.get("state") or "").lower())
            if key not in seen:
                results.append({**item, "source": "open_meteo_geocoding"})
                seen.add(key)

    return {
        "query": q,
        "provider_status": geo.status.value,
        "results": results[:12],
        "attribution": "Geocoding by Open-Meteo.com (CC BY 4.0)",
    }


# ==============================================================================
# WEATHER (CURRENT, HOURLY, DAILY, HISTORY, POINT LOOKUP)
# ==============================================================================

@router.get("/weather/current", tags=["Weather"])
async def get_current_weather(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location_id: int | None = Query(default=None),
    name: str | None = Query(default=None),
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, location_id, name)
    bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name, force_refresh=refresh)
    return weather_service.build_current_response(db, loc, bundle)


@router.get("/weather/location", tags=["Weather"])
async def get_weather_by_point(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    name: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, name=name)
    bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name)
    return weather_service.build_current_response(db, loc, bundle)


@router.get("/weather/forecast/hourly", tags=["Weather"])
async def get_hourly_forecast(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location_id: int | None = Query(default=None),
    hours: int = Query(default=48, ge=6, le=168),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, location_id)
    bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name)
    raw_items = bundle.get("hourly") or []
    now = utc_now() - timedelta(hours=1)
    future = []
    for h in raw_items:
        ts_str = h.get("timestamp")
        if not ts_str:
            continue
        try:
            dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            if dt >= now:
                future.append({**h, "timestamp": dt.isoformat(), "timestamp_ist": to_ist_iso(dt)})
        except ValueError:
            continue

    fetched_dt = None
    if bundle.get("fetched_at"):
        try:
            fetched_dt = datetime.fromisoformat(str(bundle["fetched_at"]).replace("Z", "+00:00"))
        except ValueError:
            fetched_dt = None

    return {
        "location": {"id": loc.id, "name": loc.name, "state": loc.state, "latitude": loc.latitude, "longitude": loc.longitude},
        "data_type": DataType.FORECAST.value,
        "source": SourceMetadata(
            source_name="open_meteo",
            source_type=DataType.FORECAST,
            source_url="https://open-meteo.com/en/docs",
            attribution=open_meteo_client.attribution,
            fetched_at=fetched_dt,
            quality_status=QualityStatus.UNAVAILABLE if bundle.get("unavailable") else (QualityStatus.STALE if bundle.get("is_stale") else QualityStatus.VALID),
            is_stale=bool(bundle.get("is_stale") or bundle.get("unavailable")),
            stale_message=bundle.get("stale_message") or bundle.get("error"),
        ),
        "units": {
            "temperature": "°C",
            "precipitation": "mm",
            "precipitation_probability": "%",
            "wind_speed": "km/h",
            "wind_direction": "° (FROM)",
            "pressure": "hPa",
            "solar_radiation": "W/m²",
        },
        "items": future[:hours],
    }


@router.get("/weather/forecast/daily", tags=["Weather"])
async def get_daily_forecast(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, location_id)
    bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name)
    fetched_dt = None
    if bundle.get("fetched_at"):
        try:
            fetched_dt = datetime.fromisoformat(str(bundle["fetched_at"]).replace("Z", "+00:00"))
        except ValueError:
            fetched_dt = None
    return {
        "location": {"id": loc.id, "name": loc.name, "state": loc.state, "latitude": loc.latitude, "longitude": loc.longitude},
        "data_type": DataType.FORECAST.value,
        "source": SourceMetadata(
            source_name="open_meteo",
            source_type=DataType.FORECAST,
            source_url="https://open-meteo.com/en/docs",
            attribution=open_meteo_client.attribution,
            fetched_at=fetched_dt,
            quality_status=QualityStatus.UNAVAILABLE if bundle.get("unavailable") else (QualityStatus.STALE if bundle.get("is_stale") else QualityStatus.VALID),
            is_stale=bool(bundle.get("is_stale") or bundle.get("unavailable")),
            stale_message=bundle.get("stale_message") or bundle.get("error"),
        ),
        "units": {"temperature": "°C", "precipitation": "mm", "wind_speed": "km/h"},
        "items": bundle.get("daily") or [],
    }


@router.get("/weather/history", tags=["Weather"])
async def get_weather_history(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location_id: int | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, location_id)
    today = utc_now().date()
    end_d = end_date or (today - timedelta(days=5)).isoformat()
    start_d = start_date or (today - timedelta(days=365)).isoformat()
    res = await open_meteo_client.get_historical_weather(loc.latitude, loc.longitude, start_d, end_d)
    if res.status != ProviderStatus.CONNECTED or not res.data:
        return {
            "location": {"id": loc.id, "name": loc.name, "state": loc.state, "latitude": loc.latitude, "longitude": loc.longitude},
            "data_type": DataType.FORECAST.value,
            "dataset_note": "Historical archive temporarily unavailable.",
            "start_date": start_d,
            "end_date": end_d,
            "missing_days_count": 0,
            "total_days": 0,
            "source": SourceMetadata(
                source_name="open_meteo_archive",
                source_type=DataType.FORECAST,
                source_url="https://open-meteo.com/en/docs/historical-weather-api",
                attribution=open_meteo_client.attribution,
                fetched_at=res.fetched_at,
                quality_status=QualityStatus.UNAVAILABLE,
                is_stale=True,
                stale_message=res.message or "Historical archive unavailable.",
            ),
            "items": [],
        }

    return {
        "location": {"id": loc.id, "name": loc.name, "state": loc.state, "latitude": loc.latitude, "longitude": loc.longitude},
        "data_type": DataType.FORECAST.value,
        "dataset_note": (
            "ERA5/ERA5-Land reanalysis daily archive via Open-Meteo (CC BY 4.0). "
            "Gridded reanalysis — not a direct rain-gauge station record."
        ),
        "start_date": start_d,
        "end_date": end_d,
        "missing_days_count": res.data["missing_days_count"],
        "total_days": res.data["total_days"],
        "source": SourceMetadata(
            source_name="open_meteo_archive",
            source_type=DataType.FORECAST,
            source_url="https://open-meteo.com/en/docs/historical-weather-api",
            attribution=open_meteo_client.attribution,
            fetched_at=res.fetched_at,
            quality_status=QualityStatus.VALID,
        ),
        "items": res.data["items"],
    }


# ==============================================================================
# MAP, RADAR, WIND SAMPLES, WARNING POLYGONS
# ==============================================================================

@router.get("/map/weather-layers", tags=["Map"])
def get_map_weather_layers(db: Session = Depends(get_db)):
    settings = get_settings()
    return {
        "layers": [
            {"id": "base", "name": "Base Map", "available": True, "source": "CARTO Dark Matter / OpenStreetMap"},
            {"id": "radar", "name": "Precipitation Radar", "available": True, "source": "RainViewer (past frames, z<=7)"},
            {"id": "temperature", "name": "Temperature Points", "available": True, "source": "Open-Meteo (model points)"},
            {"id": "wind_direction", "name": "Wind Direction", "available": True, "source": "Open-Meteo (FROM convention)"},
            {"id": "wind_speed", "name": "Wind Speed", "available": True, "source": "Open-Meteo (model points)"},
            {"id": "cloud_cover", "name": "Cloud Coverage", "available": True, "source": "Open-Meteo (model points)"},
            {"id": "humidity", "name": "Humidity", "available": True, "source": "Open-Meteo (model points)"},
            {"id": "pressure", "name": "Pressure (MSLP)", "available": True, "source": "Open-Meteo (model points)"},
            {"id": "storm_track", "name": "Cyclone / Storm Track", "available": settings.imd_configured, "source": "IMD Official API"},
            {"id": "warning_polygons", "name": "Official Warning Polygons", "available": settings.imd_configured, "source": "IMD Official API"},
            {"id": "lightning", "name": "Lightning Feed", "available": False, "source": "Requires authorized IMD API access"},
        ],
        "default_center": {"latitude": settings.default_latitude, "longitude": settings.default_longitude, "zoom": 8},
    }


@router.get("/map/rain-radar", response_model=RadarResponse, tags=["Map"])
async def get_rain_radar(refresh: bool = Query(default=False), db: Session = Depends(get_db)):
    return await weather_service.get_radar(db, force_refresh=refresh)


@router.get("/map/wind-data", tags=["Map"])
async def get_map_wind_data(db: Session = Depends(get_db)):
    samples = weather_service.get_wind_samples_metadata(db)
    return {
        "convention": "FROM (meteorological convention: degrees clockwise from North from which the wind blows)",
        "data_type": DataType.FORECAST.value,
        "note": (
            "Station-level multi-city forecast samples across India (Open-Meteo). "
            "Not a dense gridded atmospheric wind field; particles/arrows reflect actual point samples only."
        ),
        "samples": samples,
    }


@router.get("/map/warning-polygons", tags=["Map"])
def get_warning_polygons(db: Session = Depends(get_db)):
    alerts = (
        db.query(WeatherAlert)
        .filter(WeatherAlert.status == "active", WeatherAlert.geometry_geojson.isnot(None))
        .all()
    )
    features = [
        {
            "type": "Feature",
            "geometry": a.geometry_geojson,
            "properties": {
                "id": a.id,
                "title": a.title,
                "severity": a.severity,
                "district": a.district,
                "state": a.state,
                "valid_until": ensure_utc(a.valid_until).isoformat() if a.valid_until else None,
            },
        }
        for a in alerts
    ]
    return {"type": "FeatureCollection", "features": features}


# ==============================================================================
# STORMS & CYCLONES
# ==============================================================================

@router.get("/storms/active", response_model=ActiveStormsResponse, tags=["Storms"])
def get_active_storms(db: Session = Depends(get_db)):
    settings = get_settings()
    rows = db.query(CycloneEvent).filter(CycloneEvent.status == "active").all()
    if not rows:
        status = ProviderStatus.CONNECTED if settings.imd_configured else ProviderStatus.AUTH_REQUIRED
        return ActiveStormsResponse(
            provider_status=status,
            message="No active cyclone track data available from the selected official source.",
            storms=[],
        )

    storms = []
    for r in rows:
        pts = sorted(r.track_points, key=lambda p: p.timestamp)
        age_min = (utc_now() - ensure_utc(r.last_updated_at)).total_seconds() / 60.0
        freshness = "fresh" if age_min < 60 else ("delayed" if age_min < 180 else "outdated")
        storms.append(
            CycloneResponse(
                id=r.id,
                external_event_id=r.external_event_id,
                storm_name=r.storm_name,
                classification=r.classification,
                movement_direction=r.movement_direction,
                affected_regions=r.affected_regions,
                bulletin_summary=r.bulletin_summary,
                last_updated_at=r.last_updated_at,
                source_bulletin_url=r.source_bulletin_url,
                status=r.status,
                uncertainty_cone_geojson=r.uncertainty_cone_geojson,
                wind_warning_geojson=r.wind_warning_geojson,
                freshness_label=freshness,
                track_points=[
                    CycloneTrackPointResponse(
                        point_type=p.point_type,
                        latitude=p.latitude,
                        longitude=p.longitude,
                        timestamp=p.timestamp,
                        timestamp_ist=to_ist_iso(p.timestamp),
                        wind_speed=p.wind_speed,
                        pressure_hpa=p.pressure_hpa,
                        category=p.category,
                        source_timestamp=p.source_timestamp,
                    )
                    for p in pts
                ],
            )
        )
    return ActiveStormsResponse(
        provider_status=ProviderStatus.CONNECTED,
        message=f"{len(storms)} active official cyclone event(s).",
        storms=storms,
    )


@router.get("/storms/{storm_id}", response_model=CycloneResponse, tags=["Storms"])
def get_storm_detail(storm_id: int, db: Session = Depends(get_db)):
    r = db.query(CycloneEvent).filter(CycloneEvent.id == storm_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Cyclone event not found.")
    pts = sorted(r.track_points, key=lambda p: p.timestamp)
    return CycloneResponse(
        id=r.id,
        external_event_id=r.external_event_id,
        storm_name=r.storm_name,
        classification=r.classification,
        movement_direction=r.movement_direction,
        affected_regions=r.affected_regions,
        bulletin_summary=r.bulletin_summary,
        last_updated_at=r.last_updated_at,
        source_bulletin_url=r.source_bulletin_url,
        status=r.status,
        uncertainty_cone_geojson=r.uncertainty_cone_geojson,
        wind_warning_geojson=r.wind_warning_geojson,
        track_points=[
            CycloneTrackPointResponse(
                point_type=p.point_type,
                latitude=p.latitude,
                longitude=p.longitude,
                timestamp=p.timestamp,
                timestamp_ist=to_ist_iso(p.timestamp),
                wind_speed=p.wind_speed,
                pressure_hpa=p.pressure_hpa,
                category=p.category,
                source_timestamp=p.source_timestamp,
            )
            for p in pts
        ],
    )


@router.get("/storms/{storm_id}/track", tags=["Storms"])
def get_storm_track(storm_id: int, db: Session = Depends(get_db)):
    r = db.query(CycloneEvent).filter(CycloneEvent.id == storm_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Cyclone event not found.")
    pts = sorted(r.track_points, key=lambda p: p.timestamp)
    return {
        "storm_id": r.id,
        "storm_name": r.storm_name,
        "observed": [
            {"lat": p.latitude, "lon": p.longitude, "timestamp": p.timestamp.isoformat(), "wind_speed": p.wind_speed, "category": p.category}
            for p in pts if p.point_type == "OBSERVED"
        ],
        "official_forecast": [
            {"lat": p.latitude, "lon": p.longitude, "timestamp": p.timestamp.isoformat(), "wind_speed": p.wind_speed, "category": p.category}
            for p in pts if p.point_type == "OFFICIAL_FORECAST"
        ],
        "uncertainty_cone_geojson": r.uncertainty_cone_geojson,
    }


@router.get("/storms/{storm_id}/warnings", tags=["Storms"])
def get_storm_warnings(storm_id: int, db: Session = Depends(get_db)):
    r = db.query(CycloneEvent).filter(CycloneEvent.id == storm_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Cyclone event not found.")
    return {
        "storm_id": r.id,
        "storm_name": r.storm_name,
        "wind_warning_geojson": r.wind_warning_geojson,
        "affected_regions": r.affected_regions,
        "official_source_url": r.source_bulletin_url,
    }


# ==============================================================================
# OFFICIAL ALERTS & BULLETIN DIRECTORY
# ==============================================================================

def _serialize_alert(a: WeatherAlert, source_map: dict[int, str]) -> AlertResponse:
    return AlertResponse(
        id=a.id,
        external_alert_id=a.external_alert_id,
        title=a.title,
        warning_category=a.warning_category,
        description=a.description,
        severity=a.severity if a.severity in ("GREEN", "YELLOW", "ORANGE", "RED") else "UNKNOWN",
        district=a.district,
        state=a.state,
        issued_at=a.issued_at,
        valid_from=a.valid_from,
        valid_until=a.valid_until,
        geometry_geojson=a.geometry_geojson,
        official_source_url=a.official_source_url,
        status=a.status,
        source_name=source_map.get(a.source_id, "imd"),
        fetched_at=a.fetched_at,
    )


@router.get("/alerts", response_model=AlertListResponse, tags=["Alerts"])
def list_alerts(
    state: str | None = None,
    district: str | None = None,
    severity: str | None = None,
    warning_type: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    q = db.query(WeatherAlert)
    if state:
        q = q.filter(WeatherAlert.state.ilike(f"%{state}%"))
    if district:
        q = q.filter(WeatherAlert.district.ilike(f"%{district}%"))
    if severity:
        q = q.filter(WeatherAlert.severity == severity.upper())
    if warning_type:
        q = q.filter(WeatherAlert.warning_category.ilike(f"%{warning_type}%"))
    if status:
        q = q.filter(WeatherAlert.status == status.lower())
    rows = q.order_by(WeatherAlert.fetched_at.desc()).limit(limit).all()
    src_map = {s.id: s.provider_name for s in db.query(WeatherSource).all()}
    p_status = ProviderStatus.CONNECTED if settings.imd_configured else ProviderStatus.AUTH_REQUIRED
    msg = (
        None if rows else (
            "No official warnings currently stored."
            if settings.imd_configured
            else "IMD API credentials are not configured. Configure IMD_ACCESS_MODE, IMD_API_TOKEN, and IMD_API_KEY in backend .env to ingest live official warnings. RAINCAST never converts AI scores or forecasts into official warnings."
        )
    )
    return AlertListResponse(
        provider_status=p_status,
        message=msg,
        total=len(rows),
        items=[_serialize_alert(r, src_map) for r in rows],
    )


@router.get("/alerts/active", response_model=AlertListResponse, tags=["Alerts"])
def list_active_alerts(db: Session = Depends(get_db)):
    return list_alerts(status="active", limit=100, db=db)


@router.get("/alerts/{alert_id}", response_model=AlertResponse, tags=["Alerts"])
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    a = db.query(WeatherAlert).filter(WeatherAlert.id == alert_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found.")
    src_map = {s.id: s.provider_name for s in db.query(WeatherSource).all()}
    return _serialize_alert(a, src_map)


@router.get("/bulletins", tags=["Bulletins"])
def list_official_bulletins():
    """Clearly labeled official IMD/NDMA/INCOIS source-link directory (separate from warning feed)."""
    return {
        "feed_type": "SOURCE_LINK_DIRECTORY",
        "note": (
            "No anonymous live government news API is available. Below is a verified directory "
            "of official meteorological bulletin portals — separated from official district warnings."
        ),
        "items": OFFICIAL_BULLETIN_DIRECTORY,
    }


# ==============================================================================
# AI RAINFALL PREDICTION & ANOMALY DETECTION
# ==============================================================================

@router.get("/ai/models", response_model=list[MLModelSummary], tags=["AI"])
def list_ml_models(db: Session = Depends(get_db)):
    sync_registered_models(db)
    rows = db.query(MLModel).order_by(MLModel.status.asc(), MLModel.training_date.desc()).all()
    return rows


@router.get("/ai/models/{model_id}/metrics", tags=["AI"])
def get_model_metrics(model_id: int, db: Session = Depends(get_db)):
    row = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="ML model not found.")
    return {
        "id": row.id,
        "model_name": row.model_name,
        "version": row.version,
        "algorithm": row.algorithm,
        "forecast_horizon_hours": row.forecast_horizon_hours,
        "training_dataset": row.training_dataset,
        "training_date": row.training_date,
        "evaluation_metrics": row.evaluation_metrics_json,
        "feature_columns": row.feature_columns_json,
        "disclaimer": "Metrics measured strictly on chronological held-out test split.",
    }


@router.post("/ai/rainfall/predict", response_model=RainfallPredictResponse, tags=["AI"])
async def predict_ai_rainfall(req: RainfallPredictRequest, db: Session = Depends(get_db)):
    loc = _resolve_location(db, req.latitude, req.longitude, name=req.location_name)
    now = utc_now()

    # Pull latest forecast features if user left fields blank
    temp = req.temperature
    hum = req.humidity
    wind = req.wind_speed
    wind_dir = req.wind_direction
    press = req.pressure
    cloud = req.cloud_cover
    prev_rain = req.previous_rainfall_24h
    input_note = "User-supplied meteorological features"

    if any(v is None for v in (temp, hum, wind, wind_dir, press, prev_rain)):
        bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name)
        curr = bundle.get("current") or {}
        temp = temp if temp is not None else curr.get("temperature")
        hum = hum if hum is not None else curr.get("humidity")
        wind = wind if wind is not None else curr.get("wind_speed")
        wind_dir = wind_dir if wind_dir is not None else curr.get("wind_direction")
        press = press if press is not None else curr.get("pressure")
        cloud = cloud if cloud is not None else curr.get("cloud_cover")
        prev_rain = prev_rain if prev_rain is not None else bundle.get("rainfall_last_24h_mm")
        input_note = "Auto-populated from Open-Meteo model forecast (plus any user overrides)"

    wd_rad = math.radians(float(wind_dir or 0.0))
    doy = now.timetuple().tm_yday
    features: dict[str, Any] = {
        "temperature_mean": temp,
        "temp_range": 7.0,
        "humidity_mean": hum,
        "wind_speed_max": wind,
        "wind_dir_sin": math.sin(wd_rad),
        "wind_dir_cos": math.cos(wd_rad),
        "pressure_mean": press,
        "cloud_cover": cloud,
        "rain_lag_1d": prev_rain,
        "rain_lag_2d": prev_rain,
        "rain_roll_3d": (prev_rain * 3.0) if prev_rain is not None else None,
        "rain_roll_7d": (prev_rain * 7.0) if prev_rain is not None else None,
        "pressure_diff_1d": 0.0,
        "month": now.month,
        "day": now.day,
        "doy_sin": math.sin(2 * math.pi * doy / 365.25),
        "doy_cos": math.cos(2 * math.pi * doy / 365.25),
        "latitude": loc.latitude,
        "longitude": loc.longitude,
    }

    try:
        return predict_rainfall(
            db,
            latitude=loc.latitude,
            longitude=loc.longitude,
            location_id=loc.id,
            features=features,
            input_source_note=input_note,
            model_name=req.model_name,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/ai/predictions/history", tags=["AI"])
def get_prediction_history(limit: int = Query(default=30, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.query(MLPrediction).order_by(MLPrediction.generated_at.desc()).limit(limit).all()
    return {
        "data_type": DataType.AI_PREDICTION.value,
        "disclaimer": "Experimental AI rainfall prediction — not an official forecast.",
        "items": [
            {
                "id": r.id,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "generated_at": r.generated_at.isoformat(),
                "prediction_for": r.prediction_for.isoformat(),
                "interval_label": r.interval_label,
                "predicted_rainfall_mm": r.predicted_rainfall,
                "prediction_interval_low_mm": r.prediction_interval_low,
                "prediction_interval_high_mm": r.prediction_interval_high,
                "metadata": r.model_metadata_json,
            }
            for r in rows
        ],
    }


@router.get("/ai/anomalies", tags=["AI"])
async def get_weather_anomalies(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location_id: int | None = Query(default=None),
    scan: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    loc = _resolve_location(db, lat, lon, location_id)
    items: list[AnomalyResponse] = []
    if scan:
        bundle = await weather_service.get_weather_bundle(db, loc.latitude, loc.longitude, loc.name)
        hourly = bundle.get("hourly") or []
        if hourly:
            detected = detect_anomalies_in_series(loc.name, hourly)
            if detected:
                persist_anomalies(db, loc.id, detected[:5])
            for a in detected:
                items.append(AnomalyResponse(**a))
    if not items:
        stored = (
            db.query(AnomalyEvent)
            .filter(AnomalyEvent.location_name == loc.name)
            .order_by(AnomalyEvent.detected_at.desc())
            .limit(20)
            .all()
        )
        for s in stored:
            items.append(
                AnomalyResponse(
                    id=s.id,
                    location_name=s.location_name,
                    metric=s.metric,
                    observed_value=s.observed_value,
                    expected_value=s.expected_value,
                    unit=s.unit,
                    anomaly_score=s.anomaly_score,
                    severity_label=s.severity_label,
                    detected_at=s.detected_at,
                    data_timestamp=s.data_timestamp,
                    method=s.method,
                    details_json=s.details_json,
                )
            )
    return {
        "location": loc.name,
        "methods": ["rolling_zscore", "threshold_validation", "isolation_forest"],
        "disclaimer": "Reports statistical data anomalies (unusual weather patterns). Does not predict cyclone formation.",
        "total": len(items),
        "items": items,
    }


# ==============================================================================
# ANALYTICS (RAINFALL, TEMPERATURE, WIND, HISTORICAL COMPARISON)
# ==============================================================================

async def _analytics_series(db: Session, lat, lon, location_id, start_date, end_date):
    loc = _resolve_location(db, lat, lon, location_id)
    today = utc_now().date()
    end_d = end_date or (today - timedelta(days=5)).isoformat()
    start_d = start_date or (today - timedelta(days=365)).isoformat()
    res = await open_meteo_client.get_historical_weather(loc.latitude, loc.longitude, start_d, end_d)
    return loc, start_d, end_d, res


@router.get("/analytics/rainfall", tags=["Analytics"])
async def analytics_rainfall(
    lat: float | None = None,
    lon: float | None = None,
    location_id: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
):
    loc, start_d, end_d, res = await _analytics_series(db, lat, lon, location_id, start_date, end_date)
    items = res.data.get("items", []) if res.data else []
    monthly: dict[str, dict[str, Any]] = {}
    total_rain = 0.0
    rainy_days = 0
    for it in items:
        p = it.get("precipitation_sum")
        ym = it["timestamp"][:7]
        m = monthly.setdefault(ym, {"month": ym, "rainfall_mm": 0.0, "rainy_days": 0, "missing_days": 0})
        if p is None:
            m["missing_days"] += 1
            continue
        m["rainfall_mm"] = round(m["rainfall_mm"] + float(p), 2)
        total_rain += float(p)
        if float(p) >= 1.0:
            m["rainy_days"] += 1
            rainy_days += 1
    return {
        "location": loc.name,
        "start_date": start_d,
        "end_date": end_d,
        "unit": "mm",
        "total_rainfall_mm": round(total_rain, 2),
        "rainy_days": rainy_days,
        "missing_days_count": res.data.get("missing_days_count", 0) if res.data else 0,
        "monthly": list(monthly.values()),
        "daily": items,
        "source": "Open-Meteo ERA5 Historical Archive (CC BY 4.0)",
    }


@router.get("/analytics/temperature", tags=["Analytics"])
async def analytics_temperature(
    lat: float | None = None,
    lon: float | None = None,
    location_id: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
):
    loc, start_d, end_d, res = await _analytics_series(db, lat, lon, location_id, start_date, end_date)
    items = res.data.get("items", []) if res.data else []
    return {
        "location": loc.name,
        "start_date": start_d,
        "end_date": end_d,
        "unit": "°C",
        "missing_days_count": res.data.get("missing_days_count", 0) if res.data else 0,
        "daily": items,
        "source": "Open-Meteo ERA5 Historical Archive (CC BY 4.0)",
    }


@router.get("/analytics/wind", tags=["Analytics"])
async def analytics_wind(
    lat: float | None = None,
    lon: float | None = None,
    location_id: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
):
    loc, start_d, end_d, res = await _analytics_series(db, lat, lon, location_id, start_date, end_date)
    items = res.data.get("items", []) if res.data else []
    return {
        "location": loc.name,
        "start_date": start_d,
        "end_date": end_d,
        "unit": "km/h",
        "missing_days_count": res.data.get("missing_days_count", 0) if res.data else 0,
        "daily": items,
        "source": "Open-Meteo ERA5 Historical Archive (CC BY 4.0)",
    }


@router.get("/analytics/historical-comparison", tags=["Analytics"])
async def analytics_historical_comparison(
    lat: float | None = None,
    lon: float | None = None,
    location_id: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
):
    loc, start_d, end_d, res = await _analytics_series(db, lat, lon, location_id, start_date, end_date)
    items = res.data.get("items", []) if res.data else []
    # Aggregate seasonal pattern (India meteorological seasons: Winter, Pre-Monsoon, SW Monsoon, NE Monsoon)
    seasons = {
        "Winter (Jan–Feb)": {"months": {1, 2}, "rainfall_mm": 0.0, "temp_vals": [], "days": 0},
        "Pre-Monsoon (Mar–May)": {"months": {3, 4, 5}, "rainfall_mm": 0.0, "temp_vals": [], "days": 0},
        "SW Monsoon (Jun–Sep)": {"months": {6, 7, 8, 9}, "rainfall_mm": 0.0, "temp_vals": [], "days": 0},
        "NE Monsoon (Oct–Dec)": {"months": {10, 11, 12}, "rainfall_mm": 0.0, "temp_vals": [], "days": 0},
    }
    for it in items:
        m = int(it["timestamp"][5:7])
        for s_data in seasons.values():
            if m in s_data["months"]:
                s_data["days"] += 1
                if it.get("precipitation_sum") is not None:
                    s_data["rainfall_mm"] += float(it["precipitation_sum"])
                if it.get("temperature_mean") is not None:
                    s_data["temp_vals"].append(float(it["temperature_mean"]))
    seasonal_summary = [
        {
            "season": name,
            "days": d["days"],
            "rainfall_mm": round(d["rainfall_mm"], 2),
            "avg_temperature_c": round(sum(d["temp_vals"]) / len(d["temp_vals"]), 2) if d["temp_vals"] else None,
        }
        for name, d in seasons.items()
    ]
    return {
        "location": loc.name,
        "start_date": start_d,
        "end_date": end_d,
        "seasonal": seasonal_summary,
        "missing_days_count": res.data.get("missing_days_count", 0) if res.data else 0,
        "total_days": len(items),
        "dataset_limitations": (
            "Reanalysis grid data (Open-Meteo ERA5) smooths localized convective downpours compared to "
            "ground rain gauges. Always review missing_days_count."
        ),
        "daily": items,
    }


# ==============================================================================
# USER PREFERENCES & SETTINGS
# ==============================================================================

@router.get("/settings", tags=["Settings"])
def get_settings_profile(db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.profile_key == "default").first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preferences not initialized.")
    settings = get_settings()
    return {
        "default_location_id": pref.default_location_id,
        "preferred_units": pref.preferred_units,
        "notification_preferences": pref.notification_preferences,
        "demo_mode": pref.demo_mode,
        "refresh_intervals_minutes": {
            "weather": settings.weather_refresh_minutes,
            "radar": settings.radar_refresh_minutes,
            "alerts": settings.alert_refresh_minutes,
            "cyclones": settings.cyclone_refresh_minutes,
        },
        "timezone": settings.app_timezone,
    }


@router.put("/settings", tags=["Settings"])
def update_settings_profile(payload: UserPreferenceUpdate, db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.profile_key == "default").first()
    if not pref:
        pref = UserPreference(profile_key="default")
        db.add(pref)
    if payload.default_location_id is not None:
        loc = db.query(Location).filter(Location.id == payload.default_location_id).first()
        if not loc:
            raise HTTPException(status_code=404, detail="Selected default location not found.")
        pref.default_location_id = payload.default_location_id
    if payload.preferred_units is not None:
        pref.preferred_units = payload.preferred_units
    if payload.notification_preferences is not None:
        pref.notification_preferences = payload.notification_preferences
    if payload.demo_mode is not None:
        pref.demo_mode = payload.demo_mode
    db.commit()
    db.refresh(pref)
    return {
        "status": "updated",
        "default_location_id": pref.default_location_id,
        "preferred_units": pref.preferred_units,
        "notification_preferences": pref.notification_preferences,
        "demo_mode": pref.demo_mode,
    }
