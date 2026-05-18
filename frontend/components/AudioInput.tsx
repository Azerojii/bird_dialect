"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Upload, Mic, Music, Square } from "lucide-react";
import { fetchSamples, sampleAudioUrl, type SampleMeta } from "@/lib/api";
import { REGIONS_STATIC } from "@/lib/regions";

interface AudioInputProps {
  onAudioReady: (file: File | null, url: string | null) => void;
}

export default function AudioInput({ onAudioReady }: AudioInputProps) {
  const [tab, setTab] = useState<"upload" | "mic" | "samples">("upload");
  const [dragging, setDragging] = useState(false);
  const [samples, setSamples] = useState<SampleMeta[]>([]);
  const [recording, setRecording] = useState(false);
  const [selectedSample, setSelectedSample] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    fetchSamples()
      .then(setSamples)
      .catch(() => setSamples([]));
  }, []);

  // ── Upload ──────────────────────────────────────────────────────────────────
  const handleFile = useCallback(
    (file: File) => {
      setSelectedFile(file.name);
      setSelectedSample(null);
      const url = URL.createObjectURL(file);
      onAudioReady(file, url);
    },
    [onAudioReady]
  );

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  // ── Microphone ──────────────────────────────────────────────────────────────
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      // Prefer ogg/opus (librosa-friendly); fall back to whatever the browser supports
      const mimeType = MediaRecorder.isTypeSupported("audio/ogg;codecs=opus")
        ? "audio/ogg;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/wav")
        ? "audio/wav"
        : "audio/webm";
      const ext = mimeType.startsWith("audio/ogg") ? "ogg" : mimeType.startsWith("audio/wav") ? "wav" : "webm";
      const mr = new MediaRecorder(stream, { mimeType });
      chunksRef.current = [];
      mr.ondataavailable = (e) => chunksRef.current.push(e.data);
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mimeType });
        const filename = `recording.${ext}`;
        const file = new File([blob], filename, { type: mimeType });
        const url = URL.createObjectURL(blob);
        setSelectedFile(filename);
        setSelectedSample(null);
        onAudioReady(file, url);
        stream.getTracks().forEach((t) => t.stop());
      };
      mr.start();
      mediaRecorderRef.current = mr;
      setRecording(true);
    } catch {
      alert("Microphone access denied or unavailable.");
    }
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    setRecording(false);
  };

  // ── Samples ─────────────────────────────────────────────────────────────────
  const handleSelectSample = async (sample: SampleMeta) => {
    setSelectedSample(sample.filename);
    setSelectedFile(null);
    const url = sampleAudioUrl(sample.filename);
    // Fetch as blob so we can pass it as File for the predict endpoint
    try {
      const res = await fetch(url);
      const blob = await res.blob();
      const file = new File([blob], sample.filename, { type: "audio/mpeg" });
      onAudioReady(file, URL.createObjectURL(blob));
    } catch {
      onAudioReady(null, url);
    }
  };

  // Group samples by region
  const byRegion: Record<string, SampleMeta[]> = {};
  for (const s of samples) {
    if (!byRegion[s.region]) byRegion[s.region] = [];
    byRegion[s.region].push(s);
  }

  const tabs = [
    { id: "upload" as const, label: "Upload", icon: <Upload size={14} /> },
    { id: "mic" as const, label: "Record", icon: <Mic size={14} /> },
    { id: "samples" as const, label: "Samples", icon: <Music size={14} /> },
  ];

  return (
    <div className="glass-card p-5">
      {/* Tab bar */}
      <div className="flex gap-1 mb-5 bg-white/5 rounded-lg p-1">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 rounded-md text-sm font-medium transition-all ${
              tab === t.id
                ? "bg-white/10 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {/* Upload tab */}
      {tab === "upload" && (
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all ${
            dragging
              ? "border-green-400 bg-green-400/10"
              : "border-white/10 hover:border-white/25 hover:bg-white/5"
          }`}
        >
          <Upload className="mx-auto mb-3 text-slate-400" size={32} />
          <p className="text-slate-300 font-medium">
            {selectedFile ? `✓ ${selectedFile}` : "Drop audio file here"}
          </p>
          <p className="text-slate-500 text-sm mt-1">or click to browse — MP3, WAV, OGG, FLAC, M4A</p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".mp3,.wav,.ogg,.flac,.m4a,audio/*"
            className="hidden"
            onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFile(f); }}
          />
        </div>
      )}

      {/* Mic tab */}
      {tab === "mic" && (
        <div className="text-center py-8">
          <div className={`w-20 h-20 mx-auto rounded-full flex items-center justify-center mb-4 transition-all ${
            recording ? "bg-red-500/20 animate-pulse" : "bg-white/5"
          }`}>
            {recording ? <Square size={28} className="text-red-400" /> : <Mic size={28} className="text-slate-400" />}
          </div>
          <p className="text-slate-300 mb-4">
            {recording ? "Recording… click to stop" : "Click to start recording"}
          </p>
          <button
            onClick={recording ? stopRecording : startRecording}
            className={`px-6 py-2 rounded-full font-medium text-sm transition-all ${
              recording
                ? "bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30"
                : "bg-white/5 text-slate-300 border border-white/10 hover:bg-white/10"
            }`}
          >
            {recording ? "Stop Recording" : "Start Recording"}
          </button>
          {selectedFile === "recording.webm" && (
            <p className="text-green-400 text-sm mt-3">✓ Recording saved</p>
          )}
        </div>
      )}

      {/* Samples tab */}
      {tab === "samples" && (
        <div className="max-h-80 overflow-y-auto pr-1">
          {Object.keys(byRegion).length === 0 ? (
            // Fallback: show region list with unavailable state
            <div className="space-y-3">
              {REGIONS_STATIC.map((r) => (
                <div key={r.id} className="rounded-lg p-3 bg-white/5">
                  <div className="flex items-center gap-2 mb-2">
                    <span
                      className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                      style={{ backgroundColor: r.color }}
                    />
                    <span className="text-sm font-medium text-slate-300">{r.name}</span>
                  </div>
                  <p className="text-xs text-slate-500">No sample files found (add MP3s to backend/samples/)</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              {Object.entries(byRegion).map(([region, regionSamples]) => {
                const color = regionSamples[0]?.color ?? "#64748b";
                return (
                  <div key={region}>
                    <div className="flex items-center gap-2 mb-2">
                      <span
                        className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                        style={{ backgroundColor: color }}
                      />
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                        {region}
                      </span>
                    </div>
                    <div className="grid grid-cols-1 gap-1.5">
                      {regionSamples.map((s) => (
                        <button
                          key={s.filename}
                          onClick={() => s.available && handleSelectSample(s)}
                          disabled={!s.available}
                          className={`text-left p-2.5 rounded-lg text-sm transition-all ${
                            selectedSample === s.filename
                              ? "bg-white/15 border border-white/20"
                              : s.available
                              ? "bg-white/5 border border-transparent hover:bg-white/10"
                              : "bg-white/3 border border-transparent opacity-40 cursor-not-allowed"
                          }`}
                        >
                          <span className="text-slate-300">{s.location}</span>
                          <span className="text-slate-500 ml-2 text-xs">
                            {s.available ? s.xc_id : "file not found"}
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
