"""
Pipeline 1 — Stage 3: Mask R-CNN + ResNet-50-FPN Signature & Stamp Localizer.

Retains the existing Mask R-CNN architecture (SIGNATURE, STAMP_OR_SEAL).
Note: Existing dataset annotations are rectangular bounding boxes, not pixel-accurate
segmentation masks; detection bounding boxes are exposed to Stage 4B and Stage 5.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import torch
from PIL import Image, ImageFile, ImageOps
from torchvision.models.detection import maskrcnn_resnet50_fpn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor
from torchvision.transforms import functional as F

ImageFile.LOAD_TRUNCATED_IMAGES = True

STAGE3_CLASS_MAP: Dict[int, str] = {
    1: "SIGNATURE",
    2: "STAMP_OR_SEAL",
}


def build_maskrcnn_localizer(num_classes: int = 3, pretrained_backbone: bool = False) -> torch.nn.Module:
    model = maskrcnn_resnet50_fpn(weights=None, weights_backbone=None if not pretrained_backbone else "DEFAULT")
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    in_features_mask = model.roi_heads.mask_predictor.conv5_mask.in_channels
    model.roi_heads.mask_predictor = MaskRCNNPredictor(in_features_mask, 256, num_classes)
    return model


class MaskRCNNLocalizer:
    """EXIF-aware signature and stamp bounding-box localizer exposing original-document coordinates."""

    def __init__(
        self,
        checkpoint_path: Optional[str | Path] = None,
        score_threshold: float = 0.5,
        device: Optional[str] = None,
    ) -> None:
        self.score_threshold = score_threshold
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model = build_maskrcnn_localizer(num_classes=3, pretrained_backbone=False)
        if checkpoint_path is not None and Path(checkpoint_path).exists():
            ckpt = torch.load(str(checkpoint_path), map_location="cpu", weights_only=False)
            sd = ckpt.get("model_state_dict", ckpt.get("state_dict", ckpt)) if isinstance(ckpt, dict) else ckpt
            self.model.load_state_dict(sd, strict=True)
        self.model.to(self.device).eval()

    @torch.no_grad()
    def detect(self, image_path: str | Path) -> Dict[str, object]:
        with Image.open(image_path) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
        orig_w, orig_h = img.size
        tensor = F.to_tensor(img).to(self.device)
        out = self.model([tensor])[0]

        detections: List[Dict[str, object]] = []
        boxes = out["boxes"].cpu().tolist()
        labels = out["labels"].cpu().tolist()
        scores = out["scores"].cpu().tolist()

        for box, lbl, score in zip(boxes, labels, scores):
            if float(score) < self.score_threshold:
                continue
            x1, y1, x2, y2 = [max(0.0, float(v)) for v in box]
            detections.append({
                "label": STAGE3_CLASS_MAP.get(int(lbl), f"CLASS_{lbl}"),
                "class_id": int(lbl),
                "score": round(float(score), 6),
                "bbox_xyxy": [round(x1, 2), round(y1, 2), round(min(x2, orig_w), 2), round(min(y2, orig_h), 2)],
            })

        return {
            "image_size": [orig_w, orig_h],
            "annotation_mode": "OBJECT_DETECTION_BBOX_ONLY",
            "detections": detections,
        }
