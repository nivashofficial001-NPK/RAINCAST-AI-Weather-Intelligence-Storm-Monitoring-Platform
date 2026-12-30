import React, { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { LoadingPanel, NoticeBanner, SectionHeader } from "../../components/MetricCard";

export const SettingsView: React.FC = () => {
  const { setSelectedLocation } = useAppStore();
  const [savedMsg, setSavedMsg] = useState("");

  const settingsQ = useQuery({ queryKey: ["settings"], queryFn: () => api.getSettings() });
  const locationsQ = useQuery({ queryKey: ["locations"], queryFn: () => api.getLocations() });

  const [defaultLocId, setDefaultLocId] = useState<number | undefined>(undefined);
  const [demoMode, setDemoMode] = useState<boolean | undefined>(undefined);

  const mut = useMutation({
    mutationFn: () =>
      api.updateSettings({
        default_location_id: defaultLocId ?? settingsQ.data?.default_location_id ?? undefined,
        demo_mode: demoMode ?? settingsQ.data?.demo_mode ?? false,
      }),
    onSuccess: () => {
      settingsQ.refetch();
      const chosen = (locationsQ.data || []).find((l) => l.id === defaultLocId);
      if (chosen) setSelectedLocation(chosen);
      setSavedMsg("Settings saved to database.");
      setTimeout(() => setSavedMsg(""), 3000);
    },
  });

  if (settingsQ.isLoading) return <LoadingPanel label="Loading preferences..." />;

  const currentLocId = defaultLocId ?? settingsQ.data?.default_location_id ?? "";
  const currentDemo = demoMode ?? settingsQ.data?.demo_mode ?? false;

  return (
    <div className="space-y-5 max-w-2xl">
      <SectionHeader
        title="Settings & Preferences"
        subtitle="Manage default monitoring city, polling interval visibility, units, and explicit demo mode"
      />

      {savedMsg && <NoticeBanner variant="info">{savedMsg}</NoticeBanner>}

      <div className="panel p-5 space-y-4 text-xs">
        <div>
          <label className="block text-[11px] uppercase font-semibold text-slate-400 mb-1.5">Default Location (India)</label>
          <select
            value={currentLocId}
            onChange={(e) => setDefaultLocId(Number(e.target.value))}
            className="w-full bg-navy-950 border border-navy-700 rounded-lg px-3 py-2 text-xs text-slate-100"
          >
            {(locationsQ.data || []).map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name} — {loc.state} ({loc.latitude.toFixed(2)}°N, {loc.longitude.toFixed(2)}°E)
              </option>
            ))}
          </select>
        </div>

        <div className="pt-2 border-t border-navy-800">
          <p className="text-[11px] uppercase font-semibold text-slate-400 mb-2">Backend Polling Intervals (Configured via .env)</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
            {Object.entries(settingsQ.data?.refresh_intervals_minutes || {}).map(([k, v]) => (
              <div key={k} className="bg-navy-850 border border-navy-700 rounded-lg p-2.5">
                <p className="text-slate-400 capitalize">{k}</p>
                <p className="text-sky-300 font-semibold">{v} min</p>
              </div>
            ))}
          </div>
          <p className="text-[10px] text-slate-500 mt-2">
            These are application polling intervals, not guarantees of how frequently upstream agencies update feeds.
          </p>
        </div>

        <div className="pt-2 border-t border-navy-800 flex items-center justify-between gap-4">
          <div>
            <p className="font-semibold text-slate-200">Explicit Demo Mode</p>
            <p className="text-[11px] text-slate-400">Displays a warning banner when enabled for development/testing.</p>
          </div>
          <input
            type="checkbox"
            checked={currentDemo}
            onChange={(e) => setDemoMode(e.target.checked)}
            className="h-4 w-4 accent-amber-400"
          />
        </div>

        <button
          onClick={() => mut.mutate()}
          disabled={mut.isPending}
          className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <Save className="h-3.5 w-3.5" />
          Save Settings
        </button>
      </div>
    </div>
  );
};
