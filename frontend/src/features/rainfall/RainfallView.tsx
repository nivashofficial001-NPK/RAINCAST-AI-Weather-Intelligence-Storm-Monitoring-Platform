import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CloudRain } from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { DataTypeBadge } from "../../components/Badges";
import { LoadingPanel, MetricCard, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { formatIST } from "../../utils/format";

export const RainfallView: React.FC = () => {
  const { selectedLocation } = useAppStore();
  const { latitude, longitude, name } = selectedLocation;

  const currentQ = useQuery({
    queryKey: ["weather-current", latitude, longitude],
    queryFn: () => api.getCurrentWeather(latitude, longitude, name),
  });
  const hourlyQ = useQuery({
    queryKey: ["weather-hourly", latitude, longitude],
    queryFn: () => api.getHourlyForecast(latitude, longitude, 48),
  });
  const dailyQ = useQuery({
    queryKey: ["weather-daily", latitude, longitude],
    queryFn: () => api.getDailyForecast(latitude, longitude),
  });

  if (hourlyQ.isLoading || dailyQ.isLoading) return <LoadingPanel label="Loading rainfall forecasts..." />;

  const hourlyData = (hourlyQ.data?.items || []).slice(0, 36).map((h) => ({
    time: formatIST(h.timestamp, { timeOnly: true }),
    mm: h.precipitation ?? 0,
    prob: h.precipitation_probability ?? 0,
  }));

  const dailyData = (dailyQ.data?.items || []).map((d) => ({
    date: d.date,
    mm: d.precipitation_sum ?? 0,
    prob: d.precipitation_probability_max ?? 0,
  }));

  return (
    <div className="space-y-5">
      <SectionHeader
        title={`Rainfall Monitoring — ${name}`}
        subtitle="Consistent millimetre (mm) reporting · Forecast precipitation strictly separated from measured rain-gauge rainfall"
        right={<DataTypeBadge type="FORECAST" />}
      />

      <NoticeBanner variant="info" title="Measurement vs Forecast">
        Measured district rain-gauge totals require authorized IMD <code>districtrainfall</code> API access. Values below represent Open-Meteo numerical weather model precipitation forecasts (mm).
      </NoticeBanner>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <MetricCard
          label="Current Precipitation"
          metric={currentQ.data?.metrics.precipitation}
          icon={<CloudRain className="h-4 w-4" />}
          subtext="Instantaneous model rate"
        />
        <MetricCard
          label="Past 24h Total (Model)"
          metric={currentQ.data?.metrics.rainfall_24h}
          icon={<CloudRain className="h-4 w-4" />}
          subtext="Rolling 24h sum (not rain-gauge)"
        />
        <MetricCard
          label="7-Day Forecast Sum"
          metric={{
            value: Number(dailyData.reduce((acc, d) => acc + (d.mm || 0), 0).toFixed(1)),
            unit: "mm",
            data_type: "FORECAST",
            source_name: "open_meteo",
            availability: dailyData.length ? "available" : "unavailable",
            updated_at: currentQ.data?.source.fetched_at,
          }}
          icon={<CloudRain className="h-4 w-4" />}
          subtext="Cumulative daily forecast"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="panel p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3">Hourly Rainfall Forecast (mm)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={hourlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={4} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} unit=" mm" />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Bar dataKey="mm" fill="#0ea5e9" radius={[3, 3, 0, 0]} name="Precipitation (mm)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3">Hourly Rain Probability (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={hourlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                <XAxis dataKey="time" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={4} />
                <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 10 }} unit="%" />
                <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                <Line type="monotone" dataKey="prob" stroke="#38bdf8" strokeWidth={2} dot={false} name="Probability (%)" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="panel p-4 overflow-x-auto">
        <h3 className="text-sm font-semibold text-slate-200 mb-3">7-Day Rainfall Forecast Breakdown</h3>
        <table className="w-full text-xs text-left">
          <thead className="text-[11px] uppercase text-slate-400 border-b border-navy-700">
            <tr>
              <th className="py-2 pr-4">Date</th>
              <th className="py-2 pr-4">Condition</th>
              <th className="py-2 pr-4">Forecast Rainfall (mm)</th>
              <th className="py-2 pr-4">Max Probability (%)</th>
              <th className="py-2">Data Type</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-navy-800">
            {(dailyQ.data?.items || []).map((d) => (
              <tr key={d.date} className="hover:bg-navy-850/60">
                <td className="py-2.5 pr-4 font-mono text-slate-200">{d.date}</td>
                <td className="py-2.5 pr-4 text-slate-300">{d.weather_description || "—"}</td>
                <td className="py-2.5 pr-4 font-mono text-sky-300">{d.precipitation_sum ?? "Unavailable"} mm</td>
                <td className="py-2.5 pr-4 font-mono">{d.precipitation_probability_max ?? "—"}%</td>
                <td className="py-2.5"><DataTypeBadge type="FORECAST" compact /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
