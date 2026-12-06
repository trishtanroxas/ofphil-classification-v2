"""
Pipeline 1 — ResNet-50 5-Class Document Classification Inference CLI.
Loads models/phase_04/resnet50/best_model.pt and classifies a single image.

Usage:
  python experiments/scripts/pipeline_1_document_processing/classification/infer_resnet50.py --image <path>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
DEFAULT_CKPT = ROOT / "models/phase_04/resnet50/best_model.pt"
DEFAULT_CLASSES = [
    "certificate_of_indigency",
    "water_bill",
    "government_id",
    "electricity_bill",
    "medical_certificate",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="ResNet-50 Document Classification Inference")
    parser.add_argument("--image", type=str, required=True, help="Path to input document image")
    parser.add_argument("--checkpoint", type=str, default=str(DEFAULT_CKPT))
    args = parser.parse_args()

    img_path = Path(args.image)
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    classes = ckpt.get("classes", DEFAULT_CLASSES)

    model = models.resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device).eval()

    tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    x = tf(Image.open(img_path).convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0].cpu().tolist()

    top_idx = int(max(range(len(probs)), key=lambda i: probs[i]))
    result = {
        "image": str(img_path),
        "device": str(device),
        "predicted_class": classes[top_idx],
        "confidence": round(float(probs[top_idx]), 4),
        "probabilities": {c: round(float(p), 4) for c, p in zip(classes, probs)},
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
