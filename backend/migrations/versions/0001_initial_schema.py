"""Initial RAINCAST database schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "locations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("state", sa.String(120), nullable=True),
        sa.Column("district", sa.String(120), nullable=True),
        sa.Column("country", sa.String(80), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("location_type", sa.String(40), nullable=False),
        sa.Column("imd_station_id", sa.String(40), nullable=True),
        sa.Column("imd_district_id", sa.String(40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "latitude", "longitude", name="uq_location_name_coords"),
    )
    op.create_index("ix_locations_name", "locations", ["name"])
    op.create_index("ix_locations_state", "locations", ["state"])
    op.create_index("ix_locations_district", "locations", ["district"])
    op.create_index("ix_locations_coords", "locations", ["latitude", "longitude"])

    op.create_table(
        "weather_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_name", sa.String(80), nullable=False),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("source_type", sa.String(40), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("license_note", sa.Text(), nullable=True),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("status_message", sa.Text(), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failure_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_name"),
    )
    op.create_index("ix_weather_sources_provider_name", "weather_sources", ["provider_name"])

    op.create_table(
        "weather_observations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("feels_like", sa.Float(), nullable=True),
        sa.Column("humidity", sa.Float(), nullable=True),
        sa.Column("pressure", sa.Float(), nullable=True),
        sa.Column("wind_speed", sa.Float(), nullable=True),
        sa.Column("wind_direction", sa.Float(), nullable=True),
        sa.Column("wind_gust", sa.Float(), nullable=True),
        sa.Column("precipitation", sa.Float(), nullable=True),
        sa.Column("rainfall_24h", sa.Float(), nullable=True),
        sa.Column("cloud_cover", sa.Float(), nullable=True),
        sa.Column("uv_index", sa.Float(), nullable=True),
        sa.Column("solar_radiation", sa.Float(), nullable=True),
        sa.Column("visibility", sa.Float(), nullable=True),
        sa.Column("quality_status", sa.String(30), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_id", "source_id", "observed_at", name="uq_obs_loc_src_time"),
    )
    op.create_index("ix_obs_loc_time", "weather_observations", ["location_id", "observed_at"])
    op.create_index("ix_obs_source_time", "weather_observations", ["source_id", "observed_at"])

    op.create_table(
        "weather_forecasts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("forecast_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("horizon_type", sa.String(20), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("temperature_min", sa.Float(), nullable=True),
        sa.Column("temperature_max", sa.Float(), nullable=True),
        sa.Column("feels_like", sa.Float(), nullable=True),
        sa.Column("precipitation_probability", sa.Float(), nullable=True),
        sa.Column("precipitation", sa.Float(), nullable=True),
        sa.Column("wind_speed", sa.Float(), nullable=True),
        sa.Column("wind_direction", sa.Float(), nullable=True),
        sa.Column("wind_gust", sa.Float(), nullable=True),
        sa.Column("humidity", sa.Float(), nullable=True),
        sa.Column("pressure", sa.Float(), nullable=True),
        sa.Column("cloud_cover", sa.Float(), nullable=True),
        sa.Column("uv_index", sa.Float(), nullable=True),
        sa.Column("solar_radiation", sa.Float(), nullable=True),
        sa.Column("weather_code", sa.Integer(), nullable=True),
        sa.Column("quality_status", sa.String(30), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_id", "source_id", "forecast_for", "horizon_type", name="uq_fc_loc_src_for_horizon"),
    )
    op.create_index("ix_fc_loc_for", "weather_forecasts", ["location_id", "forecast_for"])
    op.create_index("ix_fc_source_horizon", "weather_forecasts", ["source_id", "horizon_type"])

    op.create_table(
        "weather_alerts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("external_alert_id", sa.String(160), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("warning_category", sa.String(120), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("district", sa.String(120), nullable=True),
        sa.Column("state", sa.String(120), nullable=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("geometry_geojson", sa.JSON(), nullable=True),
        sa.Column("official_source_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "external_alert_id", name="uq_alert_source_ext_id"),
    )
    op.create_index("ix_weather_alerts_severity", "weather_alerts", ["severity"])
    op.create_index("ix_weather_alerts_district", "weather_alerts", ["district"])
    op.create_index("ix_weather_alerts_state", "weather_alerts", ["state"])
    op.create_index("ix_weather_alerts_valid_until", "weather_alerts", ["valid_until"])
    op.create_index("ix_weather_alerts_status", "weather_alerts", ["status"])

    op.create_table(
        "cyclone_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("external_event_id", sa.String(120), nullable=False),
        sa.Column("storm_name", sa.String(160), nullable=False),
        sa.Column("classification", sa.String(120), nullable=True),
        sa.Column("movement_direction", sa.String(120), nullable=True),
        sa.Column("affected_regions", sa.Text(), nullable=True),
        sa.Column("bulletin_summary", sa.Text(), nullable=True),
        sa.Column("uncertainty_cone_geojson", sa.JSON(), nullable=True),
        sa.Column("wind_warning_geojson", sa.JSON(), nullable=True),
        sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_bulletin_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "external_event_id", name="uq_cyclone_src_ext_id"),
    )
    op.create_index("ix_cyclone_events_status", "cyclone_events", ["status"])

    op.create_table(
        "cyclone_track_points",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cyclone_id", sa.Integer(), sa.ForeignKey("cyclone_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("point_type", sa.String(30), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wind_speed", sa.Float(), nullable=True),
        sa.Column("pressure_hpa", sa.Float(), nullable=True),
        sa.Column("category", sa.String(80), nullable=True),
        sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cyclone_track_points_cyclone_id", "cyclone_track_points", ["cyclone_id"])
    op.create_index("ix_cyclone_track_points_timestamp", "cyclone_track_points", ["timestamp"])

    op.create_table(
        "radar_frames",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider", sa.String(60), nullable=False),
        sa.Column("frame_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tile_path", sa.String(500), nullable=False),
        sa.Column("tile_url_template", sa.String(600), nullable=False),
        sa.Column("frame_type", sa.String(30), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "frame_timestamp", "frame_type", name="uq_radar_provider_ts_type"),
    )
    op.create_index("ix_radar_frames_provider", "radar_frames", ["provider"])
    op.create_index("ix_radar_frames_frame_timestamp", "radar_frames", ["frame_timestamp"])

    op.create_table(
        "ml_models",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("version", sa.String(60), nullable=False),
        sa.Column("algorithm", sa.String(80), nullable=False),
        sa.Column("forecast_horizon_hours", sa.Integer(), nullable=False),
        sa.Column("training_dataset", sa.String(300), nullable=False),
        sa.Column("training_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evaluation_metrics_json", sa.JSON(), nullable=False),
        sa.Column("feature_columns_json", sa.JSON(), nullable=True),
        sa.Column("model_path", sa.String(500), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_name", "version", name="uq_ml_model_name_ver"),
    )

    op.create_table(
        "ml_predictions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("model_id", sa.Integer(), sa.ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("prediction_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("interval_label", sa.String(80), nullable=False),
        sa.Column("predicted_rainfall", sa.Float(), nullable=False),
        sa.Column("prediction_interval_low", sa.Float(), nullable=True),
        sa.Column("prediction_interval_high", sa.Float(), nullable=True),
        sa.Column("model_metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_predictions_model_id", "ml_predictions", ["model_id"])
    op.create_index("ix_ml_predictions_generated_at", "ml_predictions", ["generated_at"])

    op.create_table(
        "anomaly_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("location_name", sa.String(160), nullable=False),
        sa.Column("metric", sa.String(60), nullable=False),
        sa.Column("observed_value", sa.Float(), nullable=False),
        sa.Column("expected_value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False),
        sa.Column("anomaly_score", sa.Float(), nullable=False),
        sa.Column("severity_label", sa.String(30), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("method", sa.String(80), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_anomaly_events_location_name", "anomaly_events", ["location_name"])
    op.create_index("ix_anomaly_events_metric", "anomaly_events", ["metric"])
    op.create_index("ix_anomaly_events_detected_at", "anomaly_events", ["detected_at"])

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("profile_key", sa.String(80), nullable=False),
        sa.Column("default_location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("preferred_units", sa.JSON(), nullable=False),
        sa.Column("notification_preferences", sa.JSON(), nullable=False),
        sa.Column("demo_mode", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_key"),
    )

    op.create_table(
        "ingestion_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_name", sa.String(80), nullable=False),
        sa.Column("job_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("records_processed", sa.Integer(), nullable=False),
        sa.Column("records_rejected", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingestion_logs_provider_name", "ingestion_logs", ["provider_name"])
    op.create_index("ix_ingestion_logs_created_at", "ingestion_logs", ["created_at"])


def downgrade() -> None:
    for table in [
        "ingestion_logs",
        "user_preferences",
        "anomaly_events",
        "ml_predictions",
        "ml_models",
        "radar_frames",
        "cyclone_track_points",
        "cyclone_events",
        "weather_alerts",
        "weather_forecasts",
        "weather_observations",
        "weather_sources",
        "locations",
    ]:
        op.drop_table(table)
