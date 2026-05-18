"""train.py

Training loop with early stopping, LR scheduling, gradient clipping,
and checkpoint saving. Runs evaluation on the test set at the end.
"""

import json
import numpy as np
import torch
import torch.nn as nn
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (
    DEVICE, LEARNING_RATE, WEIGHT_DECAY, NUM_EPOCHS,
    EARLY_STOPPING_PATIENCE, SCHEDULER_PATIENCE, SCHEDULER_FACTOR,
    GRAD_CLIP_NORM, CHECKPOINTS_DIR, CHECKPOINT_NAME, HISTORY_NAME,
    SPLITS_DIR, NUM_CLASSES,
)
from src.dataset import get_dataloaders
from src.model import BirdDialectModel


def train_one_epoch(model, loader, criterion, optimizer, device):
    """Run one pass over the training set and return loss + accuracy."""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for specs, labels in loader:
        specs, labels = specs.to(device), labels.to(device)
        batch_size = labels.size(0)

        optimizer.zero_grad()
        logits = model(specs)
        loss = criterion(logits, labels)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=GRAD_CLIP_NORM)
        optimizer.step()

        running_loss += loss.item() * batch_size
        preds = logits.argmax(dim=1)
        correct += (preds == labels).sum().item()
        total += batch_size

    return {"loss": running_loss / total, "accuracy": correct / total}


def validate(model, loader, criterion, device):
    """Evaluate on val or test set. Returns loss, accuracy, and raw predictions."""
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    all_preds = []
    all_labels = []

    with torch.no_grad():
        for specs, labels in loader:
            specs, labels = specs.to(device), labels.to(device)
            batch_size = labels.size(0)

            logits = model(specs)
            loss = criterion(logits, labels)

            running_loss += loss.item() * batch_size
            preds = logits.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += batch_size

            all_preds.append(preds.cpu().numpy())
            all_labels.append(labels.cpu().numpy())

    return {
        "loss": running_loss / total,
        "accuracy": correct / total,
        "predictions": np.concatenate(all_preds),
        "true_labels": np.concatenate(all_labels),
    }


def main():
    """Full training run: build model, train with early stopping, evaluate on test."""
    loaders = get_dataloaders()
    print(f"train batches: {len(loaders['train'])}, val batches: {len(loaders['val'])}")

    model = BirdDialectModel().to(DEVICE)

    # load class weights computed during the split step
    class_weights = np.load(SPLITS_DIR / "class_weights.npy")
    weight_tensor = torch.tensor(class_weights, dtype=torch.float32).to(DEVICE)
    criterion = nn.CrossEntropyLoss(weight=weight_tensor)

    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", patience=SCHEDULER_PATIENCE, factor=SCHEDULER_FACTOR,
    )

    # tracking
    history = {"train_loss": [], "val_loss": [], "train_acc": [], "val_acc": [], "lr": []}
    best_val_loss = float("inf")
    patience_counter = 0
    best_path = CHECKPOINTS_DIR / CHECKPOINT_NAME

    for epoch in range(1, NUM_EPOCHS + 1):
        train_metrics = train_one_epoch(model, loaders["train"], criterion, optimizer, DEVICE)
        val_metrics = validate(model, loaders["val"], criterion, DEVICE)

        current_lr = optimizer.param_groups[0]["lr"]
        scheduler.step(val_metrics["loss"])

        # log everything
        history["train_loss"].append(train_metrics["loss"])
        history["val_loss"].append(val_metrics["loss"])
        history["train_acc"].append(train_metrics["accuracy"])
        history["val_acc"].append(val_metrics["accuracy"])
        history["lr"].append(current_lr)

        print(
            f"epoch {epoch:02d} | "
            f"train loss {train_metrics['loss']:.4f} acc {train_metrics['accuracy']:.3f} | "
            f"val loss {val_metrics['loss']:.4f} acc {val_metrics['accuracy']:.3f} | "
            f"lr {current_lr:.2e}"
        )

        # checkpoint the best model
        if val_metrics["loss"] < best_val_loss:
            best_val_loss = val_metrics["loss"]
            patience_counter = 0
            torch.save(model.state_dict(), best_path)
            print(f"  -> saved best model (val loss {best_val_loss:.4f})")
        else:
            patience_counter += 1
            if patience_counter >= EARLY_STOPPING_PATIENCE:
                print(f"early stopping at epoch {epoch} (no improvement for {EARLY_STOPPING_PATIENCE} epochs)")
                break

    # save training history for plotting
    with open(CHECKPOINTS_DIR / HISTORY_NAME, "w") as f:
        json.dump(history, f, indent=2)

    # final evaluation on the test set using the best checkpoint
    print("\nloading best model for test evaluation ...")
    model.load_state_dict(torch.load(best_path, map_location=DEVICE, weights_only=True))
    test_metrics = validate(model, loaders["test"], criterion, DEVICE)
    print(f"test loss {test_metrics['loss']:.4f} | test accuracy {test_metrics['accuracy']:.3f}")

    return history, test_metrics


if __name__ == "__main__":
    main()
