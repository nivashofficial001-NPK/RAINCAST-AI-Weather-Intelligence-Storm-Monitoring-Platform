"""Configurable background refresh scheduler using APScheduler."""

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.config import get_settings
from app.core.events import broadcaster
from app.database.session import SessionLocal
from app.services.weather_service import weather_service

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")


async def _job_refresh_default_weather() -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        bundle = await weather_service.get_weather_bundle(
            db, settings.default_latitude, settings.default_longitude, settings.default_location_name, force_refresh=True
        )
        if not bundle.get("unavailable"):
            broadcaster.publish("weather_updated", {"location": settings.default_location_name})
    except Exception as exc:
        logger.warning("Scheduled weather refresh error: %s", exc)
    finally:
        db.close()


async def _job_refresh_radar() -> None:
    db = SessionLocal()
    try:
        radar = await weather_service.get_radar(db, force_refresh=True)
        if radar.get("available"):
            broadcaster.publish("radar_updated", {"frames": len(radar.get("frames", []))})
    except Exception as exc:
        logger.warning("Scheduled radar refresh error: %s", exc)
    finally:
        db.close()


async def _job_refresh_alerts_and_cyclones() -> None:
    settings = get_settings()
    if not settings.imd_configured:
        return
    db = SessionLocal()
    try:
        status, _, cnt = await weather_service.refresh_alerts(db)
        if status.value == "CONNECTED":
            broadcaster.publish("alerts_updated", {"count": cnt})
        c_status, _, c_cnt = await weather_service.refresh_cyclones(db)
        if c_status.value == "CONNECTED":
            broadcaster.publish("cyclones_updated", {"count": c_cnt})
    except Exception as exc:
        logger.warning("Scheduled alert/cyclone refresh error: %s", exc)
    finally:
        db.close()


def start_scheduler() -> None:
    settings = get_settings()
    if not settings.scheduler_enabled or scheduler.running:
        return
    scheduler.add_job(
        _job_refresh_default_weather,
        "interval",
        minutes=max(5, settings.weather_refresh_minutes),
        id="refresh_default_weather",
        replace_existing=True,
    )
    scheduler.add_job(
        _job_refresh_radar,
        "interval",
        minutes=max(5, settings.radar_refresh_minutes),
        id="refresh_radar",
        replace_existing=True,
    )
    scheduler.add_job(
        _job_refresh_alerts_and_cyclones,
        "interval",
        minutes=max(5, settings.alert_refresh_minutes),
        id="refresh_alerts_cyclones",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started (weather=%dm, radar=%dm, alerts=%dm)",
        settings.weather_refresh_minutes,
        settings.radar_refresh_minutes,
        settings.alert_refresh_minutes,
    )


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
