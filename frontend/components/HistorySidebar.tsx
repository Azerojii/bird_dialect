"use client";

import { Clock, ChevronLeft, ChevronRight } from "lucide-react";
import type { PredictResponse } from "@/lib/api";
import type { RegionInfo } from "@/lib/regions";

export interface HistoryEntry {
  id: string;
  result: PredictResponse;
  timestamp: Date;
  filename: string;
}

interface HistorySidebarProps {
  history: HistoryEntry[];
  onSelect: (entry: HistoryEntry) => void;
  collapsed: boolean;
  onToggle: () => void;
  regions: RegionInfo[];
}

function timeAgo(d: Date): string {
  const seconds = Math.floor((Date.now() - d.getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  return `${Math.floor(minutes / 60)}h ago`;
}

export default function HistorySidebar({
  history,
  onSelect,
  collapsed,
  onToggle,
  regions,
}: HistorySidebarProps) {
  return (
    <div
      className={`relative flex flex-col transition-all duration-300 ${
        collapsed ? "w-10" : "w-56"
      } flex-shrink-0`}
    >
      {/* Toggle button */}
      <button
        onClick={onToggle}
        className="absolute -right-3 top-4 z-10 w-6 h-6 bg-[#1e293b] border border-white/10 rounded-full flex items-center justify-center text-slate-400 hover:text-white hover:border-white/20 transition-all shadow-lg"
      >
        {collapsed ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
      </button>

      {!collapsed && (
        <div className="glass-card h-full p-4 flex flex-col min-h-0">
          <div className="flex items-center gap-2 mb-4 flex-shrink-0">
            <Clock size={14} className="text-slate-400" />
            <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
              History
            </h2>
          </div>

          {history.length === 0 ? (
            <p className="text-xs text-slate-600 italic">No analyses yet</p>
          ) : (
            <div className="space-y-2 overflow-y-auto flex-1 min-h-0">
              {history.map((entry) => {
                const region = regions.find((r) => r.name === entry.result.predicted_region);
                const color = region?.color ?? "#64748b";
                return (
                  <button
                    key={entry.id}
                    onClick={() => onSelect(entry)}
                    className="w-full text-left p-2.5 rounded-lg bg-white/5 hover:bg-white/10 border border-transparent hover:border-white/10 transition-all group"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <span
                        className="w-2 h-2 rounded-full flex-shrink-0"
                        style={{ backgroundColor: color }}
                      />
                      <span className="text-xs font-medium text-slate-300 truncate group-hover:text-white">
                        {entry.result.predicted_region}
                      </span>
                    </div>
                    <div className="flex justify-between text-xs text-slate-500">
                      <span style={{ color }}>{(entry.result.confidence * 100).toFixed(0)}%</span>
                      <span>{timeAgo(entry.timestamp)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      {collapsed && (
        <div className="glass-card h-full flex flex-col items-center pt-10 gap-3">
          {history.slice(0, 8).map((entry) => {
            const region = regions.find((r) => r.name === entry.result.predicted_region);
            const color = region?.color ?? "#64748b";
            return (
              <button
                key={entry.id}
                onClick={() => onSelect(entry)}
                className="w-4 h-4 rounded-full transition-transform hover:scale-125"
                style={{ backgroundColor: color }}
                title={entry.result.predicted_region}
              />
            );
          })}
        </div>
      )}
    </div>
  );
}
