import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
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
import { Download } from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { LoadingPanel, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { downloadCSV } from "../../utils/format";

function defaultDates() {
  const end = new Date(Date.now() - 6 * 86400_000);
  const start = new Date(end.getTime() - 365 * 86400_000);
  return {
    start: start.toISOString().slice(0, 10),
    end: end.toISOString().slice(0, 10),
  };
}

export const AnalyticsView: React.FC = () => {
  const { selectedLocation } = useAppStore();
  const defs = defaultDates();
  const [startDate, setStartDate] = useState(defs.start);
  const [endDate, setEndDate] = useState(defs.end);

  const compQ = useQuery({
    queryKey: ["hist-comp", selectedLocation.latitude, selectedLocation.longitude, startDate, endDate],
    queryFn: () =>
      api.getHistoricalComparison(selectedLocation.latitude, selectedLocation.longitude, startDate, endDate),
  });

  const rainQ = useQuery({
    queryKey: ["hist-rain", selectedLocation.latitude, selectedLocation.longitude, startDate, endDate],
    queryFn: () =>
      api.getRainfallAnalytics(selectedLocation.latitude, selectedLocation.longitude, startDate, endDate),
  });

  const handleExport = () => {
    if (!compQ.data?.daily.length) return;
    downloadCSV(
      `raincast_${selectedLocation.name.toLowerCase().replace(/\s+/g, "_")}_${startDate}_${endDate}.csv`,
      compQ.data.daily as unknown as Record<string, unknown>[]
    );
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title={`Historical Weather Analytics — ${selectedLocation.name}`}
        subtitle="Seasonal patterns, monthly rainfall totals, temperature trends, missing-data audit, and CSV export"
        right={
          <button
            onClick={handleExport}
            disabled={!compQ.data?.daily.length}
            className="px-3 py-1.5 rounded-lg bg-sky-500/20 border border-sky-500/40 text-sky-200 text-xs font-medium flex items-center gap-1.5 hover:bg-sky-500/30 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" /> Export CSV
          </button>
        }
      />

      <div className="panel p-4 flex flex-wrap items-end gap-3 text-xs">
        <div>
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">Start Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          />
        </div>
        <div>
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">End Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          />
        </div>
        <div className="flex-1 text-[11px] font-mono text-slate-400 text-right">
          Days: {compQ.data?.total_days ?? "—"} · Missing Days: {compQ.data?.missing_days_count ?? "—"}
        </div>
      </div>

      {compQ.data?.dataset_limitations && (
        <NoticeBanner variant="info" title="Dataset Metadata & Limitations">
          Source: Open-Meteo Historical Archive (ERA5 reanalysis, CC BY 4.0). {compQ.data.dataset_limitations}
        </NoticeBanner>
      )}

      {compQ.isLoading || rainQ.isLoading ? (
        <LoadingPanel label="Loading historical archive..." />
      ) : (
        <>
          {/* Seasonal Summary */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {(compQ.data?.seasonal || []).map((s) => (
              <div key={s.season} className="panel p-4 space-y-1">
                <p className="text-[11px] text-slate-400 font-medium">{s.season}</p>
                <p className="text-xl font-bold font-mono text-sky-300">{s.rainfall_mm.toFixed(1)} mm</p>
                <p className="text-[11px] text-slate-400">
                  Avg Temp: <span className="font-mono text-slate-200">{s.avg_temperature_c ?? "—"}°C</span> · {s.days} days
                </p>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="panel p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3">Monthly Rainfall Totals (mm)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rainQ.data?.monthly || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                    <XAxis dataKey="month" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                    <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} unit=" mm" />
                    <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                    <Bar dataKey="rainfall_mm" fill="#0ea5e9" radius={[3, 3, 0, 0]} name="Rainfall (mm)" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3">Daily Mean Temperature Trend (°C)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={(compQ.data?.daily || []).slice(-180)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                    <XAxis dataKey="timestamp" tick={{ fill: "#94a3b8", fontSize: 10 }} interval={25} />
                    <YAxis tick={{ fill: "#94a3b8", fontSize: 10 }} unit="°C" />
                    <Tooltip contentStyle={{ background: "#0f1829", border: "1px solid #2a406b", fontSize: 11 }} />
                    <Area type="monotone" dataKey="temperature_mean" stroke="#38bdf8" fill="#38bdf8" fillOpacity={0.15} name="Mean Temp (°C)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
