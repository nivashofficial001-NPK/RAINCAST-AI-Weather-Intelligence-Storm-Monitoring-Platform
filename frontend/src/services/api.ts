import type {
  ActiveStormsResponse,
  AlertListResponse,
  AnomalyItem,
  CurrentWeatherResponse,
  DailyItem,
  HourlyItem,
  LocationItem,
  MLModelItem,
  PredictionResult,
  ProviderHealth,
  RadarResponse,
  SourceMetadata,
} from "../types/weather";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      msg = body.detail || body.message || msg;
    } catch {
      // ignore parse failure
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getLocations: () => request<LocationItem[]>("/locations"),

  searchLocations: (q: string) =>
    request<{ query: string; results: LocationItem[]; attribution: string }>(
      `/locations/search?q=${encodeURIComponent(q)}`
    ),

  getCurrentWeather: (lat: number, lon: number, name?: string, refresh = false) =>
    request<CurrentWeatherResponse>(
      `/weather/current?lat=${lat}&lon=${lon}${name ? `&name=${encodeURIComponent(name)}` : ""}${
        refresh ? "&refresh=true" : ""
      }`
    ),

  getHourlyForecast: (lat: number, lon: number, hours = 48) =>
    request<{
      location: LocationItem;
      data_type: string;
      source: SourceMetadata;
      items: HourlyItem[];
    }>(`/weather/forecast/hourly?lat=${lat}&lon=${lon}&hours=${hours}`),

  getDailyForecast: (lat: number, lon: number) =>
    request<{
      location: LocationItem;
      data_type: string;
      source: SourceMetadata;
      items: DailyItem[];
    }>(`/weather/forecast/daily?lat=${lat}&lon=${lon}`),

  getRadar: (refresh = false) =>
    request<RadarResponse>(`/map/rain-radar${refresh ? "?refresh=true" : ""}`),

  getWindSamples: () =>
    request<{
      convention: string;
      data_type: string;
      note: string;
      samples: Array<{
        location_id: number;
        name: string;
        state?: string;
        latitude: number;
        longitude: number;
        wind_speed_kmh: number;
        wind_direction_from_deg: number;
        wind_compass: string;
        wind_gust_kmh: number | null;
        timestamp_ist: string;
      }>;
    }>("/map/wind-data"),

  getWarningPolygons: () =>
    request<GeoJSON.FeatureCollection>("/map/warning-polygons"),

  getActiveStorms: () => request<ActiveStormsResponse>("/storms/active"),

  getAlerts: (params?: { state?: string; district?: string; severity?: string; warning_type?: string; status?: string }) => {
    const sp = new URLSearchParams();
    if (params?.state) sp.set("state", params.state);
    if (params?.district) sp.set("district", params.district);
    if (params?.severity) sp.set("severity", params.severity);
    if (params?.warning_type) sp.set("warning_type", params.warning_type);
    if (params?.status) sp.set("status", params.status);
    const qs = sp.toString();
    return request<AlertListResponse>(`/alerts${qs ? `?${qs}` : ""}`);
  },

  getBulletins: () =>
    request<{
      feed_type: string;
      note: string;
      items: Array<{
        id: string;
        headline: string;
        agency: string;
        category: string;
        region: string;
        source_url: string;
        summary: string;
        note: string;
      }>;
    }>("/bulletins"),

  getMLModels: () => request<MLModelItem[]>("/ai/models"),

  predictRainfall: (payload: {
    latitude: number;
    longitude: number;
    location_name?: string;
    temperature?: number;
    humidity?: number;
    wind_speed?: number;
    wind_direction?: number;
    pressure?: number;
    cloud_cover?: number;
    previous_rainfall_24h?: number;
    model_name?: string;
  }) =>
    request<PredictionResult>("/ai/rainfall/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getPredictionHistory: () =>
    request<{
      data_type: string;
      disclaimer: string;
      items: Array<{
        id: number;
        generated_at: string;
        prediction_for: string;
        interval_label: string;
        predicted_rainfall_mm: number;
        prediction_interval_low_mm?: number | null;
        prediction_interval_high_mm?: number | null;
        metadata?: Record<string, unknown>;
      }>;
    }>("/ai/predictions/history"),

  getAnomalies: (lat: number, lon: number) =>
    request<{
      location: string;
      methods: string[];
      disclaimer: string;
      total: number;
      items: AnomalyItem[];
    }>(`/ai/anomalies?lat=${lat}&lon=${lon}`),

  getHistoricalComparison: (lat: number, lon: number, startDate: string, endDate: string) =>
    request<{
      location: string;
      start_date: string;
      end_date: string;
      missing_days_count: number;
      total_days: number;
      dataset_limitations: string;
      seasonal: Array<{
        season: string;
        days: number;
        rainfall_mm: number;
        avg_temperature_c: number | null;
      }>;
      daily: Array<{
        timestamp: string;
        temperature_max: number | null;
        temperature_min: number | null;
        temperature_mean: number | null;
        precipitation_sum: number | null;
        wind_speed_max: number | null;
        humidity_mean: number | null;
        pressure_mean: number | null;
        is_missing: boolean;
      }>;
    }>(
      `/analytics/historical-comparison?lat=${lat}&lon=${lon}&start_date=${startDate}&end_date=${endDate}`
    ),

  getRainfallAnalytics: (lat: number, lon: number, startDate: string, endDate: string) =>
    request<{
      location: string;
      total_rainfall_mm: number;
      rainy_days: number;
      missing_days_count: number;
      monthly: Array<{
        month: string;
        rainfall_mm: number;
        rainy_days: number;
        missing_days: number;
      }>;
    }>(`/analytics/rainfall?lat=${lat}&lon=${lon}&start_date=${startDate}&end_date=${endDate}`),

  getProviderHealth: () =>
    request<{ providers: ProviderHealth[]; checked_at: string }>("/health/providers"),

  getDatabaseHealth: () =>
    request<{ status: string; dialect: string; is_sqlite_dev_fallback?: boolean }>(
      "/health/database"
    ),

  getSettings: () =>
    request<{
      default_location_id: number | null;
      preferred_units: Record<string, string>;
      notification_preferences: Record<string, unknown>;
      demo_mode: boolean;
      refresh_intervals_minutes: Record<string, number>;
      timezone: string;
    }>("/settings"),

  updateSettings: (payload: {
    default_location_id?: number;
    preferred_units?: Record<string, string>;
    notification_preferences?: Record<string, unknown>;
    demo_mode?: boolean;
  }) =>
    request<Record<string, unknown>>("/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  eventsUrl: `${API_BASE}/events`,
};
