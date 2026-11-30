"""
Pipeline 1 — Stage 4 Grad-CAM Explainability Module.

Generates Grad-CAM heatmaps and overlays for EfficientNetV2-S (Stage 4A & 4B).
IMPORTANT: Grad-CAM is an explainability visualization only — it must NOT be
interpreted as ground-truth pixel-level forgery localization.
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .efficientnetv2s_classifier import STAGE4_CLASS_MAP


class EfficientNetV2SGradCAM:
    """Hook-based Grad-CAM generator for EfficientNetV2-S binary classifiers."""

    DISCLAIMER = (
        "Grad-CAM is an explainability visualization of class-discriminative regions "
        "and must NOT be interpreted as ground-truth forgery localization."
    )

    def __init__(self, model: nn.Module, target_layer: Optional[nn.Module] = None) -> None:
        self.model = model
        self.target_layer = target_layer or getattr(model, "target_gradcam_layer")
        self._activations: Optional[torch.Tensor] = None
        self._gradients: Optional[torch.Tensor] = None
        self._handles = [
            self.target_layer.register_forward_hook(self._save_activation),
            self.target_layer.register_full_backward_hook(self._save_gradient),
        ]

    def _save_activation(self, _module: nn.Module, _inp: tuple, out: torch.Tensor) -> None:
        self._activations = out.detach()

    def _save_gradient(self, _module: nn.Module, _grad_in: tuple, grad_out: tuple) -> None:
        self._gradients = grad_out[0].detach()

    def remove_hooks(self) -> None:
        for h in self._handles:
            h.remove()
        self._handles.clear()

    def generate(
        self,
        input_tensor: torch.Tensor,
        original_rgb: Optional[np.ndarray] = None,
        target_class: Optional[int] = None,
    ) -> Dict[str, object]:
        """Run forward + backward pass and return heatmap, overlay, predicted class, and scores."""
        self.model.eval()
        self.model.zero_grad(set_to_none=True)
        logits = self.model(input_tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0).detach().cpu().numpy()
        pred_idx = int(np.argmax(probs))
        cls_idx = pred_idx if target_class is None else int(target_class)

        score = logits[:, cls_idx].sum()
        score.backward()

        assert self._activations is not None and self._gradients is not None
        weights = self._gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self._activations).sum(dim=1, keepdim=True)
        cam = F.relu(cam)
        cam_np = cam.squeeze().cpu().numpy()
        cam_np = (cam_np - cam_np.min()) / (cam_np.max() - cam_np.min() + 1e-8)

        if original_rgb is not None:
            h, w = original_rgb.shape[:2]
            heatmap_resized = cv2.resize(cam_np, (w, h), interpolation=cv2.INTER_LINEAR)
            heatmap_u8 = np.uint8(255 * heatmap_resized)
            heatmap_color = cv2.cvtColor(cv2.applyColorMap(heatmap_u8, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
            overlay = cv2.addWeighted(original_rgb, 0.55, heatmap_color, 0.45, 0)
        else:
            heatmap_resized = cam_np
            overlay = None

        return {
            "predicted_class_id": pred_idx,
            "predicted_class": STAGE4_CLASS_MAP.get(pred_idx, str(pred_idx)),
            "confidence": round(float(probs[pred_idx]), 6),
            "probabilities": {STAGE4_CLASS_MAP[i]: round(float(probs[i]), 6) for i in range(len(probs))},
            "heatmap": heatmap_resized,
            "overlay": overlay,
            "disclaimer": self.DISCLAIMER,
        }
