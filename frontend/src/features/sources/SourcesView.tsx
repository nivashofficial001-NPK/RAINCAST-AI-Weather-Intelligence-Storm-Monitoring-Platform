import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Database, ExternalLink, RefreshCw } from "lucide-react";
import { api } from "../../services/api";
import { DataTypeBadge, ProviderStatusBadge } from "../../components/Badges";
import { LoadingPanel, SectionHeader } from "../../components/MetricCard";
import type { DataType } from "../../types/weather";
import { formatIST } from "../../utils/format";

export const SourcesView: React.FC = () => {
  const q = useQuery({ queryKey: ["provider-health"], queryFn: () => api.getProviderHealth() });
  const dbQ = useQuery({ queryKey: ["db-health"], queryFn: () => api.getDatabaseHealth() });

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Data Sources & Provider Health"
        subtitle="Real-time connection status, licenses, attribution, last fetch timestamps, and IMD setup checklist"
        right={
          <button
            onClick={() => { q.refetch(); dbQ.refetch(); }}
            className="px-2.5 py-1.5 rounded-lg bg-navy-850 border border-navy-700 hover:border-sky-500 text-xs flex items-center gap-1.5"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${q.isFetching ? "animate-spin" : ""}`} />
            Check Status
          </button>
        }
      />

      {/* Database status */}
      <div className="panel p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2.5">
          <Database className="h-4 w-4 text-emerald-400" />
          <div>
            <p className="font-semibold text-slate-100">Database Engine</p>
            <p className="text-slate-400 font-mono text-[11px]">
              Dialect: {dbQ.data?.dialect || "—"} {dbQ.data?.is_sqlite_dev_fallback ? "(SQLite local dev mode — PostgreSQL ready via Docker Compose)" : "(PostgreSQL)"}
            </p>
          </div>
        </div>
        <ProviderStatusBadge status={dbQ.data?.status === "CONNECTED" ? "CONNECTED" : "UNAVAILABLE"} />
      </div>

      {q.isLoading ? (
        <LoadingPanel label="Inspecting upstream provider registry..." />
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {(q.data?.providers || []).map((p) => (
            <div key={p.provider_name} className="panel p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <h3 className="text-sm font-semibold text-slate-100">{p.display_name}</h3>
                  <DataTypeBadge type={(["OBSERVATION", "FORECAST", "AI_PREDICTION", "OFFICIAL_WARNING", "RADAR"].includes(p.source_type) ? p.source_type : "FORECAST") as DataType} compact />
                </div>
                <ProviderStatusBadge status={p.status} />
              </div>

              <p className="text-xs text-slate-300">{p.status_message || "No status message recorded."}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] font-mono text-slate-400">
                <div>Last success: <span className="text-slate-200">{p.last_success_at ? formatIST(p.last_success_at) : "Never"}</span></div>
                <div>Last failure: <span className="text-slate-200">{p.last_failure_at ? formatIST(p.last_failure_at) : "None"}</span></div>
              </div>

              <div className="text-[11px] text-slate-400 space-y-1 pt-2 border-t border-navy-800">
                <p><b>Attribution:</b> {p.attribution}</p>
                {p.license_note && <p><b>Terms / Limits:</b> {p.license_note}</p>}
                <a href={p.source_url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline inline-flex items-center gap-1 pt-1">
                  Provider Documentation <ExternalLink className="h-3 w-3" />
                </a>
              </div>

              {p.setup_required && p.setup_steps.length > 0 && (
                <div className="rounded-lg bg-orange-500/10 border border-orange-500/30 p-3 text-xs space-y-1.5">
                  <p className="font-semibold text-orange-200">IMD API Setup Checklist</p>
                  <ol className="list-decimal list-inside space-y-1 text-orange-100/90 text-[11px]">
                    {p.setup_steps.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
