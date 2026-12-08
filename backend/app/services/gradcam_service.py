"""Stage 4A — Grad-CAM Explainability for EfficientNetV2-S.

Generates class activation heatmaps and coordinate-aligned overlays from the
active EfficientNetV2-S checkpoint (`model.features[-1]`).
Note: Grad-CAM highlights image regions contributing to the classifier score;
it is NOT an exact forgery segmentation mask or definitive proof of manipulation.
"""
from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn


def generate_efficientnet_gradcam(
    model: nn.Module,
    input_tensor: torch.Tensor,
    orig_rgb: np.ndarray,
    alpha: float = 0.45,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return `(heatmap_rgb, overlay_rgb)` resized to match `orig_rgb` coordinates."""
    activations = []
    gradients = []

    target_layer = model.features[-1]
    fh = target_layer.register_forward_hook(lambda _m, _i, o: activations.append(o.detach()))
    bh = target_layer.register_full_backward_hook(lambda _m, _gi, go: gradients.append(go[0].detach()))

    try:
        model.eval()
        model.zero_grad(set_to_none=True)
        x = input_tensor.clone().detach().requires_grad_(True)
        logits = model(x)
        score = logits.squeeze() if logits.shape[-1] == 1 else logits[0, 1]
        score.backward()

        act = activations[0][0]      # [C, H, W]
        grad = gradients[0][0]       # [C, H, W]
        weights = grad.mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((weights * act).sum(dim=0)).cpu().numpy()
        if cam.max() > 0:
            cam = cam / cam.max()

        oh, ow = orig_rgb.shape[:2]
        cam_resized = cv2.resize(cam.astype(np.float32), (ow, oh), interpolation=cv2.INTER_CUBIC)
        cam_u8 = np.clip(cam_resized * 255.0, 0, 255).astype(np.uint8)
        heatmap_bgr = cv2.applyColorMap(cam_u8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)
        overlay_rgb = cv2.addWeighted(orig_rgb, 1.0 - alpha, heatmap_rgb, alpha, 0.0)
        return heatmap_rgb, overlay_rgb
    finally:
        fh.remove()
        bh.remove()
