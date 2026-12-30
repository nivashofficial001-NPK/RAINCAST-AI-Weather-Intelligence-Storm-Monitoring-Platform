import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bell, ExternalLink, ShieldAlert } from "lucide-react";
import { api } from "../../services/api";
import { DataTypeBadge, ProviderStatusBadge, SeverityBadge } from "../../components/Badges";
import { LoadingPanel, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { formatIST } from "../../utils/format";

export const AlertsView: React.FC = () => {
  const [stateFilter, setStateFilter] = useState("");
  const [districtFilter, setDistrictFilter] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("active");
  const [notifPerm, setNotifPerm] = useState<string>(
    typeof Notification !== "undefined" ? Notification.permission : "unsupported"
  );

  const alertsQ = useQuery({
    queryKey: ["alerts", stateFilter, districtFilter, severity, status],
    queryFn: () =>
      api.getAlerts({
        state: stateFilter || undefined,
        district: districtFilter || undefined,
        severity: severity || undefined,
        status: status || undefined,
      }),
    refetchInterval: 5 * 60 * 1000,
  });

  const requestNotifications = async () => {
    if (typeof Notification === "undefined") return;
    const perm = await Notification.requestPermission();
    setNotifPerm(perm);
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Official Weather Alert Centre"
        subtitle="Authorized IMD district warnings and nowcasts · Official severity color codes (Green / Yellow / Orange / Red)"
        right={
          <div className="flex items-center gap-2">
            {alertsQ.data && <ProviderStatusBadge status={alertsQ.data.provider_status} />}
            <DataTypeBadge type="OFFICIAL_WARNING" />
          </div>
        }
      />

      <NoticeBanner variant="warning" title="Non-Emergency Monitoring Disclaimer">
        RAINCAST is an informational monitoring platform, not an emergency warning authority. We never invent warning severity or convert AI risk scores into official alerts. Consult{" "}
        <a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer" className="underline">IMD</a> or{" "}
        <a href="https://sachet.ndma.gov.in/" target="_blank" rel="noreferrer" className="underline">NDMA Sachet</a> for safety decisions.
      </NoticeBanner>

      {/* Filters & Browser Notification Permission */}
      <div className="panel p-4 flex flex-wrap items-end gap-3">
        <div className="flex-1 min-w-[140px]">
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">State</label>
          <input
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            placeholder="e.g. Tamil Nadu"
            className="w-full bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          />
        </div>
        <div className="flex-1 min-w-[140px]">
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">District</label>
          <input
            value={districtFilter}
            onChange={(e) => setDistrictFilter(e.target.value)}
            placeholder="e.g. Chennai"
            className="w-full bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          />
        </div>
        <div>
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">Severity</label>
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="">All</option>
            <option value="RED">RED</option>
            <option value="ORANGE">ORANGE</option>
            <option value="YELLOW">YELLOW</option>
            <option value="GREEN">GREEN</option>
          </select>
        </div>
        <div>
          <label className="text-[10px] uppercase text-slate-400 font-semibold block mb-1">Status</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="bg-navy-950 border border-navy-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option value="active">Active</option>
            <option value="expired">Expired</option>
            <option value="">All</option>
          </select>
        </div>
        <button
          onClick={requestNotifications}
          disabled={notifPerm === "granted" || notifPerm === "unsupported"}
          className="px-3 py-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-medium flex items-center gap-1.5 hover:bg-sky-500/25 disabled:opacity-60"
        >
          <Bell className="h-3.5 w-3.5" />
          {notifPerm === "granted" ? "Browser Alerts Enabled" : notifPerm === "unsupported" ? "Notifications Unsupported" : "Enable Browser Alerts"}
        </button>
      </div>

      {/* Severity legend */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
        {[
          { sev: "GREEN", text: "No warning / Normal weather" },
          { sev: "YELLOW", text: "Watch — Be updated" },
          { sev: "ORANGE", text: "Alert — Be prepared" },
          { sev: "RED", text: "Warning — Take action" },
        ].map((c) => (
          <div key={c.sev} className="panel px-3 py-2 flex items-center gap-2">
            <SeverityBadge severity={c.sev} />
            <span className="text-slate-400 truncate">{c.text}</span>
          </div>
        ))}
      </div>

      {alertsQ.isLoading ? (
        <LoadingPanel label="Loading official warnings..." />
      ) : alertsQ.data && alertsQ.data.items.length > 0 ? (
        <div className="space-y-3">
          {alertsQ.data.items.map((a) => (
            <div key={a.external_alert_id} className="panel p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <SeverityBadge severity={a.severity} />
                  <span className="text-xs font-semibold text-slate-100">{a.title}</span>
                </div>
                <span className="text-[11px] font-mono text-slate-400">
                  {[a.district, a.state].filter(Boolean).join(", ") || "India"}
                </span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{a.description}</p>
              <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono text-slate-400 pt-2 border-t border-navy-800">
                <span>
                  Issued: {a.issued_at ? formatIST(a.issued_at) : "—"} · Valid until: {a.valid_until ? formatIST(a.valid_until) : "—"}
                </span>
                {a.official_source_url && (
                  <a href={a.official_source_url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline flex items-center gap-1">
                    Official Source <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="panel p-8 text-center space-y-2">
          <ShieldAlert className="h-9 w-9 text-amber-400 mx-auto" />
          <p className="text-sm font-semibold text-slate-200">No official warnings available</p>
          <p className="text-xs text-slate-400 max-w-xl mx-auto leading-relaxed">
            {alertsQ.data?.message}
          </p>
        </div>
      )}
    </div>
  );
};
