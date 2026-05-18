"use client";

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Rectangle, Tooltip } from "react-leaflet";
import type { RegionInfo } from "@/lib/regions";
import DialectInfoCard from "./DialectInfoCard";

interface RegionsMapProps {
  regions: RegionInfo[];
  probabilities?: Record<string, number>;
  predictedRegion?: string;
}

// Leaflet must be imported client-side only
export default function RegionsMap({ regions, probabilities, predictedRegion }: RegionsMapProps) {
  const [mounted, setMounted] = useState(false);
  const [selectedRegion, setSelectedRegion] = useState<RegionInfo | null>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <div className="glass-card h-80 flex items-center justify-center text-slate-500">
        Loading map…
      </div>
    );
  }

  return (
    <>
      <MapInner
        regions={regions}
        probabilities={probabilities}
        predictedRegion={predictedRegion}
        onRegionClick={setSelectedRegion}
      />
      {selectedRegion && (
        <DialectInfoCard
          region={selectedRegion}
          probability={probabilities?.[selectedRegion.name]}
          onClose={() => setSelectedRegion(null)}
        />
      )}
    </>
  );
}

// Separated to ensure Leaflet is only imported after mount
function MapInner({
  regions,
  probabilities,
  predictedRegion,
  onRegionClick,
}: RegionsMapProps & { onRegionClick: (r: RegionInfo) => void }) {
  // Fix Leaflet default icon (Next.js build issue)
  useEffect(() => {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const L = require("leaflet");
    delete L.Icon.Default.prototype._getIconUrl;
    L.Icon.Default.mergeOptions({
      iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
      iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
      shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
    });
    // Import Leaflet CSS dynamically
    if (!document.getElementById("leaflet-css")) {
      const link = document.createElement("link");
      link.id = "leaflet-css";
      link.rel = "stylesheet";
      link.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      document.head.appendChild(link);
    }
  }, []);

  const getRadius = (regionName: string) => {
    if (!probabilities) return 16;
    const p = probabilities[regionName] ?? 0;
    return 14 + p * 32; // 14px min, 46px max
  };

  const isPredicted = (regionName: string) => regionName === predictedRegion;

  return (
    <div className="glass-card overflow-hidden" style={{ height: 380 }}>
      <MapContainer
        center={[40, -114]}
        zoom={5}
        style={{ height: "100%", width: "100%", background: "#0f172a" }}
        zoomControl={true}
        attributionControl={false}
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://carto.com/">CARTO</a>'
        />

        {regions.map((region) => (
          <div key={region.id}>
            {/* Bounding box rectangle */}
            <Rectangle
              bounds={region.bounds}
              pathOptions={{
                color: region.color,
                weight: 1,
                fill: true,
                fillColor: region.color,
                fillOpacity: 0.06,
                dashArray: "4 4",
              }}
            />

            {/* Pulse ring for predicted */}
            {isPredicted(region.name) && (
              <CircleMarker
                center={region.center}
                radius={getRadius(region.name) + 10}
                pathOptions={{
                  color: region.color,
                  weight: 2,
                  fill: false,
                  opacity: 0.5,
                }}
              />
            )}

            {/* Main circle marker */}
            <CircleMarker
              center={region.center}
              radius={getRadius(region.name)}
              pathOptions={{
                color: region.color,
                weight: 2,
                fillColor: region.color,
                fillOpacity: isPredicted(region.name) ? 0.85 : 0.45,
              }}
              eventHandlers={{ click: () => onRegionClick(region) }}
            >
              <Tooltip direction="top" offset={[0, -8]} permanent={false}>
                <span style={{ color: region.color, fontWeight: 600 }}>{region.name}</span>
                {probabilities && (
                  <span className="ml-2 text-gray-300">
                    {((probabilities[region.name] ?? 0) * 100).toFixed(1)}%
                  </span>
                )}
              </Tooltip>
            </CircleMarker>
          </div>
        ))}
      </MapContainer>
    </div>
  );
}
