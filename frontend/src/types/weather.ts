export type DataType =
  | "OBSERVATION"
  | "FORECAST"
  | "AI_PREDICTION"
  | "OFFICIAL_WARNING"
  | "RADAR";

export type ProviderStatus =
  | "CONNECTED"
  | "DELAYED"
  | "UNAVAILABLE"
  | "AUTH_REQUIRED"
  | "INVALID_RESPONSE";

export type NavSection =
  | "overview"
  | "live-map"
  | "rainfall"
  | "wind"
  | "solar"
  | "storms"
  | "alerts"
  | "news"
  | "predictions"
  | "analytics"
  | "sources"
  | "settings";

export interface LocationItem {
  id?: number;
  name: string;
  state?: string | null;
  district?: string | null;
  country?: string;
  latitude: number;
  longitude: number;
  location_type?: string;
  imd_station_id?: string | null;
  source?: string;
}

export interface MetricReading {
  value: number | string | null;
  unit: string;
  data_type: DataType;
  source_name: string;
  availability: "available" | "unavailable";
  updated_at?: string | null;
  note?: string | null;
}

export interface SourceMetadata {
  source_name: string;
  source_type: DataType;
  source_url: string;
  attribution: string;
  fetched_at?: string | null;
  observed_at?: string | null;
  quality_status: string;
  is_stale: boolean;
  stale_message?: string | null;
  wind_direction_convention?: string;
}

export interface CurrentWeatherResponse {
  location: LocationItem;
  observation: Record<string, unknown> | null;
  observation_status: string;
  forecast_current: Record<string, number | string | null> | null;
  metrics: Record<string, MetricReading>;
  weather_description?: string | null;
  weather_code?: number | null;
  sunrise?: string | null;
  sunset?: string | null;
  daylight_duration_seconds?: number | null;
  rainfall_last_24h_mm?: number | null;
  rainfall_24h_data_type?: DataType | null;
  source: SourceMetadata;
  data_type: DataType;
  demo_mode?: boolean;
  demo_banner?: string | null;
}

export interface HourlyItem {
  timestamp: string;
  timestamp_ist: string;
  temperature: number | null;
  humidity: number | null;
  precipitation_probability: number | null;
  precipitation: number | null;
  rain?: number | null;
  showers?: number | null;
  cloud_cover: number | null;
  wind_speed: number | null;
  wind_direction: number | null;
  wind_compass?: string | null;
  wind_gust: number | null;
  uv_index: number | null;
  solar_radiation: number | null;
  pressure: number | null;
  visibility?: number | null;
  weather_code?: number | null;
}

export interface DailyItem {
  date: string;
  temperature_max: number | null;
  temperature_min: number | null;
  precipitation_sum: number | null;
  precipitation_probability_max: number | null;
  wind_speed_max: number | null;
  wind_gust_max: number | null;
  sunrise: string | null;
  sunset: string | null;
  daylight_duration_seconds: number | null;
  uv_index_max: number | null;
  weather_code?: number | null;
  weather_description?: string | null;
}

export interface RadarFrame {
  frame_timestamp: string;
  frame_timestamp_ist: string;
  unix_time: number;
  tile_path: string;
  tile_url_template: string;
  frame_type: "past" | "nowcast";
}

export interface RadarResponse {
  available: boolean;
  message?: string | null;
  provider: string;
  host?: string | null;
  max_zoom: number;
  color_scheme: string;
  nowcast_supported: boolean;
  nowcast_note: string;
  fetched_at?: string | null;
  is_stale: boolean;
  attribution: string;
  frames: RadarFrame[];
}

export interface AlertItem {
  id?: number;
  external_alert_id: string;
  title: string;
  warning_category?: string | null;
  description: string;
  severity: "GREEN" | "YELLOW" | "ORANGE" | "RED" | "UNKNOWN";
  district?: string | null;
  state?: string | null;
  issued_at?: string | null;
  valid_from?: string | null;
  valid_until?: string | null;
  geometry_geojson?: Record<string, unknown> | null;
  official_source_url?: string | null;
  status: string;
  source_name: string;
  data_type: DataType;
}

export interface AlertListResponse {
  provider_status: ProviderStatus;
  message?: string | null;
  data_type: DataType;
  disclaimer: string;
  total: number;
  items: AlertItem[];
}

export interface CycloneTrackPoint {
  point_type: "OBSERVED" | "OFFICIAL_FORECAST";
  latitude: number;
  longitude: number;
  timestamp: string;
  timestamp_ist: string;
  wind_speed?: number | null;
  pressure_hpa?: number | null;
  category?: string | null;
}

export interface CycloneItem {
  id?: number;
  external_event_id: string;
  storm_name: string;
  classification?: string | null;
  movement_direction?: string | null;
  affected_regions?: string | null;
  bulletin_summary?: string | null;
  last_updated_at: string;
  source_bulletin_url?: string | null;
  source_agency: string;
  status: string;
  uncertainty_cone_geojson?: GeoJSON.GeoJSON | null;
  wind_warning_geojson?: GeoJSON.GeoJSON | null;
  track_points: CycloneTrackPoint[];
  freshness_label: string;
}

export interface ActiveStormsResponse {
  provider_status: ProviderStatus;
  message: string;
  disclaimer: string;
  storms: CycloneItem[];
}

export interface ProviderHealth {
  provider_name: string;
  display_name: string;
  source_type: string;
  status: ProviderStatus;
  status_message?: string | null;
  source_url: string;
  attribution: string;
  license_note?: string | null;
  last_success_at?: string | null;
  last_failure_at?: string | null;
  is_stale: boolean;
  setup_required: boolean;
  setup_steps: string[];
}

export interface MLModelItem {
  id: number;
  model_name: string;
  version: string;
  algorithm: string;
  forecast_horizon_hours: number;
  training_dataset: string;
  training_date: string;
  evaluation_metrics_json: Record<string, number | null>;
  feature_columns_json?: string[];
  status: string;
}

export interface PredictionResult {
  data_type: DataType;
  disclaimer: string;
  prediction_id?: number;
  predicted_rainfall_mm: number;
  interval_label: string;
  prediction_for: string;
  prediction_for_ist: string;
  prediction_interval_low_mm?: number | null;
  prediction_interval_high_mm?: number | null;
  uncertainty_method?: string | null;
  model_name: string;
  model_version: string;
  algorithm: string;
  last_training_date?: string | null;
  evaluation_metrics: Record<string, number | null>;
  inputs_used: Record<string, number>;
  input_source_note: string;
}

export interface AnomalyItem {
  location_name: string;
  metric: string;
  observed_value: number;
  expected_value: number;
  unit: string;
  anomaly_score: number;
  severity_label: string;
  label: string;
  detected_at: string;
  data_timestamp?: string | null;
  method: string;
  details_json?: Record<string, unknown>;
}
