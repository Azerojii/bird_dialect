"""generate_test_data.py

Creates synthetic sparrow-like audio files and a metadata CSV so we can
test the full pipeline without hitting the Xeno-canto API.
Each dialect region gets a slightly different frequency pattern so the
model has something real to learn.
"""

import numpy as np
import pandas as pd
import soundfile as sf
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    DIALECT_REGIONS, CLASS_NAMES, SAMPLE_RATE,
    AUDIO_DURATION, RAW_DIR, METADATA_CSV,
)

# each region gets its own characteristic frequency band + trill rate
# loosely inspired by actual white-crowned sparrow dialect differences
REGION_PARAMS = {
    "Central California Coast": {"base_freq": 3200, "trill_rate": 18, "buzz_freq": 5500},
    "Pacific Northwest":        {"base_freq": 3800, "trill_rate": 22, "buzz_freq": 6200},
    "Rocky Mountain":           {"base_freq": 4200, "trill_rate": 14, "buzz_freq": 5000},
    "San Francisco Bay":        {"base_freq": 3500, "trill_rate": 25, "buzz_freq": 5800},
    "Southern California":      {"base_freq": 2900, "trill_rate": 16, "buzz_freq": 6500},
}

SAMPLES_PER_REGION = 60  # enough to split into train/val/test


def generate_sparrow_song(params, duration=AUDIO_DURATION, sr=SAMPLE_RATE):
    """Synthesize a fake sparrow song with region-specific characteristics."""
    n_samples = int(sr * duration)
    t = np.linspace(0, duration, n_samples, dtype=np.float32)

    # whistle intro (first 1.5 seconds)
    whistle = np.sin(2 * np.pi * params["base_freq"] * t)
    whistle *= np.exp(-2.0 * np.maximum(t - 1.5, 0))  # fade out after 1.5s

    # trill section (1.5s to 3.5s) — amplitude-modulated tone
    trill_env = 0.5 * (1 + np.sin(2 * np.pi * params["trill_rate"] * t))
    trill = np.sin(2 * np.pi * params["buzz_freq"] * t) * trill_env
    trill *= (t > 1.2) & (t < 3.8)

    # combine and add a bit of noise like a real field recording
    song = 0.6 * whistle + 0.4 * trill
    noise = np.random.randn(n_samples).astype(np.float32) * 0.02
    song = song + noise

    # random volume variation between recordings
    gain = np.random.uniform(0.3, 1.0)
    song = song * gain

    # slight random pitch jitter so not every clip is identical
    jitter = np.random.uniform(0.95, 1.05)
    freq_shift = np.sin(2 * np.pi * params["base_freq"] * jitter * t) * 0.1
    song = song + freq_shift

    # normalize
    peak = np.max(np.abs(song))
    if peak > 0:
        song = song / peak

    return song.astype(np.float32)


def main():
    print("generating synthetic sparrow data ...")
    rows = []
    xc_id = 100000  # fake IDs starting high to avoid collision

    for region_name in CLASS_NAMES:
        params = REGION_PARAMS[region_name]
        bounds = DIALECT_REGIONS[region_name]

        for i in range(SAMPLES_PER_REGION):
            xc_id += 1

            # scatter GPS coords across the bounding box
            lat = np.random.uniform(bounds["lat_min"] + 0.1, bounds["lat_max"] - 0.1)
            lon = np.random.uniform(bounds["lon_min"] + 0.1, bounds["lon_max"] - 0.1)

            # generate audio and save as wav (faster than mp3, works fine for testing)
            audio = generate_sparrow_song(params)
            filename = f"XC{xc_id}.wav"
            filepath = RAW_DIR / filename
            sf.write(str(filepath), audio, SAMPLE_RATE)

            rows.append({
                "xc_id": xc_id,
                "species": "Zonotrichia leucophrys",
                "subspecies": "",
                "latitude": round(lat, 4),
                "longitude": round(lon, 4),
                "country": "United States",
                "location": f"synthetic_{region_name}_{i}",
                "quality": "A",
                "type": "song",
                "duration": f"0:{int(AUDIO_DURATION)}",
                "date": "2025-01-01",
                "dialect_region": region_name,
                "filename": filename,
                "filepath": str(filepath),
                "download_url": "",
            })

    df = pd.DataFrame(rows)
    df.to_csv(METADATA_CSV, index=False)
    print(f"created {len(df)} synthetic recordings across {len(CLASS_NAMES)} regions")
    print(f"audio saved to {RAW_DIR}")
    print(f"metadata saved to {METADATA_CSV}")


if __name__ == "__main__":
    main()
