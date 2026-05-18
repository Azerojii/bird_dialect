"""assign_dialects.py

Assigns geographic grid cells, creates stratified train/val/test splits
with no location leakage, and computes class weights.
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CLASS_NAMES, NUM_CLASSES, SPLITS_DIR, METADATA_CSV


def create_location_groups(df, grid_size=0.25):
    """Snap each recording to a ~25 km grid cell so nearby recordings stay together."""
    lat_bin = (df["latitude"] / grid_size).round().astype(int)
    lon_bin = (df["longitude"] / grid_size).round().astype(int)
    return lat_bin.astype(str) + "_" + lon_bin.astype(str)


def create_splits(df):
    """Split into train (70%), val (15%), test (15%) with geographic grouping."""
    labels = df["dialect_region"].values
    groups = df["location_group"].values

    # first split: 70% train vs 30% temp
    sgkf_outer = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42)
    # grab the first fold where fold 0 is ~33% — we'll use 2 folds for train, 1 for temp
    # actually, use n_splits that gives us roughly 70/30
    # with n_splits=3, each fold is ~33%, so train=66%, test=33%
    # close enough — we'll do a second split on the 33% to get val and test

    # outer: ~67% train, ~33% remaining
    for train_idx, temp_idx in sgkf_outer.split(df, labels, groups):
        break  # just grab the first fold

    train_df = df.iloc[train_idx].copy()
    temp_df = df.iloc[temp_idx].copy()

    # inner: split the remaining ~33% into val and test (roughly 50/50)
    temp_labels = temp_df["dialect_region"].values
    temp_groups = temp_df["location_group"].values
    sgkf_inner = StratifiedGroupKFold(n_splits=2, shuffle=True, random_state=42)
    for val_idx, test_idx in sgkf_inner.split(temp_df, temp_labels, temp_groups):
        break

    val_df = temp_df.iloc[val_idx].copy()
    test_df = temp_df.iloc[test_idx].copy()

    # sanity check: no location groups leak across splits
    train_groups = set(train_df["location_group"])
    val_groups = set(val_df["location_group"])
    test_groups = set(test_df["location_group"])

    assert train_groups.isdisjoint(val_groups), "location leak between train and val!"
    assert train_groups.isdisjoint(test_groups), "location leak between train and test!"
    assert val_groups.isdisjoint(test_groups), "location leak between val and test!"

    print(f"split sizes — train: {len(train_df)}, val: {len(val_df)}, test: {len(test_df)}")
    return train_df, val_df, test_df


def compute_class_weights(train_df):
    """Inverse-frequency weights so rare classes get penalized more on errors."""
    counts = train_df["dialect_region"].value_counts()
    total = len(train_df)
    weights = np.zeros(NUM_CLASSES, dtype=np.float32)

    for i, name in enumerate(CLASS_NAMES):
        class_count = counts.get(name, 1)
        weights[i] = total / (NUM_CLASSES * class_count)

    return weights


def main():
    """Read metadata, assign grid cells, split, compute weights, and save everything."""
    df = pd.read_csv(METADATA_CSV)

    # make sure spec_path exists for every row
    df = df.dropna(subset=["spec_path"])
    print(f"working with {len(df)} recordings that have spectrograms")

    df["location_group"] = create_location_groups(df)
    print(f"assigned {df['location_group'].nunique()} unique grid cells")

    train_df, val_df, test_df = create_splits(df)

    # save split CSVs
    train_df.to_csv(SPLITS_DIR / "train.csv", index=False)
    val_df.to_csv(SPLITS_DIR / "val.csv", index=False)
    test_df.to_csv(SPLITS_DIR / "test.csv", index=False)

    # class weights from the training set only
    weights = compute_class_weights(train_df)
    np.save(SPLITS_DIR / "class_weights.npy", weights)

    print("class weights:", {name: f"{w:.2f}" for name, w in zip(CLASS_NAMES, weights)})
    print(f"saved splits and weights to {SPLITS_DIR}")


if __name__ == "__main__":
    main()
