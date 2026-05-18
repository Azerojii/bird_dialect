"""config.py

Single source of truth for every constant in the project.
All other modules import from here — no magic numbers elsewhere.
"""

import torch
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SPLITS_DIR = DATA_DIR / "splits"
CHECKPOINTS_DIR = PROJECT_ROOT / "checkpoints"
METADATA_CSV = DATA_DIR / "metadata.csv"

# Ensure dirs exist at import time
for _d in [RAW_DIR, PROCESSED_DIR, SPLITS_DIR, CHECKPOINTS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Audio / Spectrogram
# ---------------------------------------------------------------------------
SAMPLE_RATE = 22050          # Hz — standard for birdsong, captures up to 11 kHz
AUDIO_DURATION = 5.0         # seconds — 1-2 complete song phrases
N_FFT = 2048                 # FFT window size (~10 Hz/bin frequency resolution)
HOP_LENGTH = 512             # samples between windows (75% overlap)
N_MELS = 128                 # mel frequency bands
FMIN = 1000                  # Hz — cuts traffic/wind rumble below sparrow song range
FMAX = 10000                 # Hz — cuts hiss above sparrow song range

# Derived
EXPECTED_TIME_FRAMES = int((SAMPLE_RATE * AUDIO_DURATION) / HOP_LENGTH) + 1  # 216

# ---------------------------------------------------------------------------
# Data filtering
# ---------------------------------------------------------------------------
QUALITY_FILTER = ["A", "B"]  # Xeno-canto quality ratings (C/D/E too noisy)
SPECIES_QUERY = "Zonotrichia+leucophrys"

# ---------------------------------------------------------------------------
# Dialect regions
# Bounding boxes: (lat_min, lat_max, lon_min, lon_max)
# Center: (lat, lon)  — used for Leaflet map markers
# Color: CSS color string — used in plots
# ---------------------------------------------------------------------------
DIALECT_REGIONS = {
    "San Francisco Bay": {
        "lat_min": 37.0, "lat_max": 38.5,
        "lon_min": -123.0, "lon_max": -121.5,
        "center": (37.75, -122.25),
        "color": "#e41a1c",
    },
    "Central California Coast": {
        "lat_min": 34.5, "lat_max": 37.0,
        "lon_min": -122.5, "lon_max": -120.0,
        "center": (35.75, -121.25),
        "color": "#377eb8",
    },
    "Pacific Northwest": {
        "lat_min": 45.0, "lat_max": 49.0,
        "lon_min": -124.0, "lon_max": -121.0,
        "center": (47.0, -122.5),
        "color": "#4daf4a",
    },
    "Southern California": {
        "lat_min": 32.5, "lat_max": 34.5,
        "lon_min": -120.0, "lon_max": -116.0,
        "center": (33.5, -118.0),
        "color": "#ff7f00",
    },
    "Rocky Mountain": {
        "lat_min": 37.0, "lat_max": 45.0,
        "lon_min": -112.0, "lon_max": -104.0,
        "center": (41.0, -108.0),
        "color": "#984ea3",
    },
}

CLASS_NAMES = sorted(DIALECT_REGIONS.keys())  # canonical label ordering everywhere
NUM_CLASSES = len(CLASS_NAMES)

# ---------------------------------------------------------------------------
# Training hyperparameters
# ---------------------------------------------------------------------------
BATCH_SIZE = 32              # fits T4 GPU (16 GB); reduce to 16 if OOM
LEARNING_RATE = 1e-4         # conservative for fine-tuning pretrained weights
NUM_EPOCHS = 50              # ceiling; early stopping typically triggers at 15-30
EARLY_STOPPING_PATIENCE = 7  # epochs without val-loss improvement before stopping
DROPOUT = 0.3                # dropout rate in classifier head
WEIGHT_DECAY = 1e-4          # L2 regularisation in AdamW
SCHEDULER_PATIENCE = 3       # epochs before ReduceLROnPlateau halves LR
SCHEDULER_FACTOR = 0.5       # LR multiplier on plateau
GRAD_CLIP_NORM = 1.0         # max gradient norm for clipping

# ---------------------------------------------------------------------------
# Device
# ---------------------------------------------------------------------------
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
CHECKPOINT_NAME = "best_model.pth"
HISTORY_NAME = "training_history.json"
NUM_WORKERS = 0              # 0 = safe on Windows; increase to 2-4 on Linux
