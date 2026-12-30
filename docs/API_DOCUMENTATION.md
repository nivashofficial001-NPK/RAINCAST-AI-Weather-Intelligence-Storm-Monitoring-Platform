# RAINCAST — Backend API Documentation (`/api/v1`)

Interactive OpenAPI / Swagger documentation is served automatically at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

Every response clearly identifies its `data_type` (`OBSERVATION`, `FORECAST`, `AI_PREDICTION`, `OFFICIAL_WARNING`, or `RADAR`), `source_name`, `attribution`, and UTC/IST timestamps.

## Endpoint Summary

### Health & Live Events
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Service heartbeat, version, UTC & IST timestamps |
| `GET` | `/api/v1/health/database` | Database connectivity status and dialect |
| `GET` | `/api/v1/health/providers` | Live status of Open-Meteo, IMD, RainViewer, and local ML models + IMD setup steps |
| `GET` | `/api/v1/events` | Server-Sent Events (SSE) stream pushing `weather_updated`, `radar_updated`, `alerts_updated`, `cyclones_updated` |

### Locations
| Method | Path | Query Params | Description |
|---|---|---|---|
| `GET` | `/api/v1/locations` | — | Seeded Indian reference monitoring cities (default Chennai) |
| `GET` | `/api/v1/locations/search` | `q` (min 2 chars) | Searches local Indian cities + Open-Meteo Geocoding API |

### Weather
| Method | Path | Query Params | Description |
|---|---|---|---|
| `GET` | `/api/v1/weather/current` | `lat`, `lon`, `location_id`, `name`, `refresh` | Current weather separating `observation` and `forecast_current`, per-metric units/status/source |
| `GET` | `/api/v1/weather/location` | `lat` (req), `lon` (req), `name` | Coordinate lookup for interactive map popups |
| `GET` | `/api/v1/weather/forecast/hourly` | `lat`, `lon`, `location_id`, `hours` (6–168) | Hourly forecast with precipitation, UV, solar radiation, wind (`FROM` convention) |
| `GET` | `/api/v1/weather/forecast/daily` | `lat`, `lon`, `location_id` | 7-day forecast including sunrise, sunset, daylight duration, max UV |
| `GET` | `/api/v1/weather/history` | `lat`, `lon`, `start_date`, `end_date` | Daily historical ERA5 reanalysis archive + missing-days audit |

### Map & Radar
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/map/weather-layers` | Available layer metadata & default Chennai map center |
| `GET` | `/api/v1/map/rain-radar` | RainViewer past radar frames (`max_zoom: 7`, Universal Blue ID `2`) |
| `GET` | `/api/v1/map/wind-data` | Multi-city Indian wind snapshot samples (`FROM` convention) |
| `GET` | `/api/v1/map/warning-polygons` | GeoJSON `FeatureCollection` of official warning polygons when supplied by IMD |

### Storms & Cyclones
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/storms/active` | Active official cyclone events (exact empty-state message when none active) |
| `GET` | `/api/v1/storms/{storm_id}` | Full storm detail including official bulletin & cone GeoJSON |
| `GET` | `/api/v1/storms/{storm_id}/track` | Separate `observed` and `official_forecast` track point arrays |
| `GET` | `/api/v1/storms/{storm_id}/warnings` | Wind warning GeoJSON & affected regions |

### Official Alerts & Bulletins
| Method | Path | Query Params | Description |
|---|---|---|---|
| `GET` | `/api/v1/alerts` | `state`, `district`, `severity`, `warning_type`, `status`, `limit` | Filterable official agency warnings (Green/Yellow/Orange/Red) |
| `GET` | `/api/v1/alerts/active` | — | Shortcut for `status=active` |
| `GET` | `/api/v1/alerts/{alert_id}` | — | Single official warning record |
| `GET` | `/api/v1/bulletins` | — | Verified official IMD/NDMA/INCOIS source-link directory (separate from warnings) |

### AI Predictions & Anomaly Detection
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/ai/models` | Registered ML models with chronological test metrics |
| `GET` | `/api/v1/ai/models/{model_id}/metrics` | Detailed model metrics & feature columns |
| `POST` | `/api/v1/ai/rainfall/predict` | Runs next-24h rainfall inference; returns prediction, interval, model metadata & experimental disclaimer |
| `GET` | `/api/v1/ai/predictions/history` | Recent persisted AI predictions |
| `GET` | `/api/v1/ai/anomalies` | Runs Isolation Forest + rolling z-score + threshold anomaly scan |

### Historical Analytics
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/analytics/rainfall` | Monthly rainfall totals, rainy days, missing-day count |
| `GET` | `/api/v1/analytics/temperature` | Daily temperature series |
| `GET` | `/api/v1/analytics/wind` | Daily max wind speed series |
| `GET` | `/api/v1/analytics/historical-comparison` | Indian meteorological seasonal aggregates + dataset limitations |

### Settings
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/settings` | Current preferences, refresh intervals, timezone |
| `PUT` | `/api/v1/settings` | Update default location, units, notification prefs, explicit demo mode |

## Standard Error Format
- `422 Unprocessable Entity`: Pydantic validation error details
- `429 Too Many Requests`: `{"error": "rate_limit_exceeded", "message": "..."}` with `Retry-After: 60`
- `500 Internal Server Error`: Safe generic message (no secrets or stack traces leaked)
