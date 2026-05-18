"use client";

import { useCallback, useEffect, useState } from "react";
import { Bird, Loader2, AlertCircle } from "lucide-react";
import dynamic from "next/dynamic";

import AudioInput from "@/components/AudioInput";
import WaveformPlayer from "@/components/WaveformPlayer";
import ResultPanel from "@/components/ResultPanel";
import HistorySidebar, { type HistoryEntry } from "@/components/HistorySidebar";

import { predictDialect, fetchRegions, type PredictResponse } from "@/lib/api";
import { REGIONS_STATIC, type RegionInfo } from "@/lib/regions";

// Leaflet must be client-side only
const RegionsMap = dynamic(() => import("@/components/RegionsMap"), { ssr: false });

export default function Home() {
  const [regions, setRegions] = useState<RegionInfo[]>(REGIONS_STATIC);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  // Load regions from API (falls back to static data)
  useEffect(() => {
    fetchRegions()
      .then(setRegions)
      .catch(() => {}); // keep static fallback
  }, []);

  const handleAudioReady = useCallback((file: File | null, url: string | null) => {
    setAudioFile(file);
    setAudioUrl(url);
    setResult(null);
    setError(null);
  }, []);

  const handleAnalyze = async () => {
    if (!audioFile) return;
    setLoading(true);
    setError(null);
    try {
      const res = await predictDialect(audioFile);
      setResult(res);
      setHistory((prev) => [
        {
          id: crypto.randomUUID(),
          result: res,
          timestamp: new Date(),
          filename: audioFile.name,
        },
        ...prev.slice(0, 7),
      ]);
    } catch (e: any) {
      setError(e.message ?? "Prediction failed");
    } finally {
      setLoading(false);
    }
  };

  const handleHistorySelect = (entry: HistoryEntry) => {
    setResult(entry.result);
    setError(null);
  };

  const predictedRegion = result?.predicted_region;
  const regionColor =
    regions.find((r) => r.name === predictedRegion)?.color ?? "#4daf4a";

  return (
    <div className="min-h-screen flex flex-col">
      {/* Navbar */}
      <header className="border-b border-white/5 px-6 py-4 flex items-center gap-3">
        <Bird size={22} className="text-green-400" />
        <span className="font-bold text-white tracking-tight">Bird Dialect Atlas</span>
        <span className="text-slate-500 text-sm ml-1 hidden sm:inline">
          — White-crowned Sparrow Classifier
        </span>
      </header>

      {/* Main layout */}
      <div className="flex flex-1 gap-5 p-5 min-h-0">
        {/* History sidebar */}
        <HistorySidebar
          history={history}
          onSelect={handleHistorySelect}
          collapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed((c) => !c)}
          regions={regions}
        />

        {/* Content */}
        <div className="flex-1 min-w-0 space-y-5">
          {/* Hero */}
          <div>
            <h1 className="text-3xl font-bold text-white">
              Identify Bird Dialects
              <span className="text-green-400">.</span>
            </h1>
            <p className="text-slate-400 mt-1 text-sm">
              Upload a recording of a White-crowned Sparrow and our EfficientNet-B0 model will identify which of 5 regional dialects it belongs to.
            </p>
          </div>

          {/* Audio input */}
          <AudioInput onAudioReady={handleAudioReady} />

          {/* Waveform player */}
          {audioUrl && (
            <WaveformPlayer audioSrc={audioUrl} accentColor={result ? regionColor : "#4daf4a"} />
          )}

          {/* Analyze button */}
          {audioFile && !result && (
            <div className="flex justify-center">
              <button
                onClick={handleAnalyze}
                disabled={loading}
                className="px-8 py-3 rounded-full font-semibold text-white transition-all disabled:opacity-60 flex items-center gap-2"
                style={{
                  background: "linear-gradient(135deg, #16a34a, #15803d)",
                  boxShadow: "0 0 20px #16a34a44",
                }}
              >
                {loading ? (
                  <>
                    <Loader2 size={18} className="animate-spin" />
                    Analyzing…
                  </>
                ) : (
                  "Analyze Dialect"
                )}
              </button>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="glass-card p-4 border-red-500/30 bg-red-500/10 flex items-start gap-3">
              <AlertCircle size={18} className="text-red-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-red-300 font-medium text-sm">Analysis failed</p>
                <p className="text-red-400/70 text-xs mt-0.5">{error}</p>
              </div>
            </div>
          )}

          {/* Results */}
          {result && (
            <ResultPanel result={result} regions={regions} />
          )}

          {/* Map */}
          <div>
            <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
              Dialect Regions — Western North America
            </h2>
            <RegionsMap
              regions={regions}
              probabilities={result?.all_probabilities}
              predictedRegion={result?.predicted_region}
            />
            <p className="text-xs text-slate-600 mt-2 text-center">
              Click a region to learn more · Circle size reflects model confidence
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
