"""SQLAlchemy ORM models for all RAINCAST weather, storm, alert, ML, and telemetry tables."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time_utils import utc_now
from app.database.session import Base


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    state: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_type: Mapped[str] = mapped_column(String(40), nullable=False, default="city")
    imd_station_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    imd_district_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("ix_locations_coords", "latitude", "longitude"),
        UniqueConstraint("name", "latitude", "longitude", name="uq_location_name_coords"),
    )


class WeatherSource(Base):
    __tablename__ = "weather_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    license_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="UNAVAILABLE")
    status_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_failure_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class WeatherObservation(Base):
    """Measured physical weather observations ONLY (e.g., IMD current_wx / aws_data)."""

    __tablename__ = "weather_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    feels_like: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_direction: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_gust: Mapped[float | None] = mapped_column(Float, nullable=True)
    precipitation: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_24h: Mapped[float | None] = mapped_column(Float, nullable=True)
    cloud_cover: Mapped[float | None] = mapped_column(Float, nullable=True)
    uv_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    solar_radiation: Mapped[float | None] = mapped_column(Float, nullable=True)
    visibility: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_status: Mapped[str] = mapped_column(String(30), nullable=False, default="VALID")
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_obs_loc_time", "location_id", "observed_at"),
        Index("ix_obs_source_time", "source_id", "observed_at"),
        UniqueConstraint("location_id", "source_id", "observed_at", name="uq_obs_loc_src_time"),
    )


class WeatherForecast(Base):
    """Numerical weather model / agency forecast records."""

    __tablename__ = "weather_forecasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    forecast_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    horizon_type: Mapped[str] = mapped_column(String(20), nullable=False, default="hourly")  # hourly|daily|current_model
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    feels_like: Mapped[float | None] = mapped_column(Float, nullable=True)
    precipitation_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    precipitation: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_direction: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_gust: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure: Mapped[float | None] = mapped_column(Float, nullable=True)
    cloud_cover: Mapped[float | None] = mapped_column(Float, nullable=True)
    uv_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    solar_radiation: Mapped[float | None] = mapped_column(Float, nullable=True)
    weather_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality_status: Mapped[str] = mapped_column(String(30), nullable=False, default="VALID")
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_fc_loc_for", "location_id", "forecast_for"),
        Index("ix_fc_source_horizon", "source_id", "horizon_type"),
        UniqueConstraint(
            "location_id", "source_id", "forecast_for", "horizon_type", name="uq_fc_loc_src_for_horizon"
        ),
    )


class WeatherAlert(Base):
    """Official weather warnings published by authorized agencies (e.g., IMD)."""

    __tablename__ = "weather_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False)
    external_alert_id: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    warning_category: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # GREEN|YELLOW|ORANGE|RED|UNKNOWN
    district: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    geometry_geojson: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    official_source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active", index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("source_id", "external_alert_id", name="uq_alert_source_ext_id"),
    )


class CycloneEvent(Base):
    __tablename__ = "cyclone_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id", ondelete="CASCADE"), nullable=False)
    external_event_id: Mapped[str] = mapped_column(String(120), nullable=False)
    storm_name: Mapped[str] = mapped_column(String(160), nullable=False)
    classification: Mapped[str | None] = mapped_column(String(120), nullable=True)
    movement_direction: Mapped[str | None] = mapped_column(String(120), nullable=True)
    affected_regions: Mapped[str | None] = mapped_column(Text, nullable=True)
    bulletin_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    uncertainty_cone_geojson: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    wind_warning_geojson: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    last_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    source_bulletin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active", index=True)

    track_points: Mapped[list["CycloneTrackPoint"]] = relationship(
        back_populates="cyclone", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("source_id", "external_event_id", name="uq_cyclone_src_ext_id"),
    )


class CycloneTrackPoint(Base):
    __tablename__ = "cyclone_track_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cyclone_id: Mapped[int] = mapped_column(ForeignKey("cyclone_events.id", ondelete="CASCADE"), nullable=False, index=True)
    point_type: Mapped[str] = mapped_column(String(30), nullable=False)  # OBSERVED | OFFICIAL_FORECAST
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure_hpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    source_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    cyclone: Mapped[CycloneEvent] = relationship(back_populates="track_points")


class RadarFrame(Base):
    __tablename__ = "radar_frames"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    frame_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    tile_path: Mapped[str] = mapped_column(String(500), nullable=False)
    tile_url_template: Mapped[str] = mapped_column(String(600), nullable=False)
    frame_type: Mapped[str] = mapped_column(String(30), nullable=False, default="past")  # past | nowcast
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("provider", "frame_timestamp", "frame_type", name="uq_radar_provider_ts_type"),
    )


class MLModel(Base):
    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(60), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    forecast_horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    training_dataset: Mapped[str] = mapped_column(String(300), nullable=False)
    training_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    evaluation_metrics_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    feature_columns_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    model_path: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")

    __table_args__ = (
        UniqueConstraint("model_name", "version", name="uq_ml_model_name_ver"),
    )


class MLPrediction(Base):
    __tablename__ = "ml_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_id: Mapped[int] = mapped_column(ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False, index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id", ondelete="SET NULL"), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    prediction_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    interval_label: Mapped[str] = mapped_column(String(80), nullable=False, default="Next 24 hours")
    predicted_rainfall: Mapped[float] = mapped_column(Float, nullable=False)
    prediction_interval_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    prediction_interval_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class AnomalyEvent(Base):
    __tablename__ = "anomaly_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id", ondelete="SET NULL"), nullable=True)
    location_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    metric: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    expected_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    severity_label: Mapped[str] = mapped_column(String(30), nullable=False, default="unusual")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    data_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    method: Mapped[str] = mapped_column(String(80), nullable=False)
    details_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_key: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, default="default")
    default_location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id", ondelete="SET NULL"), nullable=True)
    preferred_units: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    notification_preferences: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    demo_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    job_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # SUCCESS | FAILED | SKIPPED
    records_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
