"""
EdgeDoc-Inspired ID Forgery Detection — Future Training Preparation Utilities.

Architecture Lock (OFPHIL Pipeline 1):
- Deep Learning Framework: PyTorch
- Backbone: EdgeNeXt-XXS (`timm`: `edgenext_xx_small.in1k`, `features_only=True`)
- Forensic Feature Extractor: NoisePrint++ (GRIP-UNINA TruFor `dncnn.*`)
- Reference Inspiration: EdgeDoc (Idiap Research Institute, arXiv:2508.16284)

IMPORTANT:
- This module provides preprocessing, pretrained component loaders, and
  checkpoint save/load utilities for future training AFTER dataset completion.
- It does NOT invent or claim an official Idiap EdgeDoc fusion/decoder head.
- Design items still requiring verification against the EdgeDoc publication
  before final training:
    1. Exact RGB + NoisePrint++ early vs. mid-level fusion mechanism.
    2. Exact multi-scale decoder / segmentation head architecture for pixel-level
       forgery localization.
    3. Exact joint loss weighting between binary classification and pixel-level
       localization (e.g., BCE + Dice / Focal).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
import timm
import torch
import torch.nn as nn

from app.services.document_screening.forgery_detection.noiseprint_pp import (
    DEFAULT_TRUFOR_CHECKPOINT,
    NoisePrintPlusPlusExtractor,
)

EDGENEXT_MODEL_ID = "edgenext_xx_small.in1k"
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def preprocess_rgb_for_noiseprint(image: Image.Image, size: Optional[Tuple[int, int]] = (256, 256)) -> torch.Tensor:
    """Converts a PIL RGB image to a (1, 3, H, W) float32 tensor in [0, 1]."""
    img = image.convert("RGB")
    if size is not None:
        img = img.resize((size[1], size[0]), Image.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).contiguous()
    return tensor


def normalize_for_edgenext(rgb_01: torch.Tensor) -> torch.Tensor:
    """Applies ImageNet normalization to a (B, 3, H, W) float32 tensor in [0, 1]."""
    mean = torch.tensor(IMAGENET_MEAN, device=rgb_01.device, dtype=rgb_01.dtype).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=rgb_01.device, dtype=rgb_01.dtype).view(1, 3, 1, 1)
    return (rgb_01 - mean) / std


def load_edgenext_xxs_backbone(
    pretrained: bool = True,
    features_only: bool = True,
    device: Optional[str | torch.device] = None,
) -> nn.Module:
    """Loads the official timm EdgeNeXt-XXS backbone (`edgenext_xx_small.in1k`)."""
    dev = torch.device(device) if device else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = timm.create_model(
        EDGENEXT_MODEL_ID,
        pretrained=pretrained,
        features_only=features_only,
    )
    return model.to(dev)


def init_pretrained_components(
    trufor_checkpoint: Optional[Path | str] = None,
    device: Optional[str | torch.device] = None,
) -> Dict[str, Any]:
    """Initializes both frozen NoisePrint++ and pretrained EdgeNeXt-XXS backbone."""
    dev = torch.device(device) if device else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    noiseprint = NoisePrintPlusPlusExtractor(
        checkpoint_path=trufor_checkpoint or DEFAULT_TRUFOR_CHECKPOINT,
        device=dev,
    )
    noiseprint.load()
    backbone = load_edgenext_xxs_backbone(pretrained=True, features_only=True, device=dev)
    return {
        "device": str(dev),
        "noiseprint_pp": noiseprint,
        "edgenext_xxs": backbone,
        "edgenext_channels": backbone.feature_info.channels(),
        "edgenext_reduction": backbone.feature_info.reduction(),
    }


def save_training_checkpoint(
    path: Path | str,
    model: nn.Module,
    optimizer: Optional[torch.optim.Optimizer] = None,
    epoch: int = 0,
    metrics: Optional[Dict[str, Any]] = None,
) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, Any] = {
        "epoch": epoch,
        "model_state_dict": model.state_dict(),
        "metrics": metrics or {},
        "backbone_id": EDGENEXT_MODEL_ID,
        "forensic_extractor": "NoisePrint++ (GRIP-UNINA TruFor DnCNN)",
    }
    if optimizer is not None:
        payload["optimizer_state_dict"] = optimizer.state_dict()
    torch.save(payload, str(out_path))
    return out_path


def load_training_checkpoint(
    path: Path | str,
    model: nn.Module,
    device: Optional[str | torch.device] = None,
) -> Dict[str, Any]:
    dev = torch.device(device) if device else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt = torch.load(str(path), map_location=dev, weights_only=False)
    sd = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(sd, strict=True)
    return ckpt if isinstance(ckpt, dict) else {"model_state_dict": sd}
