# RAINCAST — API Integration Plan

## 1. Provider Adapter Interfaces

All upstream services implement abstract base classes in `backend/app/providers/base.py`:

- **`WeatherProvider`**
  - `get_current_weather(latitude, longitude) -> NormalizedWeatherBundle`
  - `get_hourly_forecast(latitude, longitude, forecast_days=7) -> list[NormalizedForecastPoint]`
  - `get_daily_forecast(latitude, longitude, forecast_days=7) -> list[NormalizedDailyForecast]`
  - `get_historical_weather(latitude, longitude, start_date, end_date) -> list[NormalizedHistoricalPoint]`
  - `search_locations(query, count=10) -> list[NormalizedLocationResult]`
- **`WarningProvider`**
  - `get_district_warnings(district_id=None) -> ProviderResult[list[NormalizedWarning]]`
  - `get_district_nowcast(district_id=None) -> ProviderResult[list[NormalizedWarning]]`
  - `get_warning_details(alert_id) -> ProviderResult[NormalizedWarning | None]`
- **`CycloneProvider`**
  - `get_cyclone_track() -> ProviderResult[list[NormalizedCyclone]]`
  - `get_cyclone_wind_warning() -> ProviderResult[list[dict]]`
  - `get_cyclone_uncertainty_cone() -> ProviderResult[dict | None]`
- **`RadarProvider`**
  - `get_radar_metadata() -> ProviderResult[NormalizedRadarMetadata]`
  - `get_radar_frames() -> ProviderResult[list[NormalizedRadarFrame]]`

## 2. Standard Envelope Metadata

Every normalized record includes:
- `source_name` (e.g., `open_meteo`, `imd`, `rainviewer`, `raincast_ml`)
- `source_type` (`OBSERVATION` | `FORECAST` | `AI_PREDICTION` | `OFFICIAL_WARNING` | `RADAR`)
- `source_url` & `attribution`
- `fetched_at` (UTC timestamp of HTTP retrieval)
- `observed_at` (UTC timestamp of physical measurement, `None` for forecasts)
- `valid_from` / `valid_until` (UTC forecast/warning validity window)
- `latitude` / `longitude`
- `units` (explicit map, e.g., `temperature: °C`, `wind_speed: km/h`, `precipitation: mm`, `pressure: hPa`)
- `quality_status` (`VALID` | `PARTIAL` | `STALE` | `INVALID` | `UNAVAILABLE`)
- `raw_source_reference` (endpoint / identifier for auditability)

## 3. IMD Endpoint Matrix

| Capability | Configured Path | Auth Required | Fallback Strategy |
|---|---|---|---|
| Current Weather | `/api/v1/current_wx` | JWT + API Key + IP whitelist | Return `AUTH_REQUIRED`; never mark Open-Meteo as station observation |
| City Forecast | `/api/v1/cityforecast` | JWT + API Key + IP whitelist | Open-Meteo forecast |
| City Forecast by Loc | `/api/v1/cityforecastloc` | JWT + API Key + IP whitelist | Open-Meteo forecast |
| District Nowcast | `/api/v1/districtnowcast` | JWT + API Key + IP whitelist | Return empty + `AUTH_REQUIRED` status |
| District Warning | `/api/v1/districtwarning` | JWT + API Key + IP whitelist | Return empty + `AUTH_REQUIRED` status |
| District Rainfall | `/api/v1/districtrainfall` | JWT + API Key + IP whitelist | Return unavailable status |
| AWS Station Data | `/api/v1/aws_data` | JWT + API Key + IP whitelist | Return unavailable status |
| Cyclone Track | `/api/v1/cyclonetrack` | JWT + API Key + IP whitelist | Show official empty-state notice |
| Cyclone Wind Warning | `/api/v1/cyclonewind` | JWT + API Key + IP whitelist | Show unavailable notice |
| Uncertainty Cone | Configurable `IMD_CYCLONE_CONE_PATH` | JWT + API Key + IP whitelist | Do NOT draw synthetic cone |
| Radar Imagery | Configurable `IMD_RADAR_PATH` | JWT + API Key + IP whitelist | RainViewer public radar (`radar.past`, `z<=7`) |
| Lightning Feed | Configurable `IMD_LIGHTNING_PATH` | JWT + API Key + IP whitelist | Show `"Lightning feed requires authorized IMD access."` |
| Sunrise / Sunset | Configurable `IMD_SUNMOON_PATH` | JWT + API Key + IP whitelist | Open-Meteo daily sunrise/sunset |

### IMD Registration & Activation Checklist

1. Register at `https://api.imd.gov.in/public/index.php`.
2. Request DEV/PROD API Key for required weather, warning, and cyclone modules.
3. Submit your deployment server's **static public IP address** for IP whitelisting.
4. Generate a **JWT Bearer Token** using your registered account credentials.
5. Set in `backend/.env` (never in frontend):
   ```env
   IMD_ACCESS_MODE=jwt_and_key
   IMD_BASE_URL=https://api.imd.gov.in
   IMD_API_TOKEN=your_jwt_token_here
   IMD_API_KEY=your_api_key_here
   ```
6. Verify exact endpoint paths against the latest downloadable API reference PDF in your portal account (paths can be overridden via `IMD_*_PATH` env vars).
7. Restart the backend and inspect `GET /api/v1/health/providers` or the **Data Sources** page.

## 4. Resilience & Caching Policy

| Data Feed | Polling Interval | Cache TTL | Timeout | Retries |
|---|---|---|---|---|
| Open-Meteo current & forecast | 15–30 min | 900–1800 s | 10 s | 3 (exponential backoff) |
| Open-Meteo geocoding | On-demand | 3600 s | 8 s | 2 |
| Open-Meteo archive | On-demand / ML | 86400 s | 20 s | 2 |
| IMD warnings & nowcasts | 5–10 min | 300 s | 10 s | 2 |
| IMD cyclone track & cone | 5–10 min | 300 s | 10 s | 2 |
| RainViewer radar metadata | 5 min | 300 s | 8 s | 2 |

All intervals are configurable via environment variables.
