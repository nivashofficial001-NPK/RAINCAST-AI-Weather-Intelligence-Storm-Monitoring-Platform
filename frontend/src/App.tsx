import React, { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Sidebar, TopBar } from "./components/Layout";
import { useAppStore } from "./stores/useAppStore";
import { api } from "./services/api";
import { OverviewView } from "./features/overview/OverviewView";
import { LiveMapView } from "./features/live-map/LiveMapView";
import { RainfallView } from "./features/rainfall/RainfallView";
import { WindView } from "./features/wind/WindView";
import { SolarView } from "./features/solar/SolarView";
import { StormsView } from "./features/storms/StormsView";
import { AlertsView } from "./features/alerts/AlertsView";
import { NewsView } from "./features/news/NewsView";
import { PredictionsView } from "./features/predictions/PredictionsView";
import { AnalyticsView } from "./features/analytics/AnalyticsView";
import { SourcesView } from "./features/sources/SourcesView";
import { SettingsView } from "./features/settings/SettingsView";

export const App: React.FC = () => {
  const { activeSection } = useAppStore();
  const queryClient = useQueryClient();

  // Subscribe to backend SSE refresh notifications
  useEffect(() => {
    if (typeof EventSource === "undefined") return;
    let es: EventSource | null = null;
    try {
      es = new EventSource(api.eventsUrl);
      es.addEventListener("weather_updated", () => {
        queryClient.invalidateQueries({ queryKey: ["weather-current"] });
        queryClient.invalidateQueries({ queryKey: ["weather-hourly"] });
      });
      es.addEventListener("radar_updated", () => {
        queryClient.invalidateQueries({ queryKey: ["rain-radar"] });
      });
      es.addEventListener("alerts_updated", () => {
        queryClient.invalidateQueries({ queryKey: ["alerts"] });
      });
      es.addEventListener("cyclones_updated", () => {
        queryClient.invalidateQueries({ queryKey: ["storms-active"] });
      });
    } catch {
      // SSE optional — falls back gracefully to TanStack Query polling
    }
    return () => es?.close();
  }, [queryClient]);

  const renderView = () => {
    switch (activeSection) {
      case "overview":
        return <OverviewView />;
      case "live-map":
        return <LiveMapView />;
      case "rainfall":
        return <RainfallView />;
      case "wind":
        return <WindView />;
      case "solar":
        return <SolarView />;
      case "storms":
        return <StormsView />;
      case "alerts":
        return <AlertsView />;
      case "news":
        return <NewsView />;
      case "predictions":
        return <PredictionsView />;
      case "analytics":
        return <AnalyticsView />;
      case "sources":
        return <SourcesView />;
      case "settings":
        return <SettingsView />;
      default:
        return <OverviewView />;
    }
  };

  const isLiveMap = activeSection === "live-map";

  return (
    <div className={`${isLiveMap ? "h-screen overflow-hidden" : "min-h-screen"} flex bg-navy-950 text-slate-100`}>
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0 min-h-0">
        <TopBar />
        <main
          className={
            isLiveMap
              ? "flex-1 min-h-0 w-full overflow-hidden"
              : "flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto"
          }
        >
          {renderView()}
        </main>
        {!isLiveMap && (
          <footer className="px-4 lg:px-6 py-3 border-t border-navy-800 text-[10px] text-slate-500 flex flex-wrap items-center justify-between gap-2">
            <span>
              RAINCAST v1.0 · Weather data by{" "}
              <a href="https://open-meteo.com/" target="_blank" rel="noreferrer" className="text-slate-400 hover:underline">
                Open-Meteo.com (CC BY 4.0)
              </a>{" "}
              · Radar by{" "}
              <a href="https://www.rainviewer.com/" target="_blank" rel="noreferrer" className="text-slate-400 hover:underline">
                RainViewer
              </a>{" "}
              · Maps © OpenStreetMap contributors © CARTO
            </span>
            <span>Informational monitoring only — follow official IMD / NDMA advisories.</span>
          </footer>
        )}
      </div>
    </div>
  );
};

export default App;
