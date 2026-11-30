"""
Pipeline 1 — Stage 1: ResNet-50 Document Classifier wrapper.

Retains the existing verified ResNet-50 architecture and production/experimental
checkpoints without overwriting production weights.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
from PIL import Image, ImageFile, ImageOps
from torchvision import models, transforms

ImageFile.LOAD_TRUNCATED_IMAGES = True

DEFAULT_DOC_CLASSES: List[str] = [
    "certificate_of_indigency",
    "electricity_bill",
    "government_id",
    "medical_certificate",
    "water_bill",
]


def build_resnet50_classifier(num_classes: int = len(DEFAULT_DOC_CLASSES), pretrained: bool = False) -> nn.Module:
    weights = models.ResNet50_Weights.DEFAULT if pretrained else None
    model = models.resnet50(weights=weights)
    in_features = model.fc.in_features
    model.fc = nn.Linear(in_features, num_classes)
    return model


def get_resnet50_transform(image_size: int = 224) -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


def load_exif_rgb(image_path: str | Path) -> Image.Image:
    with Image.open(image_path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


class ResNet50DocumentClassifier:
    """Read-only inference wrapper around the verified Stage 1 ResNet-50 checkpoint."""

    def __init__(
        self,
        checkpoint_path: Optional[str | Path] = None,
        class_names: Optional[List[str]] = None,
        device: Optional[str] = None,
    ) -> None:
        self.class_names = class_names or list(DEFAULT_DOC_CLASSES)
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model = build_resnet50_classifier(num_classes=len(self.class_names), pretrained=False)
        self.transform = get_resnet50_transform()
        if checkpoint_path is not None and Path(checkpoint_path).exists():
            ckpt = torch.load(str(checkpoint_path), map_location="cpu", weights_only=False)
            sd = ckpt.get("model_state_dict", ckpt.get("state_dict", ckpt)) if isinstance(ckpt, dict) else ckpt
            self.model.load_state_dict(sd, strict=True)
        self.model.to(self.device).eval()

    @torch.no_grad()
    def predict(self, image_path: str | Path) -> Dict[str, object]:
        img = load_exif_rgb(image_path)
        x = self.transform(img).unsqueeze(0).to(self.device)
        logits = self.model(x)
        probs = torch.softmax(logits, dim=1).squeeze(0).cpu().tolist()
        pred_idx = int(torch.argmax(logits, dim=1).item())
        return {
            "predicted_class": self.class_names[pred_idx],
            "confidence": round(float(probs[pred_idx]), 6),
            "probabilities": {c: round(float(p), 6) for c, p in zip(self.class_names, probs)},
        }
