"""Pydantic v2 schemas enforcing strict separation of OBSERVATION, FORECAST, AI_PREDICTION, OFFICIAL_WARNING."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class DataType(str, Enum):
    OBSERVATION = "OBSERVATION"
    FORECAST = "FORECAST"
    AI_PREDICTION = "AI_PREDICTION"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"
    RADAR = "RADAR"


class ProviderStatus(str, Enum):
    CONNECTED = "CONNECTED"
    DELAYED = "DELAYED"
    UNAVAILABLE = "UNAVAILABLE"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    INVALID_RESPONSE = "INVALID_RESPONSE"


class QualityStatus(str, Enum):
    VALID = "VALID"
    PARTIAL = "PARTIAL"
    STALE = "STALE"
    INVALID = "INVALID"
    UNAVAILABLE = "UNAVAILABLE"


class MetricReading(BaseModel):
    value: float | str | None = None
    unit: str
    data_type: DataType
    source_name: str
    availability: Literal["available", "unavailable"] = "available"
    updated_at: datetime | None = None
    note: str | None = None


class SourceMetadata(BaseModel):
    source_name: str
    source_type: DataType
    source_url: str
    attribution: str
    fetched_at: datetime | None = None
    observed_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    quality_status: QualityStatus = QualityStatus.VALID
    is_stale: bool = False
    stale_message: str | None = None
    raw_source_reference: str | None = None
    wind_direction_convention: str = "FROM (meteorological convention: degrees from North from which the wind blows)"


class LocationResponse(BaseModel):
    id: int | None = None
    name: str
    state: str | None = None
    district: str | None = None
    country: str = "India"
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_type: str = "city"
    imd_station_id: str | None = None


class CurrentWeatherResponse(BaseModel):
    location: LocationResponse
    # Separate blocks — never mixed!
    observation: dict[str, Any] | None = None
    observation_status: str = "No authorized station observation available (IMD API credentials required)."
    forecast_current: dict[str, Any] | None = None
    metrics: dict[str, MetricReading] = Field(default_factory=dict)
    weather_description: str | None = None
    weather_code: int | None = None
    sunrise: str | None = None
    sunset: str | None = None
    daylight_duration_seconds: float | None = None
    rainfall_last_24h_mm: float | None = None
    rainfall_24h_data_type: DataType | None = None
    source: SourceMetadata
    data_type: DataType
    units: dict[str, str] = Field(
        default_factory=lambda: {
            "temperature": "°C",
            "humidity": "%",
            "pressure": "hPa",
            "wind_speed": "km/h",
            "wind_direction": "°",
            "precipitation": "mm",
            "cloud_cover": "%",
            "solar_radiation": "W/m²",
            "visibility": "km",
        }
    )
    demo_mode: bool = False
    demo_banner: str | None = None


class HourlyForecastItem(BaseModel):
    timestamp: datetime
    timestamp_ist: str
    temperature: float | None = None
    humidity: float | None = None
    precipitation_probability: float | None = None
    precipitation: float | None = None
    rain: float | None = None
    showers: float | None = None
    cloud_cover: float | None = None
    wind_speed: float | None = None
    wind_direction: float | None = None
    wind_compass: str | None = None
    wind_gust: float | None = None
    uv_index: float | None = None
    solar_radiation: float | None = None
    pressure: float | None = None
    weather_code: int | None = None


class HourlyForecastResponse(BaseModel):
    location: LocationResponse
    data_type: DataType = DataType.FORECAST
    source: SourceMetadata
    items: list[HourlyForecastItem]
    units: dict[str, str]


class DailyForecastItem(BaseModel):
    date: str
    temperature_max: float | None = None
    temperature_min: float | None = None
    precipitation_sum: float | None = None
    precipitation_probability_max: float | None = None
    wind_speed_max: float | None = None
    wind_gust_max: float | None = None
    sunrise: str | None = None
    sunset: str | None = None
    daylight_duration_seconds: float | None = None
    uv_index_max: float | None = None
    weather_code: int | None = None
    weather_description: str | None = None


class DailyForecastResponse(BaseModel):
    location: LocationResponse
    data_type: DataType = DataType.FORECAST
    source: SourceMetadata
    items: list[DailyForecastItem]
    units: dict[str, str]


class HistoricalPoint(BaseModel):
    timestamp: str
    temperature_max: float | None = None
    temperature_min: float | None = None
    temperature_mean: float | None = None
    precipitation_sum: float | None = None
    wind_speed_max: float | None = None
    humidity_mean: float | None = None
    pressure_mean: float | None = None
    solar_radiation_sum: float | None = None
    is_missing: bool = False


class HistoricalWeatherResponse(BaseModel):
    location: LocationResponse
    data_type: DataType = DataType.OBSERVATION
    dataset_note: str
    start_date: str
    end_date: str
    missing_days_count: int = 0
    total_days: int = 0
    source: SourceMetadata
    items: list[HistoricalPoint]


class RadarFrameResponse(BaseModel):
    frame_timestamp: datetime
    frame_timestamp_ist: str
    unix_time: int
    tile_path: str
    tile_url_template: str
    frame_type: Literal["past", "nowcast"] = "past"


class RadarResponse(BaseModel):
    available: bool
    message: str | None = None
    provider: str = "rainviewer"
    host: str | None = None
    max_zoom: int = 7
    color_scheme: str = "Universal Blue (ID 2)"
    nowcast_supported: bool = False
    nowcast_note: str = (
        "RainViewer's free public API provides past radar frames only (~2 hours). "
        "Future nowcast frames and satellite IR are discontinued on the public tier."
    )
    fetched_at: datetime | None = None
    is_stale: bool = False
    attribution: str = "Weather data by RainViewer"
    frames: list[RadarFrameResponse] = Field(default_factory=list)


class AlertResponse(BaseModel):
    id: int | None = None
    external_alert_id: str
    title: str
    warning_category: str | None = None
    description: str
    severity: Literal["GREEN", "YELLOW", "ORANGE", "RED", "UNKNOWN"]
    district: str | None = None
    state: str | None = None
    issued_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    geometry_geojson: dict[str, Any] | None = None
    official_source_url: str | None = None
    status: str = "active"
    source_name: str
    data_type: DataType = DataType.OFFICIAL_WARNING
    fetched_at: datetime | None = None


class AlertListResponse(BaseModel):
    provider_status: ProviderStatus
    message: str | None = None
    data_type: DataType = DataType.OFFICIAL_WARNING
    disclaimer: str = (
        "RAINCAST is an informational monitoring platform, not an emergency warning authority. "
        "Follow official IMD, NDMA, and SDMA advisories for safety decisions."
    )
    total: int
    items: list[AlertResponse]


class CycloneTrackPointResponse(BaseModel):
    point_type: Literal["OBSERVED", "OFFICIAL_FORECAST"]
    latitude: float
    longitude: float
    timestamp: datetime
    timestamp_ist: str
    wind_speed: float | None = None
    pressure_hpa: float | None = None
    category: str | None = None
    source_timestamp: datetime | None = None


class CycloneResponse(BaseModel):
    id: int | None = None
    external_event_id: str
    storm_name: str
    classification: str | None = None
    movement_direction: str | None = None
    affected_regions: str | None = None
    bulletin_summary: str | None = None
    last_updated_at: datetime
    source_bulletin_url: str | None = None
    source_agency: str = "India Meteorological Department (IMD)"
    status: str = "active"
    uncertainty_cone_geojson: dict[str, Any] | None = None
    wind_warning_geojson: dict[str, Any] | None = None
    track_points: list[CycloneTrackPointResponse] = Field(default_factory=list)
    data_type: DataType = DataType.OFFICIAL_WARNING
    freshness_label: str = "unknown"


class ActiveStormsResponse(BaseModel):
    provider_status: ProviderStatus
    message: str
    disclaimer: str = (
        "Track positions, forecast paths, and uncertainty cones are displayed strictly as supplied "
        "by official agencies. RAINCAST does not extrapolate cyclone tracks or draw synthetic cones."
    )
    storms: list[CycloneResponse] = Field(default_factory=list)


class RainfallPredictRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_name: str | None = None
    temperature: float | None = Field(default=None, ge=-60, le=65)
    humidity: float | None = Field(default=None, ge=0, le=100)
    wind_speed: float | None = Field(default=None, ge=0, le=400)
    wind_direction: float | None = Field(default=None, ge=0, le=360)
    pressure: float | None = Field(default=None, ge=850, le=1100)
    cloud_cover: float | None = Field(default=None, ge=0, le=100)
    previous_rainfall_24h: float | None = Field(default=None, ge=0, le=2000)
    model_name: str | None = None


class RainfallPredictResponse(BaseModel):
    data_type: DataType = DataType.AI_PREDICTION
    disclaimer: str = "Experimental AI rainfall prediction — not an official forecast."
    prediction_id: int | None = None
    predicted_rainfall_mm: float
    interval_label: str
    prediction_for: datetime
    prediction_for_ist: str
    prediction_interval_low_mm: float | None = None
    prediction_interval_high_mm: float | None = None
    uncertainty_method: str | None = None
    model_name: str
    model_version: str
    algorithm: str
    last_training_date: datetime | None = None
    evaluation_metrics: dict[str, Any]
    inputs_used: dict[str, Any]
    input_source_note: str


class MLModelSummary(BaseModel):
    id: int
    model_name: str
    version: str
    algorithm: str
    forecast_horizon_hours: int
    training_dataset: str
    training_date: datetime
    evaluation_metrics_json: dict[str, Any]
    feature_columns_json: list[str] | None = None
    status: str


class AnomalyResponse(BaseModel):
    id: int | None = None
    location_name: str
    metric: str
    observed_value: float
    expected_value: float
    unit: str
    anomaly_score: float
    severity_label: str
    label: str = "Unusual weather pattern (data anomaly)"
    detected_at: datetime
    data_timestamp: datetime | None = None
    method: str
    details_json: dict[str, Any] | None = None
    note: str = "Statistical data anomaly check — does not predict cyclone formation."


class ProviderHealthResponse(BaseModel):
    provider_name: str
    display_name: str
    source_type: str
    status: ProviderStatus
    status_message: str | None = None
    source_url: str
    attribution: str
    license_note: str | None = None
    last_success_at: datetime | None = None
    last_failure_at: datetime | None = None
    is_stale: bool = False
    setup_required: bool = False
    setup_steps: list[str] = Field(default_factory=list)


class UserPreferenceUpdate(BaseModel):
    default_location_id: int | None = None
    preferred_units: dict[str, str] | None = None
    notification_preferences: dict[str, Any] | None = None
    demo_mode: bool | None = None
