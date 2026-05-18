"""evaluate.py

Generates training curve plots, confusion matrices, and a
classification report from the trained model.
"""

import json
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, classification_report
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    CLASS_NAMES, DEVICE, CHECKPOINTS_DIR, CHECKPOINT_NAME,
    HISTORY_NAME, SPLITS_DIR,
)
from src.dataset import get_dataloaders
from src.model import BirdDialectModel
from src.train import validate


def plot_training_curves(history, save_path):
    """Three-panel figure: loss, accuracy, and learning rate over epochs."""
    epochs = range(1, len(history["train_loss"]) + 1)

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # loss
    axes[0].plot(epochs, history["train_loss"], label="train")
    axes[0].plot(epochs, history["val_loss"], label="val")
    axes[0].set_xlabel("epoch")
    axes[0].set_ylabel("loss")
    axes[0].set_title("loss over epochs")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # accuracy
    axes[1].plot(epochs, history["train_acc"], label="train")
    axes[1].plot(epochs, history["val_acc"], label="val")
    axes[1].set_xlabel("epoch")
    axes[1].set_ylabel("accuracy")
    axes[1].set_title("accuracy over epochs")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # learning rate
    axes[2].plot(epochs, history["lr"], color="tab:green")
    axes[2].set_xlabel("epoch")
    axes[2].set_ylabel("learning rate")
    axes[2].set_title("LR schedule")
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"saved training curves to {save_path}")


def plot_confusion_matrix(true_labels, predictions, save_path):
    """Side-by-side confusion matrices: raw counts and row-normalized percentages."""
    cm = confusion_matrix(true_labels, predictions)
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True) * 100

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    for ax, data, fmt, title in [
        (axes[0], cm, "d", "confusion matrix (counts)"),
        (axes[1], cm_norm, ".1f", "confusion matrix (%)"),
    ]:
        im = ax.imshow(data, cmap="Blues", aspect="auto")
        ax.set_xticks(range(len(CLASS_NAMES)))
        ax.set_yticks(range(len(CLASS_NAMES)))
        ax.set_xticklabels(CLASS_NAMES, rotation=45, ha="right", fontsize=8)
        ax.set_yticklabels(CLASS_NAMES, fontsize=8)
        ax.set_xlabel("predicted")
        ax.set_ylabel("true")
        ax.set_title(title)

        # put numbers in each cell
        for i in range(len(CLASS_NAMES)):
            for j in range(len(CLASS_NAMES)):
                val = f"{data[i, j]:{fmt}}"
                color = "white" if data[i, j] > data.max() / 2 else "black"
                ax.text(j, i, val, ha="center", va="center", color=color, fontsize=8)

        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    plt.tight_layout()
    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"saved confusion matrix to {save_path}")


def main():
    """Load the best model, run it on the test set, and generate all plots + metrics."""
    # load training history
    history_path = CHECKPOINTS_DIR / HISTORY_NAME
    with open(history_path) as f:
        history = json.load(f)

    plot_training_curves(history, CHECKPOINTS_DIR / "training_curves.png")

    # load model and run test predictions
    model = BirdDialectModel().to(DEVICE)
    checkpoint = CHECKPOINTS_DIR / CHECKPOINT_NAME
    model.load_state_dict(torch.load(checkpoint, map_location=DEVICE, weights_only=True))

    loaders = get_dataloaders()
    class_weights = np.load(SPLITS_DIR / "class_weights.npy")
    weight_tensor = torch.tensor(class_weights, dtype=torch.float32).to(DEVICE)
    criterion = nn.CrossEntropyLoss(weight=weight_tensor)

    test_metrics = validate(model, loaders["test"], criterion, DEVICE)

    print("\n" + "=" * 60)
    print("TEST SET RESULTS")
    print("=" * 60)
    print(f"accuracy: {test_metrics['accuracy']:.3f}")
    print()
    print(classification_report(
        test_metrics["true_labels"], test_metrics["predictions"],
        target_names=CLASS_NAMES,
    ))

    plot_confusion_matrix(
        test_metrics["true_labels"],
        test_metrics["predictions"],
        CHECKPOINTS_DIR / "confusion_matrix.png",
    )


if __name__ == "__main__":
    main()
