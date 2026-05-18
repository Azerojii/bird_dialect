"""model.py

EfficientNet-B0 adapted for single-channel mel spectrograms.
Pretrained on ImageNet, with a learned 1->3 channel adapter
and a fresh classifier head.
"""

import torch
import torch.nn as nn
import torchvision.models as models

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import NUM_CLASSES, DROPOUT


class BirdDialectModel(nn.Module):

    def __init__(self, num_classes=NUM_CLASSES, pretrained=True, dropout=DROPOUT):
        super().__init__()

        # learned projection from 1 grayscale channel to 3 (what EfficientNet expects)
        self.channel_adapter = nn.Conv2d(1, 3, kernel_size=1)

        # load pretrained EfficientNet-B0 and gut the classifier
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        self.backbone = models.efficientnet_b0(weights=weights)
        self.backbone.classifier = nn.Identity()  # outputs (batch, 1280)

        # fresh head for our dialect classes
        self.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(1280, num_classes),
        )

    def forward(self, x):
        # x: (batch, 1, 128, 216)
        x = self.channel_adapter(x)   # -> (batch, 3, 128, 216)
        x = self.backbone(x)          # -> (batch, 1280)
        x = self.classifier(x)        # -> (batch, num_classes) raw logits
        return x

    def freeze_backbone(self):
        """Lock the pretrained weights so only the head and adapter train."""
        for param in self.backbone.parameters():
            param.requires_grad = False

    def unfreeze_backbone(self):
        """Unlock everything for full fine-tuning."""
        for param in self.backbone.parameters():
            param.requires_grad = True
