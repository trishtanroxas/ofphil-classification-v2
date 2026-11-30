"""
Pipeline 1 — Stage 4A & Stage 4B: Independent EfficientNetV2-S Binary Classifiers.

Stage 4A: ID Forgery Classification (AUTHENTIC vs SYNTHETIC_MANIPULATED)
Stage 4B: Supporting Document Manipulation Classification (AUTHENTIC vs SYNTHETIC_MANIPULATED)

Each stage uses its own independent model instance, classification head, dataset,
training config, and checkpoint. Weights are NEVER shared between 4A and 4B.
"""
from __future__ import annotations

from typing import Dict, Optional

import torch
import torch.nn as nn
from torchvision.models import EfficientNet_V2_S_Weights, efficientnet_v2_s

STAGE4_CLASS_MAP: Dict[int, str] = {
    0: "AUTHENTIC",
    1: "SYNTHETIC_MANIPULATED",
}


def _adapt_first_conv_channels(model: nn.Module, in_channels: int) -> None:
    """Safely adapt the first Conv2d stem for multi-channel forensic ablation without corrupting RGB weights."""
    if in_channels == 3:
        return
    first_conv: nn.Conv2d = model.features[0][0]
    new_conv = nn.Conv2d(
        in_channels=in_channels,
        out_channels=first_conv.out_channels,
        kernel_size=first_conv.kernel_size,
        stride=first_conv.stride,
        padding=first_conv.padding,
        bias=first_conv.bias is not None,
    )
    with torch.no_grad():
        new_conv.weight[:, :3, :, :] = first_conv.weight
        mean_w = first_conv.weight.mean(dim=1, keepdim=True)
        for c in range(3, in_channels):
            new_conv.weight[:, c : c + 1, :, :] = mean_w * 0.1
        if first_conv.bias is not None and new_conv.bias is not None:
            new_conv.bias.copy_(first_conv.bias)
    model.features[0][0] = new_conv


class _BaseEfficientNetV2SBinaryClassifier(nn.Module):
    """Base EfficientNetV2-S binary classifier returning 2 raw logits for CrossEntropyLoss."""

    stage_name: str = "STAGE4_BASE"

    def __init__(
        self,
        pretrained: bool = True,
        dropout: float = 0.3,
        in_channels: int = 3,
        num_classes: int = 2,
    ) -> None:
        super().__init__()
        self.in_channels = in_channels
        self.num_classes = num_classes
        weights = EfficientNet_V2_S_Weights.DEFAULT if pretrained else None
        backbone = efficientnet_v2_s(weights=weights)
        _adapt_first_conv_channels(backbone, in_channels=in_channels)

        in_features = backbone.classifier[1].in_features
        backbone.classifier = nn.Sequential(
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(in_features, num_classes),
        )
        self.net = backbone

    @property
    def target_gradcam_layer(self) -> nn.Module:
        """Final convolutional feature block used for Grad-CAM explainability."""
        return self.net.features[-1]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class EfficientNetV2SIDClassifier(_BaseEfficientNetV2SBinaryClassifier):
    """Stage 4A — Independent EfficientNetV2-S classifier for Government IDs."""

    stage_name: str = "STAGE_4A_ID_FORGERY"


class EfficientNetV2SDocumentClassifier(_BaseEfficientNetV2SBinaryClassifier):
    """Stage 4B — Independent EfficientNetV2-S classifier for Supporting Documents."""

    stage_name: str = "STAGE_4B_DOCUMENT_MANIPULATION"


def build_stage4a_id_model(
    pretrained: bool = True,
    dropout: float = 0.3,
    in_channels: int = 3,
) -> EfficientNetV2SIDClassifier:
    return EfficientNetV2SIDClassifier(pretrained=pretrained, dropout=dropout, in_channels=in_channels, num_classes=2)


def build_stage4b_document_model(
    pretrained: bool = True,
    dropout: float = 0.3,
    in_channels: int = 3,
) -> EfficientNetV2SDocumentClassifier:
    return EfficientNetV2SDocumentClassifier(pretrained=pretrained, dropout=dropout, in_channels=in_channels, num_classes=2)


def save_stage4_checkpoint(
    model: _BaseEfficientNetV2SBinaryClassifier,
    path: str,
    metadata: Optional[Dict[str, object]] = None,
) -> None:
    payload = {
        "stage_name": model.stage_name,
        "in_channels": model.in_channels,
        "num_classes": model.num_classes,
        "class_map": STAGE4_CLASS_MAP,
        "model_state_dict": model.state_dict(),
        "metadata": metadata or {},
    }
    torch.save(payload, path)


def load_stage4_checkpoint(
    path: str,
    stage: str = "4A",
    device: Optional[str] = None,
) -> tuple[_BaseEfficientNetV2SBinaryClassifier, Dict[str, object]]:
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    in_channels = int(ckpt.get("in_channels", 3))
    if stage.upper() == "4A":
        model: _BaseEfficientNetV2SBinaryClassifier = build_stage4a_id_model(pretrained=False, in_channels=in_channels)
    else:
        model = build_stage4b_document_model(pretrained=False, in_channels=in_channels)
    model.load_state_dict(ckpt["model_state_dict"], strict=True)
    dev = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    model.to(dev).eval()
    return model, ckpt.get("metadata", {})
