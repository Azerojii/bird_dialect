"""preprocess.py

Loads raw MP3s, converts them to fixed-size mel spectrograms,
normalizes, and saves as .npy files for fast training.
"""

import numpy as np
import librosa
import pandas as pd
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    SAMPLE_RATE, AUDIO_DURATION, N_FFT, HOP_LENGTH,
    N_MELS, FMIN, FMAX, EXPECTED_TIME_FRAMES,
    PROCESSED_DIR, METADATA_CSV,
)


def load_and_normalize_audio(filepath, target_sr=SAMPLE_RATE, duration=AUDIO_DURATION):
    """Load an audio file, trim silence, normalize volume, and pad/crop to fixed length."""
    target_length = int(target_sr * duration)

    audio, _ = librosa.load(filepath, sr=target_sr, mono=True)

    # bail early on silent/corrupt files
    if np.max(np.abs(audio)) == 0:
        return np.zeros(target_length, dtype=np.float32)

    # chop off leading and trailing silence
    audio, _ = librosa.effects.trim(audio, top_db=30)

    # normalize so the loudest sample sits at 1.0
    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak

    # pad short clips, crop long ones
    if len(audio) < target_length:
        audio = np.pad(audio, (0, target_length - len(audio)))
    else:
        audio = audio[:target_length]

    return audio.astype(np.float32)


def compute_mel_spectrogram(audio, sr=SAMPLE_RATE):
    """Turn a waveform into a mel spectrogram in dB scale."""
    mel = librosa.feature.melspectrogram(
        y=audio, sr=sr,
        n_fft=N_FFT, hop_length=HOP_LENGTH,
        n_mels=N_MELS, fmin=FMIN, fmax=FMAX,
    )
    mel_db = librosa.power_to_db(mel, ref=np.max)
    return mel_db


def normalize_spectrogram(mel_spec_db):
    """Zero-mean, unit-variance normalization per clip."""
    mean = mel_spec_db.mean()
    std = mel_spec_db.std()

    # silent clip — just return zeros instead of dividing by ~0
    if std < 1e-6:
        return np.zeros_like(mel_spec_db, dtype=np.float32)

    normed = (mel_spec_db - mean) / std
    return normed.astype(np.float32)


def process_single_file(row):
    """Full pipeline for one recording: load -> spectrogram -> normalize -> save."""
    xc_id = row["xc_id"]
    filepath = row["filepath"]
    out_path = PROCESSED_DIR / f"XC{xc_id}.npy"

    # skip already-processed files
    if out_path.exists():
        return {"xc_id": xc_id, "spec_path": str(out_path), "status": "cached"}

    try:
        audio = load_and_normalize_audio(filepath)
        mel_db = compute_mel_spectrogram(audio)
        spec = normalize_spectrogram(mel_db)

        # fix off-by-one time frames from rounding
        if spec.shape[1] < EXPECTED_TIME_FRAMES:
            pad_width = EXPECTED_TIME_FRAMES - spec.shape[1]
            spec = np.pad(spec, ((0, 0), (0, pad_width)))
        elif spec.shape[1] > EXPECTED_TIME_FRAMES:
            spec = spec[:, :EXPECTED_TIME_FRAMES]

        np.save(out_path, spec)
        return {"xc_id": xc_id, "spec_path": str(out_path), "status": "success"}

    except Exception as e:
        print(f"  error processing XC{xc_id}: {e}")
        return None


def main():
    """Process every recording in metadata.csv and add a spec_path column."""
    df = pd.read_csv(METADATA_CSV)
    print(f"processing {len(df)} recordings ...")

    results = []
    for i, (_, row) in enumerate(df.iterrows()):
        result = process_single_file(row)
        results.append(result)
        if (i + 1) % 50 == 0:
            print(f"  processed {i + 1}/{len(df)}")

    # merge spec_path back into the dataframe
    spec_paths = {}
    for r in results:
        if r is not None:
            spec_paths[r["xc_id"]] = r["spec_path"]

    df["spec_path"] = df["xc_id"].map(spec_paths)
    failed = df["spec_path"].isna().sum()
    if failed > 0:
        print(f"  dropping {failed} files that failed processing")
        df = df.dropna(subset=["spec_path"])

    df.to_csv(METADATA_CSV, index=False)
    print(f"done — {len(df)} spectrograms saved to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
