import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  BrainCircuit,
  CloudRain,
  Compass,
  Database,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  Newspaper,
  Search,
  Settings,
  Sun,
  Wind,
  X,
  MapPin,
} from "lucide-react";
import { useAppStore } from "../stores/useAppStore";
import { api } from "../services/api";
import type { LocationItem, NavSection } from "../types/weather";

const NAV_ITEMS: Array<{ id: NavSection; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "live-map", label: "Live Map", icon: MapIcon },
  { id: "rainfall", label: "Rainfall Monitor", icon: CloudRain },
  { id: "wind", label: "Wind Monitor", icon: Wind },
  { id: "solar", label: "Sun & UV", icon: Sun },
  { id: "storms", label: "Storm Tracker", icon: Compass },
  { id: "alerts", label: "Alerts", icon: AlertTriangle },
  { id: "news", label: "Weather News", icon: Newspaper },
  { id: "predictions", label: "AI Predictions", icon: BrainCircuit },
  { id: "analytics", label: "Historical Analytics", icon: BarChart3 },
  { id: "sources", label: "Data Sources", icon: Database },
  { id: "settings", label: "Settings", icon: Settings },
];

export const Sidebar: React.FC = () => {
  const { activeSection, setActiveSection, sidebarOpen, setSidebarOpen } = useAppStore();

  return (
    <>
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-60 bg-navy-900 border-r border-navy-700/80 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-navy-700/80">
          <div className="flex items-center gap-2.5">
            <img src="/icon.svg" alt="RAINCAST" className="h-8 w-8" />
            <div>
              <p className="text-sm font-bold tracking-wider text-slate-100">RAINCAST</p>
              <p className="text-[10px] font-mono text-sky-400">INDIA WEATHER INTEL</p>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveSection(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                  active
                    ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                    : "text-slate-400 hover:text-slate-100 hover:bg-navy-800/80 border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-navy-700/80 text-[10px] text-slate-500 leading-relaxed">
          <p className="font-semibold text-slate-400 mb-0.5">Informational Platform</p>
          <p>Not an emergency warning authority. Always follow official IMD / NDMA advisories.</p>
        </div>
      </aside>
    </>
  );
};

export const TopBar: React.FC = () => {
  const { selectedLocation, setSelectedLocation, setSidebarOpen } = useAppStore();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<LocationItem[]>([]);
  const [open, setOpen] = useState(false);
  const [clock, setClock] = useState("");

  useEffect(() => {
    const tick = () => {
      setClock(
        new Date().toLocaleString("en-IN", {
          timeZone: "Asia/Kolkata",
          day: "2-digit",
          month: "short",
          year: "numeric",
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: true,
        }) + " IST"
      );
    };
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) {
      setResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.searchLocations(q);
        setResults(res.results);
        setOpen(true);
      } catch {
        setResults([]);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [query]);

  return (
    <header className="h-16 px-4 lg:px-6 bg-navy-900/95 border-b border-navy-700/80 flex items-center justify-between gap-4 sticky top-0 z-30">
      <div className="flex items-center gap-3 min-w-0 flex-1">
        <button
          className="lg:hidden text-slate-300 hover:text-white p-1"
          onClick={() => setSidebarOpen(true)}
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="relative flex-1 max-w-md">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => results.length > 0 && setOpen(true)}
            onBlur={() => setTimeout(() => setOpen(false), 180)}
            placeholder="Search city, district, or location..."
            className="w-full bg-navy-950 border border-navy-700 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500"
          />
          {open && results.length > 0 && (
            <div className="absolute left-0 right-0 mt-1.5 bg-navy-900 border border-navy-700 rounded-xl shadow-2xl max-h-64 overflow-y-auto z-50">
              {results.map((r, i) => (
                <button
                  key={`${r.name}-${r.latitude}-${i}`}
                  onMouseDown={() => {
                    setSelectedLocation(r);
                    setQuery("");
                    setOpen(false);
                  }}
                  className="w-full px-3 py-2 text-left text-xs hover:bg-navy-800 flex items-center justify-between gap-2 border-b border-navy-800 last:border-b-0"
                >
                  <div>
                    <p className="text-slate-100 font-medium">{r.name}</p>
                    <p className="text-[10px] text-slate-400">
                      {[r.district, r.state, r.country].filter(Boolean).join(", ")}
                    </p>
                  </div>
                  <span className="font-mono text-[10px] text-slate-500">
                    {r.latitude.toFixed(2)}, {r.longitude.toFixed(2)}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="hidden sm:flex items-center gap-1.5 text-xs text-slate-300 bg-navy-850 border border-navy-700 rounded-lg px-2.5 py-1.5">
          <MapPin className="h-3.5 w-3.5 text-sky-400 shrink-0" />
          <span className="font-medium truncate max-w-[160px]">{selectedLocation.name}</span>
          {selectedLocation.state && (
            <span className="text-slate-500 hidden md:inline">· {selectedLocation.state}</span>
          )}
        </div>
      </div>

      <div className="hidden md:flex flex-col items-end text-[11px] font-mono text-slate-400">
        <span>{clock}</span>
        <span className="text-[10px] text-slate-500">
          {selectedLocation.latitude.toFixed(4)}°N, {selectedLocation.longitude.toFixed(4)}°E
        </span>
      </div>
    </header>
  );
};
