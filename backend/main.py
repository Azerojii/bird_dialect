"""main.py — FastAPI backend for Bird Dialect Atlas

Wraps src/predict.py and exposes REST endpoints consumed by the Next.js frontend.
"""

import base64
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

# ---------------------------------------------------------------------------
# Path setup — add project root so we can import config + src modules
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import DIALECT_REGIONS, CLASS_NAMES  # noqa: E402

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(title="Bird Dialect Atlas API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_DIR = Path(__file__).parent
SAMPLES_DIR = BACKEND_DIR / "samples"
REGION_INFO_PATH = BACKEND_DIR / "region_info.json"
SAMPLES_METADATA_PATH = SAMPLES_DIR / "metadata.json"

# ---------------------------------------------------------------------------
# Helper: spectrogram numpy array → base64 PNG
# ---------------------------------------------------------------------------
def spectrogram_to_base64(spec: np.ndarray) -> str:
    """Convert a (N_MELS, T) float array to a base64-encoded PNG string."""
    try:
        from PIL import Image
    except ImportError:
        raise RuntimeError("pillow is required: pip install pillow")

    # Normalise to 0-255
    s_min, s_max = spec.min(), spec.max()
    if s_max > s_min:
        norm = ((spec - s_min) / (s_max - s_min) * 255).astype(np.uint8)
    else:
        norm = np.zeros_like(spec, dtype=np.uint8)

    # Flip vertically so low frequencies are at bottom
    norm = np.flipud(norm)

    # Apply a simple blue colormap manually (dark blue → cyan → yellow)
    h, w = norm.shape
    r = np.zeros((h, w), dtype=np.uint8)
    g = norm // 2
    b = (255 - norm // 2).astype(np.uint8)

    img_array = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(img_array, mode="RGB")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/regions")
def get_regions():
    """Return region metadata including colors, coordinates, and descriptions."""
    region_info: dict = {}
    if REGION_INFO_PATH.exists():
        with open(REGION_INFO_PATH, "r", encoding="utf-8") as f:
            region_info = json.load(f)

    regions = []
    for name, data in DIALECT_REGIONS.items():
        info = region_info.get(name, {})
        regions.append(
            {
                "id": name.lower().replace(" ", "_"),
                "name": name,
                "color": data["color"],
                "center": list(data["center"]),
                "bounds": [
                    [data["lat_min"], data["lon_min"]],
                    [data["lat_max"], data["lon_max"]],
                ],
                "description": info.get("description", ""),
                "habitat": info.get("habitat", ""),
                "funFact": info.get("funFact", ""),
                "range": info.get("range", ""),
            }
        )
    return regions


@app.get("/api/samples")
def list_samples():
    """Return list of curated sample audio files with metadata."""
    if not SAMPLES_METADATA_PATH.exists():
        return []

    with open(SAMPLES_METADATA_PATH, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    samples = metadata.get("samples", [])
    # Annotate with region color and whether the file actually exists
    region_colors = {name: data["color"] for name, data in DIALECT_REGIONS.items()}
    result = []
    for s in samples:
        result.append(
            {
                **s,
                "color": region_colors.get(s["region"], "#888888"),
                "available": (SAMPLES_DIR / s["filename"]).exists(),
                "url": f"/api/samples/{s['filename']}",
            }
        )
    return result


@app.get("/api/samples/{filename}")
def get_sample(filename: str):
    """Stream a sample audio file."""
    # Basic path traversal protection
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="invalid filename")

    file_path = SAMPLES_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"sample '{filename}' not found")

    media_type = "audio/mpeg" if filename.endswith(".mp3") else "audio/wav"
    return FileResponse(str(file_path), media_type=media_type)


@app.post("/api/predict")
async def predict_dialect(file: UploadFile = File(...)):
    """
    Accept an uploaded audio file and return dialect prediction.

    Returns:
        predicted_region: str
        confidence: float (0-1)
        all_probabilities: dict[str, float]
        spectrogram_base64: str (PNG as base64)
        processing_time_ms: int
    """
    # Validate extension
    allowed = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".webm"}
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"unsupported format '{suffix}'. Allowed: {allowed}",
        )

    # Save upload to a temp file (librosa needs a file path)
    import tempfile, os

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp_path = tmp.name
        contents = await file.read()
        tmp.write(contents)

    try:
        t0 = time.perf_counter()
        from src.predict import predict  # lazy import — model load is slow

        result = predict(tmp_path)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        spec_b64 = spectrogram_to_base64(result["spectrogram"])

        return {
            "predicted_region": result["predicted_region"],
            "confidence": result["confidence"],
            "all_probabilities": result["all_probabilities"],
            "spectrogram_base64": spec_b64,
            "processing_time_ms": elapsed_ms,
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
