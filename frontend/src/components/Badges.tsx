import React from "react";
import type { DataType, ProviderStatus } from "../types/weather";

export const DataTypeBadge: React.FC<{ type: DataType; compact?: boolean }> = ({ type, compact }) => {
  const styles: Record<DataType, string> = {
    OBSERVATION: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    FORECAST: "bg-sky-500/15 text-sky-300 border-sky-500/30",
    AI_PREDICTION: "bg-purple-500/15 text-purple-300 border-purple-500/30",
    OFFICIAL_WARNING: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    RADAR: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  };
  const labels: Record<DataType, string> = {
    OBSERVATION: "OBSERVATION",
    FORECAST: "FORECAST",
    AI_PREDICTION: "AI PREDICTION",
    OFFICIAL_WARNING: "OFFICIAL WARNING",
    RADAR: "RADAR",
  };
  return (
    <span
      className={`inline-flex items-center rounded border font-mono font-medium tracking-wider ${
        compact ? "px-1.5 py-0.5 text-[9px]" : "px-2 py-0.5 text-[10px]"
      } ${styles[type]}`}
    >
      {labels[type]}
    </span>
  );
};

export const ProviderStatusBadge: React.FC<{ status: ProviderStatus }> = ({ status }) => {
  const styles: Record<ProviderStatus, string> = {
    CONNECTED: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    DELAYED: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    AUTH_REQUIRED: "bg-orange-500/15 text-orange-300 border-orange-500/30",
    UNAVAILABLE: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    INVALID_RESPONSE: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  };
  return (
    <span className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[10px] font-medium ${styles[status]}`}>
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          status === "CONNECTED" ? "bg-emerald-400" : status === "AUTH_REQUIRED" ? "bg-orange-400" : "bg-rose-400"
        }`}
      />
      {status.replace("_", " ")}
    </span>
  );
};

export const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const s = severity.toUpperCase();
  const styles: Record<string, string> = {
    GREEN: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    YELLOW: "bg-yellow-500/20 text-yellow-200 border-yellow-500/40",
    ORANGE: "bg-orange-500/20 text-orange-200 border-orange-500/40",
    RED: "bg-red-500/20 text-red-200 border-red-500/40",
  };
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${styles[s] || "bg-slate-700/40 text-slate-300 border-slate-600"}`}>
      {s}
    </span>
  );
};
