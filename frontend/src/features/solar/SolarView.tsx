import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Cloud, Sun, Sunrise, Sunset } from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { DataTypeBadge } from "../../components/Badges";
import { LoadingPanel, MetricCard, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { formatDurationSeconds, formatIST, uvCategory } from "../../utils/format";

export const SolarView: React.FC = () => {
  const { selectedLocation } = useAppStore();
  const { latitude, longitude, name } = selectedLocation;

  const currentQ = useQuery({
    queryKey: ["weather-current", latitude, longitude],
    queryFn: () => api.getCurrentWeather(latitude, longitude, name),
  });
  const hourlyQ = useQuery({
    queryKey: ["weather-hourly", latitude, longitude],
    queryFn: () => api.getHourlyForecast(latitude, longitude, 30),
  });

  if (currentQ.isLoading || hourlyQ.isLoading) return <LoadingPanel label="Loading sun & UV data..." />;

  const uvVal = currentQ.data?.forecast_current?.uv_index as number | null | undefined;
  const uvInfo = uvCategory(uvVal);
  const chartData = (hourlyQ.data?.items || []).slice(0, 24).map((h) => ({
    time: formatIST(h.timestamp, { timeOnly: true }),
    uv: h.uv_index,
    radiation: h.solar_radiation,
    cloud: h.cloud_cover,
  }));

  return (
    <div className="space-y-5">
      <SectionHeader
        title={`Sun & UV Monitoring — ${name}`}
        subtitle="Sunrise, sunset, daylight duration, UV index, shortwave solar radiation, and cloud coverage"
        right={<DataTypeBadge type="FORECAST" />}
      />

      <NoticeBanner variant="info" title="UV Exposure Guidance">
        Cloud cover alone does <b>not</b> determine UV exposure — scattered clouds can transmit or occasionally amplify UV radiation. Values display &quot;Unavailable&quot; when not supplied by the provider.
      </NoticeBanner>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="UV Index"
          metric={currentQ.data?.metrics.uv_index}
          icon={<Sun className="h-4 w-4 text-amber-400" />}
          subtext={uvInfo.label}
        />
        <MetricCard
          label="Solar Radiation"
          metric={currentQ.data?.metrics.solar_radiation}
          icon={<Sun className="h-4 w-4 text-orange-400" />}
          subtext="Shortwave irradiance"
        />
        <MetricCard
          label="Cloud Cover"
          metric={currentQ.data?.metrics.cloud_cover}
          icon={<Cloud className="h-4 w-4" />}
          digits={0}
          subtext="Total sky fraction"
        />
        <div className="panel p-4 flex flex-col justify-between gap-2 text-xs">
          <span className="uppercase tracking-wider text-slate-400 font-medium">Sun Schedule</span>
          <div className="space-y-1.5 font-mono">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-amber-300"><Sunrise className="h-3.5 w-3.5" /> Sunrise</span>
              <span>{currentQ.data?.sunrise ? formatIST(currentQ.data.sunrise, { timeOnly: true }) : "Unavailable"}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-orange-300"><Sunset className="h-3.5 w-3.5" /> Sunset</span>
              <span>{currentQ.data?.sunset ? formatIST(currentQ.data.sunset, { timeOnly: true }) : "Unavailable"}</span>
            </div>
          </div>
          <div className="pt-2 border-t border-navy-800 text-[10px] text-slate-400">
            Daylight: <span className="font-mono text-slate-200">{formatDurationSeconds(currentQ.data?.daylight_duration_seconds)}</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="panel p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3">Hourly UV Index Forecast</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Area type="monotone" dataKey="uv" stroke="#fbbf24" fill="#fbbf24" fillOpacity={0.2} name="UV Index" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3">Shortwave Solar Radiation (W/m²)</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Area type="monotone" dataKey="radiation" stroke="#f97316" fill="#f97316" fillOpacity={0.2} name="W/m²" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Explanatory UV Scale */}
      <div className="panel p-4">
        <h3 className="text-sm font-semibold text-slate-200 mb-3">UV Index Educational Scale</h3>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-2 text-xs">
          {[
            { label: "0–2 Low", color: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300", text: "Minimal risk for most people." },
            { label: "3–5 Moderate", color: "border-yellow-500/40 bg-yellow-500/10 text-yellow-200", text: "Shade during midday; sunglasses." },
            { label: "6–7 High", color: "border-orange-500/40 bg-orange-500/10 text-orange-200", text: "Protective clothing & sunscreen." },
            { label: "8–10 Very High", color: "border-rose-500/40 bg-rose-500/10 text-rose-200", text: "Avoid prolonged midday sun." },
            { label: "11+ Extreme", color: "border-purple-500/40 bg-purple-500/10 text-purple-200", text: "Stay indoors 10 AM – 4 PM." },
          ].map((s) => (
            <div key={s.label} className={`rounded-lg border p-3 ${s.color}`}>
              <p className="font-semibold font-mono">{s.label}</p>
              <p className="text-[11px] opacity-85 mt-1">{s.text}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
