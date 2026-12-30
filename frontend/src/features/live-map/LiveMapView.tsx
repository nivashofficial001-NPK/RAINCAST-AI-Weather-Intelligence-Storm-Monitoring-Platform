import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  Compass,
  Crosshair,
  Globe,
  Layers,
  MapPin,
  Maximize2,
  Minimize2,
  Minus,
  Navigation,
  PanelLeft,
  PanelRight,
  Pause,
  Play,
  Plus,
  SkipBack,
  SkipForward,
  SlidersHorizontal,
} from "lucide-react";
import { api } from "../../services/api";
import { useAppStore } from "../../stores/useAppStore";
import { DataTypeBadge } from "../../components/Badges";
import { NoticeBanner } from "../../components/MetricCard";
import { formatIST } from "../../utils/format";

const MAP_STYLE =
  (import.meta.env.VITE_MAP_STYLE_URL as string | undefined) ||
  "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json";

type LayerKey =
  | "radar"
  | "temperature"
  | "wind_speed"
  | "wind_direction"
  | "cloud_cover"
  | "humidity"
  | "pressure"
  | "warning_polygons"
  | "storm_track"
  | "lightning";

const QUICK_LOCATIONS = [
  { name: "Chennai", state: "Tamil Nadu", lat: 13.0827, lon: 80.2707, zoom: 9 },
  { name: "Bay of Bengal", state: "Ocean Basin", lat: 13.5, lon: 86.5, zoom: 5.2 },
  { name: "Madurai", state: "Tamil Nadu", lat: 9.9252, lon: 78.1198, zoom: 9 },
  { name: "Coimbatore", state: "Tamil Nadu", lat: 11.0168, lon: 76.9558, zoom: 9 },
  { name: "Bengaluru", state: "Karnataka", lat: 12.9716, lon: 77.5946, zoom: 8.5 },
  { name: "Hyderabad", state: "Telangana", lat: 17.385, lon: 78.4867, zoom: 8.5 },
  { name: "Mumbai", state: "Maharashtra", lat: 19.076, lon: 72.8777, zoom: 8.5 },
  { name: "Kolkata", state: "West Bengal", lat: 22.5726, lon: 88.3639, zoom: 8.5 },
  { name: "New Delhi", state: "Delhi", lat: 28.6139, lon: 77.209, zoom: 8.5 },
  { name: "Kochi", state: "Kerala", lat: 9.9312, lon: 76.2673, zoom: 9 },
  { name: "Visakhapatnam", state: "Andhra Pradesh", lat: 17.6868, lon: 83.2185, zoom: 8.5 },
  { name: "Bhubaneswar", state: "Odisha", lat: 20.2961, lon: 85.8245, zoom: 8.5 },
];

export const LiveMapView: React.FC<{ embedded?: boolean }> = ({ embedded = false }) => {
  const { selectedLocation, setSelectedLocation, setActiveSection } = useAppStore();
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);

  const [leftOpen, setLeftOpen] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth >= 1024 : true
  );
  const [rightOpen, setRightOpen] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth >= 1024 : true
  );

  const [layers, setLayers] = useState<Record<LayerKey, boolean>>({
    radar: true,
    temperature: false,
    wind_speed: false,
    wind_direction: true,
    cloud_cover: false,
    humidity: false,
    pressure: false,
    warning_polygons: true,
    storm_track: true,
    lightning: false,
  });

  const [frameIdx, setFrameIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(750);
  const [opacity, setOpacity] = useState(0.65);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [clickedInfo, setClickedInfo] = useState<{
    lat: number;
    lon: number;
    temp?: number | null;
    rain?: number | null;
    wind?: number | null;
    windDir?: number | null;
    humidity?: number | null;
    pressure?: number | null;
    source?: string;
    updatedAt?: string | null;
    error?: string;
    loading?: boolean;
  } | null>(null);

  const { data: radar } = useQuery({
    queryKey: ["rain-radar"],
    queryFn: () => api.getRadar(false),
    refetchInterval: 5 * 60 * 1000,
  });

  const { data: windSamples } = useQuery({
    queryKey: ["wind-samples"],
    queryFn: () => api.getWindSamples(),
    refetchInterval: 10 * 60 * 1000,
  });

  const { data: warningGeo } = useQuery({
    queryKey: ["warning-polygons"],
    queryFn: () => api.getWarningPolygons(),
  });

  const frames = radar?.frames || [];
  useEffect(() => {
    if (frames.length > 0 && frameIdx >= frames.length) {
      setFrameIdx(frames.length - 1);
    }
  }, [frames.length, frameIdx]);

  // Animation loop
  useEffect(() => {
    if (!playing || frames.length <= 1) return;
    const id = window.setInterval(() => {
      setFrameIdx((prev) => (prev + 1) % frames.length);
    }, speedMs);
    return () => window.clearInterval(id);
  }, [playing, frames.length, speedMs]);

  // Sync fullscreen state on Esc
  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  // Initialize MapLibre once
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: MAP_STYLE,
      center: [selectedLocation.longitude, selectedLocation.latitude],
      zoom: embedded ? 6 : 7.5,
      attributionControl: { compact: true },
    });

    map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");

    map.on("click", async (e) => {
      const { lng, lat } = e.lngLat;
      setClickedInfo({ lat, lon: lng, loading: true });

      if (popupRef.current) popupRef.current.remove();
      popupRef.current = new maplibregl.Popup({ closeButton: true, maxWidth: "300px" })
        .setLngLat([lng, lat])
        .setHTML(
          `<div style="font-size:11px;font-family:monospace;">Loading weather for ${lat.toFixed(3)}, ${lng.toFixed(3)}...</div>`
        )
        .addTo(map);

      try {
        const res = await api.getCurrentWeather(lat, lng);
        const fc = res.forecast_current || {};
        const info = {
          lat,
          lon: lng,
          temp: fc.temperature as number | null,
          rain: fc.precipitation as number | null,
          wind: fc.wind_speed as number | null,
          windDir: fc.wind_direction as number | null,
          humidity: fc.humidity as number | null,
          pressure: fc.pressure as number | null,
          source: res.source.source_name,
          updatedAt: res.source.fetched_at,
          loading: false,
        };
        setClickedInfo(info);
        if (popupRef.current) {
          popupRef.current.setHTML(`
            <div style="font-size:11px;line-height:1.5;">
              <div style="font-weight:700;color:#e2e8f0;margin-bottom:4px;">${lat.toFixed(4)}°N, ${lng.toFixed(4)}°E</div>
              <div style="color:#38bdf8;font-family:monospace;font-size:9px;margin-bottom:6px;">FORECAST (MODEL) · ${res.source.source_name}</div>
              <div>Temp: <b>${info.temp ?? "Unavailable"} °C</b></div>
              <div>Rain: <b>${info.rain ?? "Unavailable"} mm</b></div>
              <div>Wind: <b>${info.wind ?? "Unavailable"} km/h</b> (${info.windDir ?? "—"}° FROM)</div>
              <div>Humidity: <b>${info.humidity ?? "Unavailable"}%</b> · Pressure: <b>${info.pressure ?? "Unavailable"} hPa</b></div>
              <div style="margin-top:6px;padding-top:4px;border-top:1px solid #1e2e4f;color:#94a3b8;font-size:9px;">
                Observation: ${res.observation ? "Available" : "IMD auth required"}<br/>
                Fetched: ${res.source.fetched_at ? formatIST(res.source.fetched_at) : "Unavailable"}
              </div>
            </div>
          `);
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Failed to load point weather.";
        setClickedInfo({ lat, lon: lng, error: msg, loading: false });
        if (popupRef.current) {
          popupRef.current.setHTML(`<div style="color:#fda4af;font-size:11px;">${msg}</div>`);
        }
      }
    });

    map.once("load", () => map.resize());
    mapRef.current = map;

    // ResizeObserver keeps map canvas 100% fit whenever panels open/close or window resizes
    const ro = new ResizeObserver(() => {
      map.resize();
    });
    ro.observe(mapContainerRef.current);

    return () => {
      ro.disconnect();
      map.remove();
      mapRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Recenter when user selects a city
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.flyTo({ center: [selectedLocation.longitude, selectedLocation.latitude], duration: 700 });
  }, [selectedLocation.latitude, selectedLocation.longitude]);

  // Extra resize kick when left/right sidebars animate
  useEffect(() => {
    const t = window.setTimeout(() => mapRef.current?.resize(), 220);
    return () => window.clearTimeout(t);
  }, [leftOpen, rightOpen, isFullscreen]);

  // Update RainViewer raster layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const applyRadar = () => {
      if (!map.isStyleLoaded()) return;
      const activeFrame = frames[frameIdx];
      const layerId = "rainviewer-radar-layer";
      const sourceId = "rainviewer-radar-src";

      if (!layers.radar || !activeFrame) {
        if (map.getLayer(layerId)) map.removeLayer(layerId);
        if (map.getSource(sourceId)) map.removeSource(sourceId);
        return;
      }

      if (map.getLayer(layerId)) map.removeLayer(layerId);
      if (map.getSource(sourceId)) map.removeSource(sourceId);

      map.addSource(sourceId, {
        type: "raster",
        tiles: [activeFrame.tile_url_template],
        tileSize: 256,
        maxzoom: radar?.max_zoom || 7,
        attribution: "Weather data by RainViewer",
      });

      map.addLayer({
        id: layerId,
        type: "raster",
        source: sourceId,
        paint: {
          "raster-opacity": opacity,
          "raster-fade-duration": 0,
        },
      });
    };

    if (map.isStyleLoaded()) applyRadar();
    else map.once("load", applyRadar);
  }, [layers.radar, frames, frameIdx, opacity, radar?.max_zoom]);

  // Update wind sample points layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const applyWind = () => {
      if (!map.isStyleLoaded()) return;
      const srcId = "wind-samples-src";
      const circleId = "wind-samples-circle";
      const labelId = "wind-samples-label";
      const features = (windSamples?.samples || []).map((s) => ({
        type: "Feature" as const,
        geometry: { type: "Point" as const, coordinates: [s.longitude, s.latitude] },
        properties: {
          name: s.name,
          label: `${s.name}\n${s.wind_speed_kmh?.toFixed(0) ?? "—"} km/h ${s.wind_compass ?? ""}`,
          speed: s.wind_speed_kmh ?? 0,
        },
      }));
      const geo: GeoJSON.FeatureCollection = { type: "FeatureCollection", features };
      const show = (layers.wind_speed || layers.wind_direction) && features.length > 0;

      if (!show) {
        if (map.getLayer(labelId)) map.removeLayer(labelId);
        if (map.getLayer(circleId)) map.removeLayer(circleId);
        if (map.getSource(srcId)) map.removeSource(srcId);
        return;
      }

      if (map.getSource(srcId)) {
        (map.getSource(srcId) as maplibregl.GeoJSONSource).setData(geo);
      } else {
        map.addSource(srcId, { type: "geojson", data: geo });
        map.addLayer({
          id: circleId,
          type: "circle",
          source: srcId,
          paint: {
            "circle-radius": 6,
            "circle-color": [
              "interpolate",
              ["linear"],
              ["get", "speed"],
              0, "#38bdf8",
              20, "#22d3ee",
              40, "#fbbf24",
              60, "#f87171",
            ],
            "circle-stroke-width": 1.5,
            "circle-stroke-color": "#0a111f",
          },
        });
        map.addLayer({
          id: labelId,
          type: "symbol",
          source: srcId,
          layout: {
            "text-field": ["get", "label"],
            "text-size": 10,
            "text-offset": [0, 1.5],
            "text-anchor": "top",
          },
          paint: {
            "text-color": "#cbd5e1",
            "text-halo-color": "#060b14",
            "text-halo-width": 1,
          },
        });
      }
    };
    if (map.isStyleLoaded()) applyWind();
    else map.once("load", applyWind);
  }, [layers.wind_speed, layers.wind_direction, windSamples]);

  // Update warning polygons layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const applyWarnings = () => {
      if (!map.isStyleLoaded()) return;
      const srcId = "warnings-src";
      const fillId = "warnings-fill";
      const hasFeatures = warningGeo && warningGeo.features && warningGeo.features.length > 0;
      if (!layers.warning_polygons || !hasFeatures) {
        if (map.getLayer(fillId)) map.removeLayer(fillId);
        if (map.getSource(srcId)) map.removeSource(srcId);
        return;
      }
      if (!map.getSource(srcId)) {
        map.addSource(srcId, { type: "geojson", data: warningGeo });
        map.addLayer({
          id: fillId,
          type: "fill",
          source: srcId,
          paint: {
            "fill-color": [
              "match",
              ["get", "severity"],
              "RED", "#ef4444",
              "ORANGE", "#f97316",
              "YELLOW", "#eab308",
              "#10b981",
            ],
            "fill-opacity": 0.25,
          },
        });
      }
    };
    if (map.isStyleLoaded()) applyWarnings();
    else map.once("load", applyWarnings);
  }, [layers.warning_polygons, warningGeo]);

  // Map navigation actions
  const panBy = (dx: number, dy: number) => mapRef.current?.panBy([dx, dy], { duration: 280 });
  const zoomIn = () => mapRef.current?.zoomIn({ duration: 220 });
  const zoomOut = () => mapRef.current?.zoomOut({ duration: 220 });
  const resetBearing = () => mapRef.current?.resetNorthPitch({ duration: 300 });
  const fitIndia = () => mapRef.current?.flyTo({ center: [79.0, 21.0], zoom: 4.5, duration: 700 });
  const centerChennai = () => {
    setSelectedLocation({ name: "Chennai", state: "Tamil Nadu", district: "Chennai", country: "India", latitude: 13.0827, longitude: 80.2707 });
    mapRef.current?.flyTo({ center: [80.2707, 13.0827], zoom: 8.5, duration: 700 });
  };
  const jumpTo = (loc: (typeof QUICK_LOCATIONS)[number]) => {
    if (loc.state !== "Ocean Basin") {
      setSelectedLocation({ name: loc.name, state: loc.state, country: "India", latitude: loc.lat, longitude: loc.lon });
    }
    mapRef.current?.flyTo({ center: [loc.lon, loc.lat], zoom: loc.zoom, duration: 750 });
  };
  const handleGeolocate = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      const { latitude, longitude } = pos.coords;
      setSelectedLocation({ name: "My Location", latitude, longitude, country: "Detected" });
      mapRef.current?.flyTo({ center: [longitude, latitude], zoom: 9, duration: 700 });
    });
  };
  const toggleFullscreen = async () => {
    if (!wrapperRef.current) return;
    if (!document.fullscreenElement) {
      await wrapperRef.current.requestFullscreen?.();
    } else {
      await document.exitFullscreen?.();
    }
  };

  const toggleLayer = (k: LayerKey) => setLayers((prev) => ({ ...prev, [k]: !prev[k] }));
  const activeFrame = frames[frameIdx];

  // Compact embedded preview on Overview tab
  if (embedded) {
    return (
      <div className="relative rounded-xl overflow-hidden border border-navy-700 bg-navy-900 h-[380px] w-full">
        <div ref={mapContainerRef} className="w-full h-full" />
        <div className="absolute top-2.5 left-2.5 z-10 flex items-center gap-1.5">
          <button
            onClick={fitIndia}
            className="px-2 py-1 rounded-lg bg-navy-900/95 border border-navy-700 text-[10px] font-medium text-slate-200 hover:border-sky-500 flex items-center gap-1"
          >
            <Globe className="h-3 w-3 text-sky-400" /> India
          </button>
          <button
            onClick={centerChennai}
            className="px-2 py-1 rounded-lg bg-navy-900/95 border border-navy-700 text-[10px] font-medium text-slate-200 hover:border-sky-500"
          >
            Chennai
          </button>
        </div>
        <div className="absolute top-2.5 right-2.5 z-10 flex flex-col gap-1">
          <button onClick={zoomIn} className="p-1.5 rounded bg-navy-900/95 border border-navy-700 hover:border-sky-500" aria-label="Zoom in"><Plus className="h-3.5 w-3.5" /></button>
          <button onClick={zoomOut} className="p-1.5 rounded bg-navy-900/95 border border-navy-700 hover:border-sky-500" aria-label="Zoom out"><Minus className="h-3.5 w-3.5" /></button>
        </div>
        <div className="absolute bottom-2.5 left-2.5 right-2.5 z-10 bg-navy-900/95 border border-navy-700 rounded-lg px-2.5 py-1.5 flex items-center gap-2">
          <button
            onClick={() => setPlaying((p) => !p)}
            disabled={frames.length <= 1}
            className="p-1 rounded bg-sky-500/20 text-sky-300 border border-sky-500/40"
            aria-label={playing ? "Pause radar" : "Play radar"}
          >
            {playing ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
          </button>
          <input
            type="range"
            min={0}
            max={Math.max(0, frames.length - 1)}
            value={frameIdx}
            onChange={(e) => setFrameIdx(Number(e.target.value))}
            disabled={!frames.length}
            className="flex-1 accent-sky-400"
          />
          <span className="text-[10px] font-mono text-slate-400 hidden sm:inline">
            {activeFrame ? formatIST(activeFrame.frame_timestamp, { timeOnly: true }) : "Unavailable"}
          </span>
        </div>
      </div>
    );
  }

  // Full-Viewport Fit Live Map Workspace with Collapsible Left & Right Navigation Bars
  return (
    <div ref={wrapperRef} className="relative flex w-full h-full overflow-hidden bg-navy-950">
      {/* LEFT NAVIGATION BAR — Quick Cities, Basins & Map Jump Buttons */}
      <aside
        className={`relative z-20 shrink-0 h-full bg-navy-900/95 border-r border-navy-700/90 flex flex-col transition-all duration-200 overflow-hidden ${
          leftOpen ? "w-56" : "w-0 border-r-0"
        }`}
      >
        <div className="w-56 h-full flex flex-col">
          <div className="h-11 px-3 border-b border-navy-700/80 flex items-center justify-between shrink-0">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-200 flex items-center gap-1.5">
              <Navigation className="h-3.5 w-3.5 text-sky-400" />
              Locations &amp; Regions
            </span>
            <button
              onClick={() => setLeftOpen(false)}
              className="p-1 rounded hover:bg-navy-800 text-slate-400 hover:text-white"
              title="Collapse left navigation bar"
              aria-label="Collapse left navigation bar"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
          </div>

          <div className="p-2 border-b border-navy-800 grid grid-cols-2 gap-1.5 shrink-0">
            <button
              onClick={fitIndia}
              className="px-2 py-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-200 text-[11px] font-medium hover:bg-sky-500/25 flex items-center justify-center gap-1"
            >
              <Globe className="h-3 w-3" /> India
            </button>
            <button
              onClick={handleGeolocate}
              className="px-2 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-[11px] font-medium hover:bg-emerald-500/25 flex items-center justify-center gap-1"
            >
              <Crosshair className="h-3 w-3" /> Locate
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-0.5">
            {QUICK_LOCATIONS.map((loc) => {
              const active = selectedLocation.name === loc.name;
              return (
                <button
                  key={loc.name}
                  onClick={() => jumpTo(loc)}
                  className={`w-full px-2.5 py-2 rounded-lg text-left text-xs flex items-center justify-between gap-2 transition-colors ${
                    active
                      ? "bg-sky-500/15 text-sky-200 border border-sky-500/30"
                      : "text-slate-300 hover:bg-navy-800/80 border border-transparent"
                  }`}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <MapPin className={`h-3.5 w-3.5 shrink-0 ${active ? "text-sky-400" : "text-slate-500"}`} />
                    <div className="truncate">
                      <p className="font-medium truncate">{loc.name}</p>
                      <p className="text-[10px] text-slate-500 truncate">{loc.state}</p>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          <div className="p-2.5 border-t border-navy-800 space-y-1.5 shrink-0">
            <button
              onClick={() => setActiveSection("storms")}
              className="w-full px-2.5 py-1.5 rounded-lg bg-navy-850 border border-navy-700 hover:border-amber-500/50 text-[11px] text-slate-200 flex items-center justify-center gap-1.5"
            >
              <Compass className="h-3.5 w-3.5 text-amber-400" /> Storm Tracker
            </button>
            <button
              onClick={() => setActiveSection("overview")}
              className="w-full px-2.5 py-1.5 rounded-lg bg-navy-850 border border-navy-700 hover:border-sky-500/50 text-[11px] text-slate-300"
            >
              ← Back to Overview
            </button>
          </div>
        </div>
      </aside>

      {/* CENTER FULL-FIT MAP CANVAS */}
      <div className="relative flex-1 min-w-0 h-full overflow-hidden">
        <div ref={mapContainerRef} className="w-full h-full" />

        {/* TOP-LEFT MAP BAR: Left Toggle + Badges + Quick Pan/View Buttons */}
        <div className="absolute top-3 left-3 z-10 flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => setLeftOpen((v) => !v)}
            className="px-2.5 py-1.5 rounded-lg bg-navy-900/95 border border-navy-700 hover:border-sky-500 text-xs font-medium text-slate-100 flex items-center gap-1.5 shadow-lg"
            title={leftOpen ? "Hide left location bar" : "Show left location bar"}
            aria-label={leftOpen ? "Hide left location bar" : "Show left location bar"}
          >
            <PanelLeft className="h-3.5 w-3.5 text-sky-400" />
            <span className="hidden sm:inline">{leftOpen ? "Hide Nav" : "Locations"}</span>
          </button>

          <button
            onClick={centerChennai}
            className="px-2.5 py-1.5 rounded-lg bg-navy-900/95 border border-navy-700 hover:border-sky-500 text-[11px] font-medium text-slate-200 shadow-lg"
          >
            Chennai
          </button>

          <button
            onClick={fitIndia}
            className="px-2.5 py-1.5 rounded-lg bg-navy-900/95 border border-navy-700 hover:border-sky-500 text-[11px] font-medium text-slate-200 flex items-center gap-1 shadow-lg"
          >
            <Globe className="h-3.5 w-3.5 text-sky-400" />
            <span className="hidden md:inline">India View</span>
          </button>

          <div className="hidden xl:flex items-center gap-1 bg-navy-900/90 border border-navy-700 rounded-lg px-2 py-1 shadow-lg">
            <DataTypeBadge type="RADAR" compact />
            <DataTypeBadge type="FORECAST" compact />
          </div>
        </div>

        {/* TOP-RIGHT MAP BAR: Fullscreen + Right Toggle */}
        <div className="absolute top-3 right-3 z-10 flex items-center gap-1.5">
          <button
            onClick={toggleFullscreen}
            className="p-1.5 rounded-lg bg-navy-900/95 border border-navy-700 hover:border-sky-500 text-slate-200 shadow-lg"
            title={isFullscreen ? "Exit fullscreen" : "Fullscreen map"}
            aria-label="Toggle fullscreen"
          >
            {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </button>

          <button
            onClick={() => setRightOpen((v) => !v)}
            className="px-2.5 py-1.5 rounded-lg bg-navy-900/95 border border-navy-700 hover:border-sky-500 text-xs font-medium text-slate-100 flex items-center gap-1.5 shadow-lg"
            title={rightOpen ? "Hide right layers bar" : "Show right layers bar"}
            aria-label={rightOpen ? "Hide right layers bar" : "Show right layers bar"}
          >
            <span className="hidden sm:inline">{rightOpen ? "Hide Layers" : "Layers"}</span>
            <PanelRight className="h-3.5 w-3.5 text-sky-400" />
          </button>
        </div>

        {/* FLOATING LEFT & RIGHT EDGE NAV ARROWS (Pan Left / Pan Right quickly) */}
        <button
          onClick={() => panBy(-240, 0)}
          className="absolute left-3 top-1/2 -translate-y-1/2 z-10 p-2 rounded-full bg-navy-900/90 border border-navy-600/90 hover:border-sky-400 hover:bg-navy-800 text-slate-200 shadow-xl transition-colors"
          title="Pan map left"
          aria-label="Pan map left"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>

        <button
          onClick={() => panBy(240, 0)}
          className="absolute right-3 top-1/2 -translate-y-1/2 z-10 p-2 rounded-full bg-navy-900/90 border border-navy-600/90 hover:border-sky-400 hover:bg-navy-800 text-slate-200 shadow-xl transition-colors"
          title="Pan map right"
          aria-label="Pan map right"
        >
          <ArrowRight className="h-4 w-4" />
        </button>

        {/* RIGHT-SIDE VERTICAL ZOOM & D-PAD CONTROLS */}
        <div className="absolute right-3 bottom-24 z-10 flex flex-col items-center gap-1.5">
          <div className="bg-navy-900/95 border border-navy-700 rounded-xl p-1 shadow-xl flex flex-col items-center">
            <button
              onClick={() => panBy(0, -180)}
              className="p-1.5 rounded hover:bg-navy-800 text-slate-200"
              title="Pan up"
              aria-label="Pan map up"
            >
              <ArrowUp className="h-3.5 w-3.5" />
            </button>
            <div className="flex items-center">
              <button
                onClick={() => panBy(-180, 0)}
                className="p-1.5 rounded hover:bg-navy-800 text-slate-200"
                title="Pan left"
                aria-label="Pan left"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={resetBearing}
                className="p-1.5 rounded hover:bg-navy-800 text-sky-400"
                title="Reset north"
                aria-label="Reset map bearing to north"
              >
                <Compass className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={() => panBy(180, 0)}
                className="p-1.5 rounded hover:bg-navy-800 text-slate-200"
                title="Pan right"
                aria-label="Pan right"
              >
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <button
              onClick={() => panBy(0, 180)}
              className="p-1.5 rounded hover:bg-navy-800 text-slate-200"
              title="Pan down"
              aria-label="Pan map down"
            >
              <ArrowDown className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="bg-navy-900/95 border border-navy-700 rounded-xl overflow-hidden shadow-xl flex flex-col divide-y divide-navy-800">
            <button
              onClick={zoomIn}
              className="p-2 hover:bg-navy-800 text-slate-100"
              title="Zoom in"
              aria-label="Zoom in"
            >
              <Plus className="h-4 w-4" />
            </button>
            <button
              onClick={zoomOut}
              className="p-2 hover:bg-navy-800 text-slate-100"
              title="Zoom out"
              aria-label="Zoom out"
            >
              <Minus className="h-4 w-4" />
            </button>
            <button
              onClick={handleGeolocate}
              className="p-2 hover:bg-navy-800 text-emerald-400"
              title="My location"
              aria-label="Go to my location"
            >
              <Crosshair className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Radar unavailable notice */}
        {layers.radar && radar && !radar.available && (
          <div className="absolute top-14 left-3 z-10 bg-amber-950/90 border border-amber-500/40 text-amber-200 text-xs px-3 py-2 rounded-lg flex items-center gap-2 shadow-lg">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            Radar data currently unavailable.
          </div>
        )}

        {/* Bottom Floating Radar Timeline Bar */}
        <div className="absolute bottom-3 left-3 right-3 z-10 bg-navy-900/95 backdrop-blur border border-navy-700 rounded-xl px-3 py-2 flex flex-wrap items-center gap-3 shadow-2xl">
          <div className="flex items-center gap-1">
            <button
              onClick={() => setFrameIdx((p) => (p - 1 + Math.max(1, frames.length)) % Math.max(1, frames.length))}
              disabled={!frames.length}
              className="p-1.5 rounded hover:bg-navy-800 disabled:opacity-40"
              aria-label="Previous radar frame"
            >
              <SkipBack className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => setPlaying((p) => !p)}
              disabled={frames.length <= 1}
              className="p-1.5 rounded bg-sky-500/20 text-sky-300 border border-sky-500/40 hover:bg-sky-500/30 disabled:opacity-40"
              aria-label={playing ? "Pause radar animation" : "Play radar animation"}
            >
              {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            </button>
            <button
              onClick={() => setFrameIdx((p) => (p + 1) % Math.max(1, frames.length))}
              disabled={!frames.length}
              className="p-1.5 rounded hover:bg-navy-800 disabled:opacity-40"
              aria-label="Next radar frame"
            >
              <SkipForward className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="flex-1 min-w-[140px]">
            <input
              type="range"
              min={0}
              max={Math.max(0, frames.length - 1)}
              value={frameIdx}
              onChange={(e) => setFrameIdx(Number(e.target.value))}
              disabled={!frames.length}
              className="w-full accent-sky-400"
            />
            <div className="flex items-center justify-between text-[10px] font-mono text-slate-400">
              <span>
                {activeFrame
                  ? `${activeFrame.frame_type.toUpperCase()} · ${formatIST(activeFrame.frame_timestamp)}`
                  : "Radar data currently unavailable."}
              </span>
              <span>{frames.length ? `${frameIdx + 1}/${frames.length}` : "0/0"}</span>
            </div>
          </div>

          <div className="flex items-center gap-3 text-[10px] text-slate-400">
            <label className="hidden sm:flex items-center gap-1.5">
              Opacity
              <input
                type="range"
                min={0.1}
                max={1}
                step={0.05}
                value={opacity}
                onChange={(e) => setOpacity(Number(e.target.value))}
                className="w-16 accent-sky-400"
              />
            </label>
            <select
              value={speedMs}
              onChange={(e) => setSpeedMs(Number(e.target.value))}
              className="bg-navy-950 border border-navy-700 rounded px-1.5 py-0.5 text-[10px]"
              aria-label="Radar animation speed"
            >
              <option value={1200}>0.5x</option>
              <option value={750}>1x</option>
              <option value={380}>2x</option>
            </select>
          </div>
        </div>
      </div>

      {/* RIGHT NAVIGATION BAR — Layers, Legend, Point Details & Notices */}
      <aside
        className={`relative z-20 shrink-0 h-full bg-navy-900/95 border-l border-navy-700/90 flex flex-col transition-all duration-200 overflow-hidden ${
          rightOpen ? "w-72" : "w-0 border-l-0"
        }`}
      >
        <div className="w-72 h-full flex flex-col">
          <div className="h-11 px-3 border-b border-navy-700/80 flex items-center justify-between shrink-0">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-200 flex items-center gap-1.5">
              <SlidersHorizontal className="h-3.5 w-3.5 text-sky-400" />
              Map Layers &amp; Legend
            </span>
            <button
              onClick={() => setRightOpen(false)}
              className="p-1 rounded hover:bg-navy-800 text-slate-400 hover:text-white"
              title="Collapse right layers bar"
              aria-label="Collapse right layers bar"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                <Layers className="h-3.5 w-3.5 text-sky-400" />
                Switchable Layers
              </div>
              <div className="space-y-1 text-xs">
                {(
                  [
                    ["radar", "Precipitation Radar (RainViewer)"],
                    ["wind_direction", "Wind Direction Points (FROM)"],
                    ["wind_speed", "Wind Speed Points"],
                    ["temperature", "Temperature (click map)"],
                    ["cloud_cover", "Cloud Coverage (click map)"],
                    ["humidity", "Humidity (click map)"],
                    ["pressure", "Pressure MSLP (click map)"],
                    ["warning_polygons", "Official Warning Polygons (IMD)"],
                    ["storm_track", "Storm / Cyclone Track (IMD)"],
                    ["lightning", "Lightning Feed (IMD Auth)"],
                  ] as Array<[LayerKey, string]>
                ).map(([k, label]) => (
                  <label
                    key={k}
                    className="flex items-center justify-between gap-2 py-1 px-1.5 rounded hover:bg-navy-800/70 cursor-pointer text-slate-300"
                  >
                    <span className="text-[11px]">{label}</span>
                    <input
                      type="checkbox"
                      checked={layers[k]}
                      onChange={() => toggleLayer(k)}
                      className="accent-sky-400 rounded"
                    />
                  </label>
                ))}
              </div>
            </div>

            <div className="pt-3 border-t border-navy-800 space-y-2 text-xs">
              <p className="font-semibold text-slate-200 text-[11px] uppercase tracking-wider">Radar Legend</p>
              <div className="h-2.5 rounded-full bg-gradient-to-r from-sky-300/30 via-blue-500 to-indigo-700" />
              <div className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>Light</span>
                <span>Moderate</span>
                <span>Heavy</span>
              </div>
              <p className="text-[10px] text-slate-500 leading-relaxed">
                Click anywhere on the map for live point weather. Official warning polygons render only when supplied by IMD.
              </p>
            </div>

            {clickedInfo && (
              <div className="pt-3 border-t border-navy-800 space-y-1.5 text-xs">
                <p className="font-semibold text-slate-200 text-[11px] uppercase tracking-wider">Selected Point</p>
                <p className="font-mono text-[10px] text-slate-400">
                  {clickedInfo.lat.toFixed(4)}°N, {clickedInfo.lon.toFixed(4)}°E
                </p>
                {clickedInfo.loading ? (
                  <p className="text-slate-400">Fetching weather...</p>
                ) : clickedInfo.error ? (
                  <p className="text-rose-300">{clickedInfo.error}</p>
                ) : (
                  <div className="space-y-1 pt-1 bg-navy-850 rounded-lg p-2.5 border border-navy-700">
                    <DataTypeBadge type="FORECAST" compact />
                    <p>Temp: <b>{clickedInfo.temp ?? "Unavailable"} °C</b></p>
                    <p>Rain: <b>{clickedInfo.rain ?? "Unavailable"} mm</b></p>
                    <p>Wind: <b>{clickedInfo.wind ?? "Unavailable"} km/h</b></p>
                    <p>Humidity: <b>{clickedInfo.humidity ?? "Unavailable"}%</b></p>
                    <p>Pressure: <b>{clickedInfo.pressure ?? "Unavailable"} hPa</b></p>
                  </div>
                )}
              </div>
            )}

            <NoticeBanner variant="info" title="Attribution & Limits">
              RainViewer public radar: Universal Blue, past ~2h frames, max zoom 7. Base map © OpenStreetMap contributors © CARTO. Lightning requires authorized IMD access.
            </NoticeBanner>
          </div>
        </div>
      </aside>
    </div>
  );
};
