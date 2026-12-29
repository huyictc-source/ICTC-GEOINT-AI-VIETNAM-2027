"use client";

import { useEffect, useRef, useState } from "react";
import type L from "leaflet";

export interface MapMarkerPoint {
  id: string;
  label: string;
  sublabel?: string;
  latitude: number;
  longitude: number;
  score?: number;
  isPrimary?: boolean;
}

interface VietnamMapProps {
  points: MapMarkerPoint[];
  heightClass?: string;
}

type BasemapKey = "street" | "satellite" | "dark" | "osm";

const BASEMAPS: Record<
  BasemapKey,
  { label: string; url: string; attribution: string; subdomains?: string }
> = {
  street: {
    label: "Đường phố",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri — Street Map (WGS84)",
  },
  satellite: {
    label: "Vệ tinh",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics",
  },
  dark: {
    label: "Nền tối",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri — Dark Gray Canvas",
  },
  osm: {
    label: "OSM Chuẩn",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors",
  },
};

export default function VietnamMap({
  points,
  heightClass = "h-80",
}: VietnamMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const leafletRef = useRef<typeof L | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const [mapReady, setMapReady] = useState(false);
  const [basemap, setBasemap] = useState<BasemapKey>("street");
  const [tileError, setTileError] = useState(false);

  // Initialize Leaflet map once
  useEffect(() => {
    let active = true;
    let resizeObserver: ResizeObserver | null = null;
    let invalidateTimer: ReturnType<typeof setTimeout> | null = null;

    async function initMap() {
      if (!containerRef.current || mapRef.current) return;
      const leaflet = (await import("leaflet")).default;
      if (!active || !containerRef.current) return;

      leafletRef.current = leaflet;
      const map = leaflet.map(containerRef.current, {
        center: [16.0544, 106.5],
        zoom: 5,
        scrollWheelZoom: true,
        zoomControl: true,
      });

      const group = leaflet.layerGroup().addTo(map);
      mapRef.current = map;
      layerGroupRef.current = group;

      // Ensure Leaflet recalculates dimensions after layout settles or container resizes
      invalidateTimer = setTimeout(() => {
        if (active && mapRef.current) {
          mapRef.current.invalidateSize();
        }
      }, 150);

      if (typeof ResizeObserver !== "undefined" && containerRef.current) {
        resizeObserver = new ResizeObserver(() => {
          if (mapRef.current) {
            mapRef.current.invalidateSize();
          }
        });
        resizeObserver.observe(containerRef.current);
      }

      setMapReady(true);
    }

    initMap();

    return () => {
      active = false;
      if (invalidateTimer) clearTimeout(invalidateTimer);
      if (resizeObserver) resizeObserver.disconnect();
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        tileLayerRef.current = null;
        layerGroupRef.current = null;
      }
      setMapReady(false);
    };
  }, []);

  // Switch tile layer when basemap changes or map becomes ready
  useEffect(() => {
    if (!mapReady || !mapRef.current || !leafletRef.current) return;
    const leaflet = leafletRef.current;
    const map = mapRef.current;

    if (tileLayerRef.current) {
      map.removeLayer(tileLayerRef.current);
      tileLayerRef.current = null;
    }

    setTileError(false);
    const cfg = BASEMAPS[basemap];
    const layer = leaflet.tileLayer(cfg.url, {
      attribution: cfg.attribution,
      maxZoom: 19,
      ...(cfg.subdomains ? { subdomains: cfg.subdomains } : {}),
    });

    let errCount = 0;
    layer.on("tileerror", () => {
      errCount += 1;
      if (errCount >= 3) {
        setTileError(true);
      }
    });
    layer.on("tileload", () => {
      setTileError(false);
    });

    layer.addTo(map);
    tileLayerRef.current = layer;
  }, [mapReady, basemap]);

  // Sync markers whenever points OR mapReady changes
  useEffect(() => {
    if (!mapReady || !mapRef.current || !layerGroupRef.current || !leafletRef.current) {
      return;
    }
    const leaflet = leafletRef.current;
    const map = mapRef.current;
    const group = layerGroupRef.current;

    group.clearLayers();

    if (points.length === 0) {
      map.setView([16.0544, 106.5], 5);
      return;
    }

    const latlngs: [number, number][] = [];
    for (const pt of points) {
      latlngs.push([pt.latitude, pt.longitude]);
      const marker = leaflet.circleMarker([pt.latitude, pt.longitude], {
        radius: pt.isPrimary ? 10 : 7,
        color: pt.isPrimary ? "#22d3ee" : "#fbbf24",
        fillColor: pt.isPrimary ? "#06b6d4" : "#f59e0b",
        fillOpacity: 0.9,
        weight: 2.5,
      });
      const scoreText =
        pt.score !== undefined ? ` — Tin cậy: ${(pt.score * 100).toFixed(1)}%` : "";
      marker.bindPopup(
        `<div style="color:#0f172a;font-size:12px;line-height:1.45">
          <strong>${pt.label}</strong>${scoreText}<br/>
          ${pt.sublabel ? `${pt.sublabel}<br/>` : ""}
          <code>${pt.latitude.toFixed(5)}, ${pt.longitude.toFixed(5)}</code>
        </div>`
      );
      marker.addTo(group);
      if (pt.isPrimary && points.length <= 5) {
        marker.openPopup();
      }
    }

    if (latlngs.length === 1) {
      map.setView(latlngs[0], 11);
    } else {
      const bounds = leaflet.latLngBounds(latlngs);
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 11 });
    }
    map.invalidateSize();
  }, [points, mapReady]);

  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-800 bg-slate-950">
      <div ref={containerRef} className={`w-full ${heightClass}`} />

      {/* Basemap Layer Switcher */}
      <div className="absolute top-2.5 right-2.5 z-[400] flex items-center gap-1 rounded-lg border border-slate-700/80 bg-slate-950/85 p-1 backdrop-blur">
        {(Object.keys(BASEMAPS) as BasemapKey[]).map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setBasemap(key)}
            className={`rounded-md px-2 py-1 text-[11px] font-medium transition ${
              basemap === key
                ? "bg-cyan-500/25 text-cyan-200 border border-cyan-500/40"
                : "text-slate-300 hover:bg-slate-800"
            }`}
          >
            {BASEMAPS[key].label}
          </button>
        ))}
      </div>

      {tileError && (
        <div className="absolute top-12 right-2.5 z-[400] max-w-xs rounded-lg border border-amber-500/40 bg-amber-950/90 px-3 py-1.5 text-[11px] text-amber-200 backdrop-blur">
          Không tải được lớp nền này (kiểm tra mạng hoặc thử chuyển sang lớp bản đồ khác).
        </div>
      )}

      <div className="pointer-events-none absolute bottom-2 left-2 z-[400] rounded-md bg-slate-950/80 px-2.5 py-1 text-[11px] text-slate-300 backdrop-blur">
        Bản đồ nguồn mở ({BASEMAPS[basemap].label} · WGS84)
      </div>
    </div>
  );
}
