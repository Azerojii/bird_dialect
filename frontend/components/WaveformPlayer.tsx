"use client";

import { useEffect, useRef, useState } from "react";
import { Play, Pause, Volume2 } from "lucide-react";

interface WaveformPlayerProps {
  audioSrc: string | null; // URL or blob URL
  accentColor?: string;
}

export default function WaveformPlayer({ audioSrc, accentColor = "#4daf4a" }: WaveformPlayerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<any>(null);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!audioSrc || !containerRef.current) return;

    let cancelled = false;

    async function init() {
      const WaveSurfer = (await import("wavesurfer.js")).default;

      if (cancelled) return;
      if (wsRef.current) {
        wsRef.current.destroy();
        wsRef.current = null;
      }

      setReady(false);
      setPlaying(false);
      setCurrentTime(0);
      setDuration(0);

      const ws = WaveSurfer.create({
        container: containerRef.current!,
        waveColor: "rgba(255,255,255,0.2)",
        progressColor: accentColor,
        cursorColor: accentColor,
        barWidth: 2,
        barGap: 1,
        barRadius: 2,
        height: 72,
        normalize: true,
        interact: true,
      });

      ws.on("ready", () => {
        if (!cancelled) {
          setDuration(ws.getDuration());
          setReady(true);
        }
      });

      ws.on("audioprocess", () => {
        if (!cancelled) setCurrentTime(ws.getCurrentTime());
      });

      ws.on("play", () => { if (!cancelled) setPlaying(true); });
      ws.on("pause", () => { if (!cancelled) setPlaying(false); });
      ws.on("finish", () => { if (!cancelled) setPlaying(false); });

      ws.load(audioSrc);
      wsRef.current = ws;
    }

    init();

    return () => {
      cancelled = true;
      wsRef.current?.destroy();
      wsRef.current = null;
    };
  }, [audioSrc, accentColor]);

  const fmt = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, "0")}`;
  };

  const handlePlayPause = () => {
    wsRef.current?.playPause();
  };

  if (!audioSrc) return null;

  return (
    <div className="glass-card p-4 mt-4">
      <div className="flex items-center gap-3 mb-2">
        <Volume2 size={16} className="text-slate-400" />
        <span className="text-xs text-slate-400 font-mono">
          {fmt(currentTime)} / {fmt(duration)}
        </span>
      </div>

      {/* WaveSurfer mounts here */}
      <div ref={containerRef} className="w-full" />

      <div className="flex justify-center mt-3">
        <button
          onClick={handlePlayPause}
          disabled={!ready}
          className="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all disabled:opacity-40"
          style={{ backgroundColor: accentColor + "33", color: accentColor, border: `1px solid ${accentColor}55` }}
        >
          {playing ? <Pause size={16} /> : <Play size={16} />}
          {playing ? "Pause" : "Play"}
        </button>
      </div>
    </div>
  );
}
