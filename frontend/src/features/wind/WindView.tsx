import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Compass, Wind } from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { DataTypeBadge } from "../../components/Badges";
import { LoadingPanel, MetricCard, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { formatIST } from "../../utils/format";

export const WindView: React.FC = () => {
  const { selectedLocation } = useAppStore();
  const { latitude, longitude, name } = selectedLocation;

  const currentQ = useQuery({
    queryKey: ["weather-current", latitude, longitude],
    queryFn: () => api.getCurrentWeather(latitude, longitude, name),
  });
  const hourlyQ = useQuery({
    queryKey: ["weather-hourly", latitude, longitude],
    queryFn: () => api.getHourlyForecast(latitude, longitude, 36),
  });
  const samplesQ = useQuery({
    queryKey: ["wind-samples"],
    queryFn: () => api.getWindSamples(),
  });

  if (hourlyQ.isLoading) return <LoadingPanel label="Loading wind telemetry..." />;

  const windDirDeg = Number(currentQ.data?.forecast_current?.wind_direction ?? 0);
  const windCompass = String(currentQ.data?.forecast_current?.wind_compass ?? "Unavailable");
  const chartData = (hourlyQ.data?.items || []).slice(0, 30).map((h) => ({
    time: formatIST(h.timestamp, { timeOnly: true }),
    speed: h.wind_speed,
    gust: h.wind_gust,
    dir: h.wind_direction,
  }));

  return (
    <div className="space-y-5">
      <SectionHeader
        title={`Wind Monitoring — ${name}`}
        subtitle="Wind speed, gusts, compass direction (meteorological FROM convention), and multi-city Indian samples"
        right={<DataTypeBadge type="FORECAST" />}
      />

      <NoticeBanner variant="info" title="Wind Direction Convention">
        Open-Meteo and standard meteorological sources report the direction <b>FROM which the wind blows</b> (0° = North, 90° = East, 180° = South, 270° = West). Vector arrows on the compass point toward the downwind flow direction (<code>FROM + 180°</code>). RAINCAST never invents dense vector fields from a single station reading.
      </NoticeBanner>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Wind Speed"
          metric={currentQ.data?.metrics.wind_speed}
          icon={<Wind className="h-4 w-4" />}
          subtext="10m height forecast"
        />
        <MetricCard
          label="Wind Gusts"
          metric={currentQ.data?.metrics.wind_gust}
          icon={<Wind className="h-4 w-4 text-cyan-400" />}
          subtext="Peak instantaneous gust"
        />
        <MetricCard
          label="Direction (FROM)"
          metric={currentQ.data?.metrics.wind_direction}
          icon={<Compass className="h-4 w-4" />}
          digits={0}
          subtext={`Compass: ${windCompass}`}
        />

        {/* SVG Compass Rose */}
        <div className="panel p-4 flex flex-col items-center justify-center gap-2">
          <svg viewBox="0 0 120 120" className="w-24 h-24">
            <circle cx="60" cy="60" r="52" fill="#060b14" stroke="#1e2e4f" strokeWidth="2" />
            <circle cx="60" cy="60" r="38" fill="none" stroke="#142038" strokeDasharray="3 3" />
            <text x="60" y="16" textAnchor="middle" fill="#94a3b8" fontSize="9" fontFamily="monospace">N</text>
            <text x="106" y="63" textAnchor="middle" fill="#94a3b8" fontSize="9" fontFamily="monospace">E</text>
            <text x="60" y="111" textAnchor="middle" fill="#94a3b8" fontSize="9" fontFamily="monospace">S</text>
            <text x="14" y="63" textAnchor="middle" fill="#94a3b8" fontSize="9" fontFamily="monospace">W</text>
            <g transform={`rotate(${windDirDeg} 60 60)`}>
              <polygon points="60,20 53,42 67,42" fill="#38bdf8" />
              <line x1="60" y1="42" x2="60" y2="92" stroke="#38bdf8" strokeWidth="2.5" strokeLinecap="round" />
            </g>
            <circle cx="60" cy="60" r="4" fill="#e2e8f0" />
          </svg>
          <span className="text-[11px] font-mono text-slate-300">
            FROM {windDirDeg.toFixed(0)}° ({windCompass})
          </span>
        </div>
      </div>

      <div className="panel p-4">
        <h3 className="text-sm font-semibold text-slate-200 mb-3">Hourly Wind Speed &amp; Gust Forecast (km/h)</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
              <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={3} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} unit=" km/h" />
              <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
              <Line type="monotone" dataKey="speed" stroke="#38bdf8" strokeWidth={2} dot={false} name="Wind Speed (km/h)" />
              <Line type="monotone" dataKey="gust" stroke="#fbbf24" strokeWidth={1.8} strokeDasharray="4 4" dot={false} name="Gust (km/h)" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="panel p-4 overflow-x-auto">
        <h3 className="text-sm font-semibold text-slate-200 mb-1">Multi-Point Wind Snapshot (Stored Indian Locations)</h3>
        <p className="text-[11px] text-slate-400 mb-3">{samplesQ.data?.note}</p>
        {samplesQ.data && samplesQ.data.samples.length > 0 ? (
          <table className="w-full text-xs text-left">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-navy-700">
              <tr>
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Speed (km/h)</th>
                <th className="py-2 pr-4">Gust (km/h)</th>
                <th className="py-2 pr-4">Direction (FROM)</th>
                <th className="py-2">Time (IST)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {samplesQ.data.samples.map((s) => (
                <tr key={s.location_id}>
                  <td className="py-2 pr-4 font-medium text-slate-200">{s.name}</td>
                  <td className="py-2 pr-4 font-mono text-sky-300">{s.wind_speed_kmh?.toFixed(1)}</td>
                  <td className="py-2 pr-4 font-mono">{s.wind_gust_kmh?.toFixed(1) ?? "—"}</td>
                  <td className="py-2 pr-4 font-mono">{s.wind_direction_from_deg?.toFixed(0)}° ({s.wind_compass})</td>
                  <td className="py-2 font-mono text-slate-400">{formatIST(s.timestamp_ist)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-xs text-slate-400">No multi-city snapshots stored yet. Query locations on Overview or Map to populate wind samples.</p>
        )}
      </div>
    </div>
  );
};
