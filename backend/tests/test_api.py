"""FastAPI endpoint integration tests using isolated SQLite database."""

import os
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_raincast.db"
os.environ["SCHEDULER_ENABLED"] = "false"

from app.core.config import get_settings

get_settings.cache_clear()

from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine, init_db
from app.main import app
from app.models.weather import CycloneEvent, CycloneTrackPoint, WeatherAlert, WeatherSource


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_raincast.db"):
        try:
            os.remove("test_raincast.db")
        except OSError:
            pass


def test_health_and_database_endpoints(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["app"] == "RAINCAST"

    db_r = client.get("/api/v1/health/database")
    assert db_r.status_code == 200
    assert db_r.json()["status"] == "CONNECTED"


def test_locations_seeded_with_chennai(client):
    r = client.get("/api/v1/locations")
    assert r.status_code == 200
    names = [loc["name"] for loc in r.json()]
    assert "Chennai" in names
    assert "Mumbai" in names


def test_provider_health_reports_imd_auth_required(client):
    r = client.get("/api/v1/health/providers")
    assert r.status_code == 200
    providers = {p["provider_name"]: p for p in r.json()["providers"]}
    assert providers["imd"]["status"] == "AUTH_REQUIRED"
    assert providers["imd"]["setup_required"] is True
    assert len(providers["imd"]["setup_steps"]) >= 4


def test_empty_storm_state_message(client):
    r = client.get("/api/v1/storms/active")
    assert r.status_code == 200
    assert r.json()["storms"] == []
    assert r.json()["message"] == "No active cyclone track data available from the selected official source."


def test_official_bulletins_directory_separated(client):
    r = client.get("/api/v1/bulletins")
    assert r.status_code == 200
    body = r.json()
    assert body["feed_type"] == "SOURCE_LINK_DIRECTORY"
    assert len(body["items"]) >= 4


def test_alerts_and_synthetic_storm_fixture_in_test_db(client):
    """Verify alert filtering & cyclone track serialization using clearly labeled non-prod test fixtures."""
    db = SessionLocal()
    try:
        imd_src = db.query(WeatherSource).filter(WeatherSource.provider_name == "imd").first()
        db.add(
            WeatherAlert(
                source_id=imd_src.id,
                external_alert_id="TEST-FIXTURE-WARN-01",
                title="TEST FIXTURE Heavy Rainfall Watch",
                warning_category="Rainfall",
                description="Non-production test fixture warning.",
                severity="YELLOW",
                district="Chennai",
                state="Tamil Nadu",
                status="active",
            )
        )
        cyc = CycloneEvent(
            source_id=imd_src.id,
            external_event_id="TEST-FIXTURE-CYC-01",
            storm_name="TEST_FIXTURE_ONLY",
            classification="Deep Depression (Test Fixture)",
            status="active",
            last_updated_at=datetime.now(UTC),
        )
        db.add(cyc)
        db.flush()
        db.add(
            CycloneTrackPoint(
                cyclone_id=cyc.id,
                point_type="OBSERVED",
                latitude=12.5,
                longitude=83.0,
                timestamp=datetime.now(UTC),
                wind_speed=55.0,
            )
        )
        db.add(
            CycloneTrackPoint(
                cyclone_id=cyc.id,
                point_type="OFFICIAL_FORECAST",
                latitude=13.1,
                longitude=81.5,
                timestamp=datetime.now(UTC),
                wind_speed=65.0,
            )
        )
        db.commit()
        cyc_id = cyc.id
    finally:
        db.close()

    alerts_r = client.get("/api/v1/alerts?severity=YELLOW&state=Tamil")
    assert alerts_r.status_code == 200
    assert alerts_r.json()["total"] == 1
    assert alerts_r.json()["items"][0]["severity"] == "YELLOW"

    active_r = client.get("/api/v1/alerts/active")
    assert active_r.status_code == 200
    assert active_r.json()["total"] >= 1

    track_r = client.get(f"/api/v1/storms/{cyc_id}/track")
    assert track_r.status_code == 200
    assert len(track_r.json()["observed"]) == 1
    assert len(track_r.json()["official_forecast"]) == 1
    assert track_r.json()["uncertainty_cone_geojson"] is None  # No synthetic cone!


def test_settings_update_persists(client):
    r = client.get("/api/v1/settings")
    assert r.status_code == 200
    u = client.put("/api/v1/settings", json={"demo_mode": True})
    assert u.status_code == 200
    assert u.json()["demo_mode"] is True
    client.put("/api/v1/settings", json={"demo_mode": False})


def test_security_headers_present(client):
    r = client.get("/api/v1/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
