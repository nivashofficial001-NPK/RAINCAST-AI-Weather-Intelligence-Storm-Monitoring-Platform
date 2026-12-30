"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Typed environment settings with safe defaults for local development."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    app_name: str = "RAINCAST"
    app_version: str = "1.0.0"
    app_timezone: str = "Asia/Kolkata"
    app_debug: bool = False
    log_level: str = "INFO"
    demo_mode: bool = False

    # Default location (Chennai, Tamil Nadu)
    default_latitude: float = 13.0827
    default_longitude: float = 80.2707
    default_location_name: str = "Chennai"
    default_state: str = "Tamil Nadu"
    default_district: str = "Chennai"

    # Database
    database_url: str = Field(default=f"sqlite:///{(BACKEND_ROOT / 'raincast.db').as_posix()}")

    # Security & CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://localhost:8080"
    rate_limit_per_minute: int = 120
    trust_proxy_headers: bool = False

    # India Meteorological Department (IMD) API
    imd_access_mode: Literal["disabled", "jwt_and_key", "bearer_jwt", "api_key"] = "disabled"
    imd_base_url: str = "https://api.imd.gov.in"
    imd_api_token: str = ""
    imd_api_key: str = ""
    imd_api_key_header: str = "x-api-key"
    imd_current_wx_path: str = "/api/v1/current_wx"
    imd_city_forecast_path: str = "/api/v1/cityforecast"
    imd_city_forecast_loc_path: str = "/api/v1/cityforecastloc"
    imd_district_nowcast_path: str = "/api/v1/districtnowcast"
    imd_district_warning_path: str = "/api/v1/districtwarning"
    imd_district_rainfall_path: str = "/api/v1/districtrainfall"
    imd_aws_data_path: str = "/api/v1/aws_data"
    imd_cyclone_track_path: str = "/api/v1/cyclonetrack"
    imd_cyclone_wind_path: str = "/api/v1/cyclonewind"
    imd_cyclone_cone_path: str = "/api/v1/cyclonecone"
    imd_radar_path: str = "/api/v1/radar"
    imd_lightning_path: str = "/api/v1/lightning"
    imd_sunmoon_path: str = "/api/v1/sunmoon"

    # Open-Meteo (free non-commercial tier, CC BY 4.0)
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    open_meteo_archive_url: str = "https://archive-api.open-meteo.com/v1/archive"

    # RainViewer public radar API
    rainviewer_metadata_url: str = "https://api.rainviewer.com/public/weather-maps.json"

    # Cache TTLs (seconds) & staleness thresholds (minutes)
    weather_cache_ttl: int = 900
    forecast_cache_ttl: int = 1800
    alert_cache_ttl: int = 300
    cyclone_cache_ttl: int = 300
    radar_cache_ttl: int = 300
    geocoding_cache_ttl: int = 3600
    stale_weather_minutes: int = 60
    stale_radar_minutes: int = 30
    stale_alert_minutes: int = 30

    # Background scheduler
    scheduler_enabled: bool = True
    weather_refresh_minutes: int = 15
    alert_refresh_minutes: int = 10
    cyclone_refresh_minutes: int = 10
    radar_refresh_minutes: int = 5

    # HTTP client
    http_timeout_seconds: float = 12.0
    http_max_retries: int = 3

    # ML paths
    ml_models_dir: str = str(PROJECT_ROOT / "ml" / "models")
    ml_reports_dir: str = str(PROJECT_ROOT / "ml" / "reports")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def imd_configured(self) -> bool:
        if self.imd_access_mode == "disabled":
            return False
        if self.imd_access_mode == "jwt_and_key":
            return bool(self.imd_api_token and self.imd_api_key)
        if self.imd_access_mode == "bearer_jwt":
            return bool(self.imd_api_token)
        if self.imd_access_mode == "api_key":
            return bool(self.imd_api_key)
        return False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton settings instance."""
    return Settings()
