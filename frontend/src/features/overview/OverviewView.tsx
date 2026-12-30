import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Cloud,
  CloudRain,
  Droplets,
  Eye,
  Gauge,
  RefreshCw,
  Sun,
  Thermometer,
  Wind,
  Sunrise,
  Sunset,
  AlertTriangle,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { DataTypeBadge, SeverityBadge } from "../../components/Badges";
import { LoadingPanel, MetricCard, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { LiveMapView } from "../live-map/LiveMapView";
import { formatDurationSeconds, formatIST } from "../../utils/format";

export const OverviewView: React.FC = () => {
  const { selectedLocation, setActiveSection } = useAppStore();
  const { latitude, longitude, name } = selectedLocation;

  const currentQ = useQuery({
    queryKey: ["weather-current", latitude, longitude],
    queryFn: () => api.getCurrentWeather(latitude, longitude, name),
    refetchInterval: 10 * 60 * 1000,
  });

  const hourlyQ = useQuery({
    queryKey: ["weather-hourly", latitude, longitude],
    queryFn: () => api.getHourlyForecast(latitude, longitude, 36),
  });

  const alertsQ = useQuery({
    queryKey: ["alerts-active"],
    queryFn: () => api.getAlerts({ status: "active" }),
  });

  const bulletinsQ = useQuery({
    queryKey: ["bulletins"],
    queryFn: () => api.getBulletins(),
  });

  if (currentQ.isLoading) return <LoadingPanel label={`Loading weather for ${name}...`} />;
  if (currentQ.isError || !currentQ.data) {
    return (
      <NoticeBanner variant="danger" title="Unable to reach backend API">
        {currentQ.error instanceof Error ? currentQ.error.message : "Check that FastAPI is running on port 8000."}
      </NoticeBanner>
    );
  }

  const w = currentQ.data;
  const chartData = (hourlyQ.data?.items || []).slice(0, 24).map((h) => ({
    time: formatIST(h.timestamp, { timeOnly: true }),
    temp: h.temperature,
    rain: h.precipitation,
    prob: h.precipitation_probability,
    wind: h.wind_speed,
  }));

  return (
    <div className="space-y-5">
      <SectionHeader
        title={`${w.location.name} Weather Overview`}
        subtitle={`${w.weather_description || "Condition unavailable"} · Source: ${w.source.source_name} · Updated ${
          w.source.fetched_at ? formatIST(w.source.fetched_at) : "Unavailable"
        }`}
        right={
          <div className="flex items-center gap-2">
            <DataTypeBadge type={w.data_type} />
            <button
              onClick={() => currentQ.refetch()}
              className="px-2.5 py-1.5 rounded-lg bg-navy-850 border border-navy-700 hover:border-sky-500 text-xs text-slate-200 flex items-center gap-1.5"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${currentQ.isFetching ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        }
      />

      {w.demo_banner && <NoticeBanner variant="warning" title="Demo Mode">{w.demo_banner}</NoticeBanner>}
      {w.source.is_stale && (
        <NoticeBanner variant="warning" title="Freshness Warning">
          {w.source.stale_message || "Data may be outdated."}
        </NoticeBanner>
      )}
      {!w.observation && (
        <NoticeBanner variant="info" title="Observation vs Forecast Separation">
          {w.observation_status} Values below are explicitly labeled <b>FORECAST</b> (model-estimated current conditions from Open-Meteo, CC BY 4.0) — never substituted as physical weather station readings.
        </NoticeBanner>
      )}

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <MetricCard
          label="Temperature"
          metric={w.metrics.temperature}
          icon={<Thermometer className="h-4 w-4" />}
          subtext={`Feels like ${w.metrics.feels_like?.value ?? "—"}°C · Min ${w.metrics.temp_min?.value ?? "—"}° / Max ${w.metrics.temp_max?.value ?? "—"}°`}
        />
        <MetricCard
          label="Precipitation"
          metric={w.metrics.precipitation}
          icon={<CloudRain className="h-4 w-4" />}
          subtext={`Past 24h (model): ${w.rainfall_last_24h_mm ?? "Unavailable"} mm`}
        />
        <MetricCard
          label="Wind Speed"
          metric={w.metrics.wind_speed}
          icon={<Wind className="h-4 w-4" />}
          subtext={`Gust: ${w.metrics.wind_gust?.value ?? "—"} km/h · From ${w.metrics.wind_direction?.value ?? "—"}°`}
        />
        <MetricCard
          label="Humidity"
          metric={w.metrics.humidity}
          icon={<Droplets className="h-4 w-4" />}
          digits={0}
          subtext="Relative humidity"
        />
        <MetricCard
          label="Pressure (MSLP)"
          metric={w.metrics.pressure}
          icon={<Gauge className="h-4 w-4" />}
          subtext="Mean sea-level pressure"
        />
        <MetricCard
          label="Cloud Cover"
          metric={w.metrics.cloud_cover}
          icon={<Cloud className="h-4 w-4" />}
          digits={0}
          subtext="Total sky cloud fraction"
        />
        <MetricCard
          label="UV Index"
          metric={w.metrics.uv_index}
          icon={<Sun className="h-4 w-4" />}
          subtext={`Solar rad: ${w.metrics.solar_radiation?.value ?? "Unavailable"} W/m²`}
        />
        <MetricCard
          label="Visibility"
          metric={w.metrics.visibility}
          icon={<Eye className="h-4 w-4" />}
          subtext={`Daylight: ${formatDurationSeconds(w.daylight_duration_seconds)}`}
        />
      </div>

      {/* Sun strip */}
      <div className="panel px-4 py-3 flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2 text-amber-300">
            <Sunrise className="h-4 w-4" />
            <span className="text-slate-400">Sunrise:</span>
            <span className="font-mono text-slate-100">{w.sunrise ? formatIST(w.sunrise, { timeOnly: true }) : "Unavailable"}</span>
          </div>
          <div className="flex items-center gap-2 text-orange-300">
            <Sunset className="h-4 w-4" />
            <span className="text-slate-400">Sunset:</span>
            <span className="font-mono text-slate-100">{w.sunset ? formatIST(w.sunset, { timeOnly: true }) : "Unavailable"}</span>
          </div>
        </div>
        <div className="text-[11px] font-mono text-slate-400">
          Attribution: {w.source.attribution}
        </div>
      </div>

      {/* Map + Alerts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 panel p-3">
          <div className="flex items-center justify-between mb-2 px-1">
            <h2 className="text-sm font-semibold text-slate-200">Live Radar &amp; Map Preview</h2>
            <button
              onClick={() => setActiveSection("live-map")}
              className="text-xs text-sky-400 hover:underline"
            >
              Open Full Map →
            </button>
          </div>
          <LiveMapView embedded />
        </div>

        <div className="panel p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-400" />
              <h2 className="text-sm font-semibold text-slate-200">Official Warnings</h2>
            </div>
            <DataTypeBadge type="OFFICIAL_WARNING" compact />
          </div>
          {alertsQ.data && alertsQ.data.items.length > 0 ? (
            <div className="space-y-2 overflow-y-auto max-h-[340px]">
              {alertsQ.data.items.slice(0, 5).map((a) => (
                <div key={a.external_alert_id} className="p-3 rounded-lg bg-navy-850 border border-navy-700 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <SeverityBadge severity={a.severity} />
                    <span className="text-[10px] font-mono text-slate-400">{a.district || a.state || "India"}</span>
                  </div>
                  <p className="text-xs font-semibold text-slate-100">{a.title}</p>
                  <p className="text-[11px] text-slate-400 line-clamp-2">{a.description}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="flex-1 flex flex-col justify-center text-xs text-slate-400 bg-navy-850/70 rounded-lg p-4 border border-navy-700/60 space-y-2">
              <p className="font-medium text-slate-300">No active official IMD warnings ingested.</p>
              <p className="text-[11px] leading-relaxed">
                {alertsQ.data?.message || "Connect official IMD API credentials in backend .env to stream authorized district warnings."}
              </p>
              <button
                onClick={() => setActiveSection("sources")}
                className="text-left text-sky-400 hover:underline text-[11px]"
              >
                View IMD setup checklist →
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="panel p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">24h Temperature Forecast (°C)</h3>
            <DataTypeBadge type="FORECAST" compact />
          </div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Area type="monotone" dataKey="temp" stroke="#38bdf8" fill="#38bdf8" fillOpacity={0.18} name="Temp (°C)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">24h Rainfall Forecast (mm)</h3>
            <DataTypeBadge type="FORECAST" compact />
          </div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Bar dataKey="rain" fill="#0ea5e9" radius={[3, 3, 0, 0]} name="Precipitation (mm)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">24h Wind Speed (km/h)</h3>
            <DataTypeBadge type="FORECAST" compact />
          </div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Area type="monotone" dataKey="wind" stroke="#22d3ee" fill="#22d3ee" fillOpacity={0.18} name="Wind (km/h)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Official Bulletins Directory */}
      <div className="panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-slate-200">Official Bulletin Portals (Directory)</h3>
          <button onClick={() => setActiveSection("news")} className="text-xs text-sky-400 hover:underline">
            View all →
          </button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {(bulletinsQ.data?.items || []).slice(0, 3).map((b) => (
            <a
              key={b.id}
              href={b.source_url}
              target="_blank"
              rel="noreferrer"
              className="p-3 rounded-lg bg-navy-850 border border-navy-700 hover:border-sky-500/60 transition-colors"
            >
              <p className="text-[10px] font-mono text-sky-400 mb-1">{b.agency}</p>
              <p className="text-xs font-semibold text-slate-100">{b.headline}</p>
              <p className="text-[11px] text-slate-400 mt-1 line-clamp-2">{b.summary}</p>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
};
