# RAINCAST — Database Schema

Migrations are managed with **Alembic** (`backend/migrations/versions/0001_initial_schema.py`).
All timestamps are stored internally in **UTC** (`DateTime(timezone=True)`). Display formatting converts to **`Asia/Kolkata` (IST)**.

## Tables

| Table | Purpose | Key Indexes / Constraints |
|---|---|---|
| `locations` | Indian reference cities & queried coordinates | Unique `(name, latitude, longitude)`, index `(latitude, longitude)` |
| `weather_sources` | Provider registry, attribution, license, health timestamps | Unique `provider_name` |
| `weather_observations` | Physical station observations ONLY (e.g., IMD `current_wx`) | Unique `(location_id, source_id, observed_at)` |
| `weather_forecasts` | Model/agency forecasts (`hourly`, `daily`, `current_model`) | Unique `(location_id, source_id, forecast_for, horizon_type)` |
| `weather_alerts` | Official agency warnings (`GREEN`/`YELLOW`/`ORANGE`/`RED`) | Unique `(source_id, external_alert_id)`, indexes on `severity`, `state`, `district`, `valid_until`, `status` |
| `cyclone_events` | Active/historical official cyclone records & GeoJSON cones | Unique `(source_id, external_event_id)` |
| `cyclone_track_points` | Track fixes labeled `OBSERVED` or `OFFICIAL_FORECAST` | Index on `cyclone_id`, `timestamp` |
| `radar_frames` | Cached RainViewer frame metadata & tile URL templates | Unique `(provider, frame_timestamp, frame_type)` |
| `ml_models` | Registered trained models, versions, metrics JSON, artifact path | Unique `(model_name, version)` |
| `ml_predictions` | Persisted AI inference history with uncertainty bounds | Indexes on `model_id`, `generated_at` |
| `anomaly_events` | Statistical data anomalies detected by Isolation Forest / z-score | Indexes on `location_name`, `metric`, `detected_at` |
| `user_preferences` | Default city, units, notification settings, explicit `demo_mode` | Unique `profile_key` |
| `ingestion_logs` | Audit trail of scheduled/on-demand fetches and rejected records | Indexes on `provider_name`, `created_at` |

## PostgreSQL / TimescaleDB Production Notes
When using `timescale/timescaledb:latest-pg16` (default in `docker-compose.yml`), you can optionally convert `weather_observations`, `weather_forecasts`, and `ingestion_logs` into hypertables after running `alembic upgrade head`.

## Backup & Restore (PostgreSQL)
```powershell
# Backup
docker exec -t raincast-db pg_dump -U raincast raincast > raincast_backup.sql
# Restore
Get-Content raincast_backup.sql | docker exec -i raincast-db psql -U raincast -d raincast
```
