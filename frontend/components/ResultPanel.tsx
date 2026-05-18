"use client";

import { useState } from "react";
import { Clock } from "lucide-react";
import type { PredictResponse } from "@/lib/api";
import type { RegionInfo } from "@/lib/regions";
import ShareCard from "./ShareCard";

interface ResultPanelProps {
  result: PredictResponse;
  regions: RegionInfo[];
}

export default function ResultPanel({ result, regions }: ResultPanelProps) {
  const [showShare, setShowShare] = useState(false);

  const sorted = Object.entries(result.all_probabilities).sort((a, b) => b[1] - a[1]);
  const predicted = regions.find((r) => r.name === result.predicted_region);
  const accentColor = predicted?.color ?? "#4daf4a";

  return (
    <div className="animate-fade_in">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Spectrogram */}
        <div className="glass-card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
            Mel Spectrogram
          </h3>
          <div
            className="rounded-lg overflow-hidden border-2"
            style={{ borderColor: accentColor + "66" }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={`data:image/png;base64,${result.spectrogram_base64}`}
              alt="mel spectrogram"
              className="w-full h-auto object-cover"
              style={{ imageRendering: "pixelated" }}
            />
          </div>
          <div className="flex items-center gap-1.5 mt-2 text-slate-500 text-xs">
            <Clock size={12} />
            Processed in {result.processing_time_ms} ms
          </div>
        </div>

        {/* Confidence bars */}
        <div className="glass-card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
            Dialect Probabilities
          </h3>

          {/* Predicted badge */}
          <div
            className="rounded-lg p-3 mb-4 flex items-center justify-between"
            style={{ backgroundColor: accentColor + "22", border: `1px solid ${accentColor}44` }}
          >
            <div>
              <p className="text-xs text-slate-400 mb-0.5">Predicted dialect</p>
              <p className="font-semibold text-white">{result.predicted_region}</p>
            </div>
            <span
              className="text-2xl font-bold"
              style={{ color: accentColor }}
            >
              {(result.confidence * 100).toFixed(1)}%
            </span>
          </div>

          {/* All bars */}
          <div className="space-y-3">
            {sorted.map(([name, prob]) => {
              const region = regions.find((r) => r.name === name);
              const color = region?.color ?? "#64748b";
              const pct = (prob * 100).toFixed(1);
              const isPredicted = name === result.predicted_region;

              return (
                <div key={name}>
                  <div className="flex justify-between items-center mb-1">
                    <span className={`text-sm ${isPredicted ? "text-white font-medium" : "text-slate-400"}`}>
                      {name}
                    </span>
                    <span className="text-xs font-mono" style={{ color }}>{pct}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-white/5 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-700"
                      style={{
                        width: `${pct}%`,
                        backgroundColor: color,
                        boxShadow: isPredicted ? `0 0 8px ${color}88` : undefined,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="flex justify-end mt-4">
        <button
          onClick={() => setShowShare(true)}
          className="px-5 py-2 rounded-full text-sm font-medium transition-all"
          style={{
            backgroundColor: accentColor + "22",
            color: accentColor,
            border: `1px solid ${accentColor}44`,
          }}
        >
          Share Result
        </button>
      </div>

      {showShare && (
        <ShareCard
          result={result}
          regions={regions}
          onClose={() => setShowShare(false)}
        />
      )}
    </div>
  );
}
