"use client";

import { X, MapPin, Leaf, Lightbulb } from "lucide-react";
import type { RegionInfo } from "@/lib/regions";

interface DialectInfoCardProps {
  region: RegionInfo;
  probability?: number;
  onClose: () => void;
}

export default function DialectInfoCard({ region, probability, onClose }: DialectInfoCardProps) {
  return (
    <div className="fixed inset-0 z-[9999] flex items-start justify-end" onClick={onClose}>
      <div
        className="h-full w-full max-w-sm bg-[#0f172a] border-l border-white/10 shadow-2xl overflow-y-auto flex flex-col animate-slide_in"
        onClick={(e) => e.stopPropagation()}
        style={{ borderTop: `3px solid ${region.color}` }}
      >
        {/* Header */}
        <div className="flex items-start justify-between p-5 border-b border-white/10">
          <div className="flex items-center gap-3">
            <span
              className="w-3 h-3 rounded-full flex-shrink-0 mt-1"
              style={{ backgroundColor: region.color }}
            />
            <div>
              <h2 className="text-lg font-bold text-white">{region.name}</h2>
              <p className="text-xs text-slate-400">{region.range}</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors">
            <X size={18} />
          </button>
        </div>

        {/* Probability (if result is available) */}
        {probability !== undefined && (
          <div className="mx-5 mt-4 rounded-lg p-3" style={{ backgroundColor: region.color + "22", border: `1px solid ${region.color}33` }}>
            <p className="text-xs text-slate-400 mb-1">Confidence for this dialect</p>
            <div className="flex items-end gap-2">
              <span className="text-2xl font-bold" style={{ color: region.color }}>
                {(probability * 100).toFixed(1)}%
              </span>
            </div>
            <div className="mt-2 h-1.5 rounded-full bg-white/10 overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-700"
                style={{ width: `${probability * 100}%`, backgroundColor: region.color }}
              />
            </div>
          </div>
        )}

        {/* Description */}
        <div className="p-5 space-y-5 flex-1">
          <p className="text-slate-300 text-sm leading-relaxed">{region.description}</p>

          <div className="space-y-4">
            <div className="flex gap-3">
              <Leaf size={16} className="text-green-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1">Habitat</p>
                <p className="text-sm text-slate-300">{region.habitat}</p>
              </div>
            </div>

            <div className="flex gap-3">
              <MapPin size={16} className="text-blue-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1">Range</p>
                <p className="text-sm text-slate-300">{region.range}</p>
              </div>
            </div>

            <div className="flex gap-3">
              <Lightbulb size={16} className="text-yellow-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1">Fun Fact</p>
                <p className="text-sm text-slate-300 italic">&ldquo;{region.funFact}&rdquo;</p>
              </div>
            </div>
          </div>
        </div>

        <div className="p-5 border-t border-white/10">
          <p className="text-xs text-slate-500">
            White-crowned Sparrow (<em>Zonotrichia leucophrys</em>)
          </p>
        </div>
      </div>
    </div>
  );
}
