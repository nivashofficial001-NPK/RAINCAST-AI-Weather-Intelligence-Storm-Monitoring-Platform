"""Provider adapter unit tests (Open-Meteo query builder, IMD auth-required, RainViewer parsing)."""

import pytest

from app.providers.imd.provider import IMDProvider
from app.providers.open_meteo.provider import OpenMeteoProvider, describe_wmo_code
from app.schemas.weather import ProviderStatus


def test_open_meteo_query_builder_has_required_variables():
    p = OpenMeteoProvider()
    params = p.build_forecast_params(13.0827, 80.2707, forecast_days=7)
    assert params["latitude"] == 13.0827
    assert params["longitude"] == 80.2707
    assert "temperature_2m" in params["current"]
    assert "relative_humidity_2m" in params["current"]
    assert "wind_gusts_10m" in params["hourly"]
    assert "shortwave_radiation" in params["hourly"]
    assert "uv_index_max" in params["daily"]
    assert params["wind_speed_unit"] == "kmh"
    assert describe_wmo_code(95) == "Thunderstorm"


@pytest.mark.asyncio
async def test_imd_provider_returns_auth_required_when_unconfigured(monkeypatch):
    imd = IMDProvider()
    monkeypatch.setattr(imd.settings, "imd_access_mode", "disabled")
    monkeypatch.setattr(imd.settings, "imd_api_token", "")
    monkeypatch.setattr(imd.settings, "imd_api_key", "")

    warn_res = await imd.get_district_warnings()
    assert warn_res.status == ProviderStatus.AUTH_REQUIRED
    assert warn_res.data is None

    cyc_res = await imd.get_cyclone_track()
    assert cyc_res.status == ProviderStatus.AUTH_REQUIRED
    assert cyc_res.data is None


def test_rainviewer_tile_url_constraints(monkeypatch):
    from app.providers.rainviewer.provider import RainViewerProvider

    rv = RainViewerProvider()
    assert rv.max_zoom == 7
    assert rv.color_id == 2  # Universal Blue free-tier restriction
