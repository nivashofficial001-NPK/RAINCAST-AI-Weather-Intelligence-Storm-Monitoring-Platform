import React from "react";
import { AlertTriangle, Info } from "lucide-react";
import { DataTypeBadge } from "./Badges";
import type { MetricReading } from "../types/weather";
import { formatIST, formatValue } from "../utils/format";

export const MetricCard: React.FC<{
  label: string;
  metric?: MetricReading;
  icon: React.ReactNode;
  subtext?: string;
  digits?: number;
}> = ({ label, metric, icon, subtext, digits = 1 }) => {
  const available = metric && metric.availability === "available" && metric.value !== null && metric.value !== undefined;
  return (
    <div className="panel p-4 flex flex-col justify-between gap-2 hover:border-navy-600 transition-colors">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</span>
        <span className="text-sky-400/90">{icon}</span>
      </div>
      <div className="flex items-baseline gap-1.5">
        <span className={`text-2xl font-semibold tabular-nums ${available ? "text-slate-100" : "text-slate-500 text-lg"}`}>
          {available ? formatValue(metric!.value, digits) : "Unavailable"}
        </span>
        {available && metric!.unit && (
          <span className="text-xs font-mono text-slate-400">{metric!.unit}</span>
        )}
      </div>
      {subtext && <p className="text-[11px] text-slate-400 truncate">{subtext}</p>}
      <div className="flex items-center justify-between gap-2 pt-2 border-t border-navy-800/80 text-[10px] text-slate-500">
        <DataTypeBadge type={metric?.data_type || "FORECAST"} compact />
        <span className="truncate font-mono" title={metric?.note || undefined}>
          {metric?.source_name || "open_meteo"} · {metric?.updated_at ? formatIST(metric.updated_at, { timeOnly: true }) : "—"}
        </span>
      </div>
    </div>
  );
};

export const NoticeBanner: React.FC<{
  variant?: "warning" | "info" | "danger";
  title?: string;
  children: React.ReactNode;
}> = ({ variant = "info", title, children }) => {
  const cls =
    variant === "danger"
      ? "bg-rose-500/10 border-rose-500/30 text-rose-200"
      : variant === "warning"
      ? "bg-amber-500/10 border-amber-500/30 text-amber-200"
      : "bg-sky-500/10 border-sky-500/30 text-sky-200";
  return (
    <div className={`rounded-xl border px-4 py-3 text-xs flex items-start gap-2.5 ${cls}`}>
      {variant === "info" ? (
        <Info className="h-4 w-4 shrink-0 mt-0.5" />
      ) : (
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
      )}
      <div className="space-y-0.5">
        {title && <p className="font-semibold">{title}</p>}
        <div className="opacity-90 leading-relaxed">{children}</div>
      </div>
    </div>
  );
};

export const LoadingPanel: React.FC<{ label?: string }> = ({ label = "Loading weather intelligence..." }) => (
  <div className="panel p-8 flex flex-col items-center justify-center gap-3 text-slate-400">
    <div className="h-6 w-6 rounded-full border-2 border-navy-600 border-t-sky-400 animate-spin" />
    <span className="text-xs font-mono">{label}</span>
  </div>
);

export const SectionHeader: React.FC<{
  title: string;
  subtitle?: string;
  right?: React.ReactNode;
}> = ({ title, subtitle, right }) => (
  <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
    <div>
      <h1 className="text-xl font-semibold text-slate-100 tracking-tight">{title}</h1>
      {subtitle && <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>}
    </div>
    {right && <div className="flex items-center gap-2">{right}</div>}
  </div>
);
