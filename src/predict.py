"""predict.py

End-to-end inference: raw audio file in, dialect prediction out.
Caches the model globally so it only loads once.
"""

import numpy as np
import torch
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    CLASS_NAMES, DEVICE, SAMPLE_RATE, CHECKPOINTS_DIR,
    CHECKPOINT_NAME, EXPECTED_TIME_FRAMES, N_MELS,
)
from src.preprocess import load_and_normalize_audio, compute_mel_spectrogram, normalize_spectrogram
from src.model import BirdDialectModel

# module-level cache so we don't reload the model on every call
_cached_model = None


def load_model():
    """Load the trained model from checkpoint (only on first call)."""
    global _cached_model
    if _cached_model is not None:
        return _cached_model

    checkpoint_path = CHECKPOINTS_DIR / CHECKPOINT_NAME
    if not checkpoint_path.exists():
        raise FileNotFoundError(
            f"no trained model found at {checkpoint_path} — run train.py first"
        )

    model = BirdDialectModel().to(DEVICE)
    model.load_state_dict(torch.load(checkpoint_path, map_location=DEVICE, weights_only=True))
    model.eval()
    _cached_model = model
    return model


def predict(audio_path):
    """Take a raw audio file and return the predicted dialect region + confidence."""
    audio_path = Path(audio_path)

    # input validation
    if not audio_path.exists():
        raise FileNotFoundError(f"file not found: {audio_path}")

    valid_extensions = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".webm"}
    if audio_path.suffix.lower() not in valid_extensions:
        raise ValueError(f"unsupported audio format '{audio_path.suffix}' — use one of {valid_extensions}")

    # preprocess
    audio = load_and_normalize_audio(str(audio_path))

    if np.max(np.abs(audio)) == 0:
        raise ValueError("audio file is completely silent — check the file")

    mel_db = compute_mel_spectrogram(audio)
    display_spec = mel_db.copy()  # keep the un-normalized version for the UI
    spec = normalize_spectrogram(mel_db)

    # fix shape if time frames are slightly off
    if spec.shape[1] < EXPECTED_TIME_FRAMES:
        pad_width = EXPECTED_TIME_FRAMES - spec.shape[1]
        spec = np.pad(spec, ((0, 0), (0, pad_width)))
    elif spec.shape[1] > EXPECTED_TIME_FRAMES:
        spec = spec[:, :EXPECTED_TIME_FRAMES]

    # run inference
    model = load_model()
    tensor = torch.tensor(spec, dtype=torch.float32)
    tensor = tensor.unsqueeze(0).unsqueeze(0).to(DEVICE)  # (1, 1, 128, 216)

    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1).squeeze().cpu().numpy()

    predicted_idx = int(probs.argmax())
    predicted_region = CLASS_NAMES[predicted_idx]
    confidence = float(probs[predicted_idx])

    all_probs = {name: float(probs[i]) for i, name in enumerate(CLASS_NAMES)}

    return {
        "predicted_region": predicted_region,
        "confidence": confidence,
        "all_probabilities": all_probs,
        "spectrogram": display_spec,
        "audio": audio,
        "sample_rate": SAMPLE_RATE,
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_file", help="path to an audio file")
    args = parser.parse_args()

    result = predict(args.audio_file)
    print(f"predicted: {result['predicted_region']} ({result['confidence']:.1%})")
    for region, prob in sorted(result["all_probabilities"].items(), key=lambda x: -x[1]):
        print(f"  {region}: {prob:.1%}")
