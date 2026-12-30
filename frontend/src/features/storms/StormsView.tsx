import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { useQuery } from "@tanstack/react-query";
import { Compass, ExternalLink } from "lucide-react";
import { api } from "../../services/api";
import { DataTypeBadge, ProviderStatusBadge } from "../../components/Badges";
import { LoadingPanel, NoticeBanner, SectionHeader } from "../../components/MetricCard";
import { formatIST } from "../../utils/format";

const MAP_STYLE =
  (import.meta.env.VITE_MAP_STYLE_URL as string | undefined) ||
  "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json";

export const StormsView: React.FC = () => {
  const mapRef = useRef<maplibregl.Map | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [selectedStormIdx, setSelectedStormIdx] = useState(0);
  const [pointIdx, setPointIdx] = useState(0);

  const stormsQ = useQuery({
    queryKey: ["storms-active"],
    queryFn: () => api.getActiveStorms(),
    refetchInterval: 5 * 60 * 1000,
  });

  const storms = stormsQ.data?.storms || [];
  const activeStorm = storms[selectedStormIdx] || null;
  const trackPoints = activeStorm?.track_points || [];
  const activePoint = trackPoints[pointIdx] || null;

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: MAP_STYLE,
      center: [85.0, 14.0], // Bay of Bengal / Indian Ocean focus
      zoom: 4.5,
      attributionControl: { compact: false },
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !activeStorm) return;
    const draw = () => {
      if (!map.isStyleLoaded()) return;
      const obs = trackPoints.filter((p) => p.point_type === "OBSERVED");
      const fc = trackPoints.filter((p) => p.point_type === "OFFICIAL_FORECAST");

      // Official uncertainty cone ONLY when supplied by upstream agency
      if (activeStorm.uncertainty_cone_geojson && !map.getSource("cone-src")) {
        map.addSource("cone-src", { type: "geojson", data: activeStorm.uncertainty_cone_geojson });
        map.addLayer({
          id: "cone-fill",
          type: "fill",
          source: "cone-src",
          paint: { "fill-color": "#f97316", "fill-opacity": 0.18 },
        });
      }

      // Observed track (solid line)
      if (obs.length >= 2) {
        const obsLine: GeoJSON.FeatureCollection = {
          type: "FeatureCollection",
          features: [
            {
              type: "Feature",
              properties: {},
              geometry: {
                type: "LineString",
                coordinates: obs.map((p) => [p.longitude, p.latitude]),
              },
            },
          ],
        };
        if (map.getSource("obs-line")) {
          (map.getSource("obs-line") as maplibregl.GeoJSONSource).setData(obsLine);
        } else {
          map.addSource("obs-line", { type: "geojson", data: obsLine });
          map.addLayer({
            id: "obs-line-layer",
            type: "line",
            source: "obs-line",
            paint: { "line-color": "#38bdf8", "line-width": 3 },
          });
        }
      }

      // Official forecast track (dashed line)
      if (fc.length >= 1) {
        const startCoords = obs.length ? [[obs[obs.length - 1].longitude, obs[obs.length - 1].latitude]] : [];
        const fcLine: GeoJSON.FeatureCollection = {
          type: "FeatureCollection",
          features: [
            {
              type: "Feature",
              properties: {},
              geometry: {
                type: "LineString",
                coordinates: [...startCoords, ...fc.map((p) => [p.longitude, p.latitude])],
              },
            },
          ],
        };
        if (map.getSource("fc-line")) {
          (map.getSource("fc-line") as maplibregl.GeoJSONSource).setData(fcLine);
        } else {
          map.addSource("fc-line", { type: "geojson", data: fcLine });
          map.addLayer({
            id: "fc-line-layer",
            type: "line",
            source: "fc-line",
            paint: { "line-color": "#f59e0b", "line-width": 2.5, "line-dasharray": [3, 2] },
          });
        }
      }
    };
    if (map.isStyleLoaded()) draw();
    else map.once("load", draw);
  }, [activeStorm, trackPoints]);

  if (stormsQ.isLoading) return <LoadingPanel label="Checking official cyclone feeds..." />;

  return (
    <div className="space-y-4">
      <SectionHeader
        title="Storm & Cyclone Tracker"
        subtitle="Official observed tracks (solid), official forecast paths (dashed), and uncertainty cones only when published"
        right={
          <div className="flex items-center gap-2">
            {stormsQ.data && <ProviderStatusBadge status={stormsQ.data.provider_status} />}
            <DataTypeBadge type="OFFICIAL_WARNING" />
          </div>
        }
      />

      <NoticeBanner variant="info" title="Official Data Policy">
        {stormsQ.data?.disclaimer || "RAINCAST never extrapolates cyclone paths or draws synthetic uncertainty cones."}
      </NoticeBanner>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 rounded-xl overflow-hidden border border-navy-700 bg-navy-900 relative">
          <div ref={containerRef} className="w-full h-[500px]" />
          {!activeStorm && (
            <div className="absolute inset-0 bg-navy-950/70 backdrop-blur-[1px] flex items-center justify-center p-6">
              <div className="max-w-md panel p-6 text-center space-y-3 border-navy-600">
                <Compass className="h-10 w-10 text-sky-400 mx-auto" />
                <p className="text-sm font-semibold text-slate-100">
                  No active cyclone track data available from the selected official source.
                </p>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Official cyclone tracks, wind warning polygons, and cones of uncertainty require authorized IMD API access (<code>cyclonetrack</code>, <code>cyclonewind</code>). RAINCAST never generates fictional storms.
                </p>
                <a
                  href="https://rsmcnewdelhi.imd.gov.in/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs text-sky-400 hover:underline pt-1"
                >
                  Open IMD RSMC New Delhi Official Portal <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>
          )}
          {trackPoints.length > 0 && (
            <div className="absolute bottom-3 left-3 right-3 bg-navy-900/95 border border-navy-700 rounded-lg px-3 py-2">
              <input
                type="range"
                min={0}
                max={trackPoints.length - 1}
                value={pointIdx}
                onChange={(e) => setPointIdx(Number(e.target.value))}
                className="w-full accent-sky-400"
              />
              {activePoint && (
                <div className="flex justify-between text-[10px] font-mono text-slate-300 mt-1">
                  <span>{activePoint.point_type} · {activePoint.latitude.toFixed(2)}°N, {activePoint.longitude.toFixed(2)}°E</span>
                  <span>{formatIST(activePoint.timestamp)}</span>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="panel p-4 space-y-4">
          <h2 className="text-sm font-semibold text-slate-200">Storm Detail Panel</h2>
          {activeStorm ? (
            <div className="space-y-3 text-xs">
              {storms.length > 1 && (
                <select
                  value={selectedStormIdx}
                  onChange={(e) => { setSelectedStormIdx(Number(e.target.value)); setPointIdx(0); }}
                  className="w-full bg-navy-950 border border-navy-700 rounded-lg px-2 py-1.5 text-xs"
                >
                  {storms.map((s, idx) => (
                    <option key={s.external_event_id} value={idx}>{s.storm_name}</option>
                  ))}
                </select>
              )}
              <div className="p-3 rounded-lg bg-navy-850 border border-navy-700 space-y-1">
                <p className="text-base font-bold text-slate-100">{activeStorm.storm_name}</p>
                <p className="text-sky-300 font-mono">{activeStorm.classification || "Classification unavailable"}</p>
                <p className="text-slate-400">Movement: {activeStorm.movement_direction || "Not reported"}</p>
                <p className="text-slate-400">Freshness: <span className="font-mono uppercase">{activeStorm.freshness_label}</span></p>
              </div>
              <div>
                <p className="text-slate-400 uppercase text-[10px] font-semibold">Affected Coastal Regions</p>
                <p className="text-slate-200 mt-1">{activeStorm.affected_regions || "Not specified"}</p>
              </div>
              <div>
                <p className="text-slate-400 uppercase text-[10px] font-semibold">Official Bulletin Summary</p>
                <p className="text-slate-300 mt-1 leading-relaxed">{activeStorm.bulletin_summary || "No bulletin summary provided."}</p>
              </div>
              <div className="pt-2 border-t border-navy-800 space-y-1 text-[11px] text-slate-400">
                <p>Agency: {activeStorm.source_agency}</p>
                <p>Updated: {formatIST(activeStorm.last_updated_at)}</p>
                {activeStorm.source_bulletin_url && (
                  <a href={activeStorm.source_bulletin_url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline inline-flex items-center gap-1">
                    Official Bulletin <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 space-y-3">
              <p>Monitoring North Indian Ocean (Bay of Bengal &amp; Arabian Sea).</p>
              <div className="p-3 rounded-lg bg-navy-850 border border-navy-700 space-y-1.5 text-[11px]">
                <p className="font-semibold text-slate-300">Track Map Legend</p>
                <p><span className="inline-block w-4 h-0.5 bg-sky-400 mr-2 align-middle" />Observed Historical Track (solid)</p>
                <p><span className="inline-block w-4 h-0.5 border-t-2 border-dashed border-amber-400 mr-2 align-middle" />Official Forecast Track (dashed)</p>
                <p><span className="inline-block w-3 h-3 bg-orange-500/30 border border-orange-500/60 mr-2 align-middle rounded-sm" />Official Cone of Uncertainty</p>
              </div>
              <p className="text-[11px] text-slate-500">
                Status: {stormsQ.data?.message}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
