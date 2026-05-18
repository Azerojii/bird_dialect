"""dataset.py

PyTorch Dataset that loads saved spectrograms from .npy files,
plus a weighted sampler to handle class imbalance.
"""

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    CLASS_NAMES, NUM_CLASSES, BATCH_SIZE, NUM_WORKERS,
    SPLITS_DIR, DEVICE,
)


class BirdDialectDataset(Dataset):
    """Loads precomputed mel spectrograms and their dialect labels."""

    def __init__(self, csv_path, augment=False):
        self.df = pd.read_csv(csv_path)
        self.augment = augment
        self.label_to_idx = {name: i for i, name in enumerate(CLASS_NAMES)}

        # warn about missing files and drop them
        valid = self.df["spec_path"].apply(lambda p: Path(p).exists())
        missing = (~valid).sum()
        if missing > 0:
            print(f"  warning: dropping {missing} rows with missing spectrogram files")
            self.df = self.df[valid].reset_index(drop=True)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        spec = np.load(row["spec_path"])

        if self.augment:
            spec = self._apply_spec_augment(spec)

        # add channel dim: (128, 216) -> (1, 128, 216)
        spec = np.expand_dims(spec, axis=0)

        label = self.label_to_idx[row["dialect_region"]]
        return torch.tensor(spec, dtype=torch.float32), torch.tensor(label, dtype=torch.int64)

    def _apply_spec_augment(self, spec):
        """SpecAugment — randomly mask time and frequency bands (50% chance each)."""
        spec = spec.copy()
        n_mels, n_frames = spec.shape

        # time mask
        if np.random.random() < 0.5:
            t_width = np.random.randint(1, min(30, n_frames))
            t_start = np.random.randint(0, n_frames - t_width)
            spec[:, t_start:t_start + t_width] = 0.0

        # frequency mask
        if np.random.random() < 0.5:
            f_width = np.random.randint(1, min(15, n_mels))
            f_start = np.random.randint(0, n_mels - f_width)
            spec[f_start:f_start + f_width, :] = 0.0

        return spec


def create_weighted_sampler(dataset):
    """Build a sampler that oversamples rare dialect classes."""
    labels = dataset.df["dialect_region"].values
    label_to_idx = {name: i for i, name in enumerate(CLASS_NAMES)}
    label_indices = np.array([label_to_idx[l] for l in labels])

    class_counts = np.bincount(label_indices, minlength=NUM_CLASSES)
    total = len(labels)

    # weight per sample = total / (num_classes * count_of_that_class)
    class_weights = total / (NUM_CLASSES * class_counts.astype(np.float64))
    sample_weights = class_weights[label_indices]

    return WeightedRandomSampler(
        weights=torch.from_numpy(sample_weights).double(),
        num_samples=len(sample_weights),
        replacement=True,
    )


def get_dataloaders():
    """Create train, val, and test DataLoaders ready to go."""
    pin = DEVICE.type == "cuda"

    train_ds = BirdDialectDataset(SPLITS_DIR / "train.csv", augment=True)
    val_ds = BirdDialectDataset(SPLITS_DIR / "val.csv", augment=False)
    test_ds = BirdDialectDataset(SPLITS_DIR / "test.csv", augment=False)

    train_sampler = create_weighted_sampler(train_ds)

    loaders = {
        "train": DataLoader(
            train_ds, batch_size=BATCH_SIZE, sampler=train_sampler,
            drop_last=True, num_workers=NUM_WORKERS, pin_memory=pin,
        ),
        "val": DataLoader(
            val_ds, batch_size=BATCH_SIZE, shuffle=False,
            drop_last=False, num_workers=NUM_WORKERS, pin_memory=pin,
        ),
        "test": DataLoader(
            test_ds, batch_size=BATCH_SIZE, shuffle=False,
            drop_last=False, num_workers=NUM_WORKERS, pin_memory=pin,
        ),
    }
    return loaders
