const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface PredictResponse {
  predicted_region: string;
  confidence: number;
  all_probabilities: Record<string, number>;
  spectrogram_base64: string;
  processing_time_ms: number;
}

export interface SampleMeta {
  filename: string;
  region: string;
  xc_id: string;
  recorder: string;
  location: string;
  quality: string;
  color: string;
  available: boolean;
  url: string;
}

export interface RegionData {
  id: string;
  name: string;
  color: string;
  center: [number, number];
  bounds: [[number, number], [number, number]];
  description: string;
  habitat: string;
  funFact: string;
  range: string;
}

export async function predictDialect(file: File): Promise<PredictResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/predict`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }
  return res.json();
}

export async function fetchSamples(): Promise<SampleMeta[]> {
  const res = await fetch(`${API_BASE}/api/samples`);
  if (!res.ok) throw new Error("Failed to fetch samples");
  return res.json();
}

export async function fetchRegions(): Promise<RegionData[]> {
  const res = await fetch(`${API_BASE}/api/regions`);
  if (!res.ok) throw new Error("Failed to fetch regions");
  return res.json();
}

export function sampleAudioUrl(filename: string): string {
  return `${API_BASE}/api/samples/${filename}`;
}
