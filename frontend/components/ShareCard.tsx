"use client";

import { useRef } from "react";
import { X, Download } from "lucide-react";
import type { PredictResponse } from "@/lib/api";
import type { RegionInfo } from "@/lib/regions";

interface ShareCardProps {
  result: PredictResponse;
  regions: RegionInfo[];
  onClose: () => void;
}

export default function ShareCard({ result, regions, onClose }: ShareCardProps) {
  const cardRef = useRef<HTMLDivElement>(null);
  const region = regions.find((r) => r.name === result.predicted_region);
  const color = region?.color ?? "#4daf4a";
  const sorted = Object.entries(result.all_probabilities).sort((a, b) => b[1] - a[1]);

  const handleDownload = async () => {
    if (!cardRef.current) return;
    const html2canvas = (await import("html2canvas")).default;
    const canvas = await html2canvas(cardRef.current, {
      backgroundColor: "#0f172a",
      scale: 2,
      useCORS: true,
    });
    const link = document.createElement("a");
    link.download = `bird-dialect-${result.predicted_region.replace(/\s+/g, "-").toLowerCase()}.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
      onClick={onClose}
    >
      <div className="max-w-md w-full" onClick={(e) => e.stopPropagation()}>
        {/* The downloadable card */}
        <div
          ref={cardRef}
          className="rounded-2xl overflow-hidden shadow-2xl"
          style={{ background: "#0f172a" }}
        >
          {/* Gradient header */}
          <div
            className="px-6 pt-6 pb-8"
            style={{
              background: `linear-gradient(135deg, ${color}33 0%, ${color}11 100%)`,
              borderBottom: `1px solid ${color}33`,
            }}
          >
            <div className="flex items-center gap-2 mb-1">
              <span className="text-2xl">🐦</span>
              <div>
                <p className="text-xs text-slate-400">White-crowned Sparrow</p>
                <p className="text-xs text-slate-500 italic">Zonotrichia leucophrys</p>
              </div>
            </div>
            <div className="mt-4">
              <p className="text-xs text-slate-400 mb-1">Predicted Dialect</p>
              <h2 className="text-2xl font-bold text-white">{result.predicted_region}</h2>
              <span
                className="inline-block mt-2 px-3 py-1 rounded-full text-sm font-semibold"
                style={{ backgroundColor: color + "33", color }}
              >
                {(result.confidence * 100).toFixed(1)}% confidence
              </span>
            </div>
          </div>

          {/* Confidence bars */}
          <div className="px-6 py-5">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-3">All Probabilities</p>
            <div className="space-y-2">
              {sorted.map(([name, prob]) => {
                const r = regions.find((x) => x.name === name);
                const c = r?.color ?? "#64748b";
                return (
                  <div key={name}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">{name}</span>
                      <span style={{ color: c }}>{(prob * 100).toFixed(1)}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-white/5">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${prob * 100}%`, backgroundColor: c }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Footer */}
          <div
            className="px-6 py-3 flex justify-between items-center"
            style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}
          >
            <p className="text-xs text-slate-600">Bird Dialect Atlas</p>
            <p className="text-xs text-slate-600">EfficientNet-B0</p>
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex gap-3 mt-4">
          <button
            onClick={handleDownload}
            className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl font-medium text-sm transition-all"
            style={{ backgroundColor: color + "22", color, border: `1px solid ${color}44` }}
          >
            <Download size={16} />
            Download PNG
          </button>
          <button
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl text-slate-400 hover:text-white border border-white/10 hover:border-white/20 transition-all"
          >
            <X size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
