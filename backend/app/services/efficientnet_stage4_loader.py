"""Exact EfficientNetV2-S loader for Stage 4A (Gov ID) and Stage 4B (Supporting Docs).
Both checkpoints use torchvision.models.efficientnet_v2_s with a 1-logit binary head (nn.Linear(1280, 1)) + sigmoid.
"""
from __future__ import annotations

import time
from pathlib import Path
import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[3]
STAGE4A_CKPT = ROOT / "models/pipeline_1/stage_04_authenticity_assessment/government_id/stage4a_efficientnetv2s_v3/best_model.pt"
STAGE4B_CKPT = ROOT / "models/pipeline_1/stage_04_authenticity_assessment/supporting_documents/stage4b_efficientnetv2s_v4/best_model.pt"

EVAL_TRANSFORM = transforms.Compose([
    transforms.Resize((384, 384)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def load_stage4_efficientnet(ckpt_path: Path, device: str = "cpu") -> nn.Module:
    sd = torch.load(str(ckpt_path), map_location=device, weights_only=False)
    if isinstance(sd, dict):
        if "model_state_dict" in sd:
            sd = sd["model_state_dict"]
        elif "state_dict" in sd:
            sd = sd["state_dict"]
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model.load_state_dict(sd, strict=True)
    model.to(device)
    model.eval()
    return model


@torch.no_grad()
def predict_authenticity(model: nn.Module, image_path: Path, threshold: float = 0.5, device: str = "cpu") -> dict:
    t0 = time.perf_counter()
    x = EVAL_TRANSFORM(Image.open(image_path).convert("RGB")).unsqueeze(0).to(device)
    logit = float(model(x).squeeze().item())
    prob_manip = float(torch.sigmoid(torch.tensor(logit)).item())
    label = "SYNTHETIC_MANIPULATED" if prob_manip >= threshold else "AUTHENTIC"
    return {
        "image": image_path.name,
        "logit": round(logit, 4),
        "p_manipulated": round(prob_manip, 4),
        "p_authentic": round(1.0 - prob_manip, 4),
        "predicted_label": label,
        "threshold": threshold,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
