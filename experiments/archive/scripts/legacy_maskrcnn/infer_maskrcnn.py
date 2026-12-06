"""
Pipeline 1 — Mask R-CNN (ResNet-50-FPN) Signature & Stamp Localization Inference CLI.
Loads models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt and runs real inference on a document image.

Usage:
  python experiments/scripts/pipeline_1_document_processing/localization/infer_maskrcnn.py --image <path>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
import torch
import torchvision
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
DEFAULT_CKPT = ROOT / "models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt"
INV_CLASS_MAP = {1: "SIGNATURE", 2: "STAMP_OR_SEAL"}


def build_model(num_classes: int = 3):
    model = torchvision.models.detection.maskrcnn_resnet50_fpn(weights=None, weights_backbone=None)
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    in_features_mask = model.roi_heads.mask_predictor.conv5_mask.in_channels
    model.roi_heads.mask_predictor = MaskRCNNPredictor(in_features_mask, 256, num_classes)
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description="Mask R-CNN Signature & Stamp Inference")
    parser.add_argument("--image", type=str, required=True, help="Path to input document image")
    parser.add_argument("--checkpoint", type=str, default=str(DEFAULT_CKPT))
    parser.add_argument("--score-thresh", type=float, default=0.35)
    parser.add_argument("--max-dim", type=int, default=800)
    args = parser.parse_args()

    img_path = Path(args.image)
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_model(num_classes=3)
    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    sd = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(sd)
    model.to(device).eval()

    img_bgr = cv2.imread(str(img_path))
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    h, w = img_rgb.shape[:2]
    scale = min(1.0, args.max_dim / float(max(h, w)))
    work = cv2.resize(img_rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1.0 else img_rgb
    img_t = torch.as_tensor(work, dtype=torch.float32).permute(2, 0, 1) / 255.0

    with torch.no_grad():
        out = model([img_t.to(device)])[0]

    detections: List[Dict[str, Any]] = []
    boxes = out["boxes"].cpu().numpy()
    labels = out["labels"].cpu().numpy()
    scores = out["scores"].cpu().numpy()
    masks = out["masks"].cpu().numpy()

    for b, lbl, sc, m in zip(boxes, labels, scores, masks):
        if float(sc) < args.score_thresh:
            continue
        x1, y1, x2, y2 = [round(float(v) / scale, 1) for v in b]
        mask_area_px = int((m[0] >= 0.5).sum())
        detections.append({
            "class": INV_CLASS_MAP.get(int(lbl), str(lbl)),
            "confidence": round(float(sc), 4),
            "bbox_xyxy": [x1, y1, x2, y2],
            "mask_area_px_scaled": mask_area_px,
        })

    result = {
        "image": str(img_path),
        "device": str(device),
        "score_threshold": args.score_thresh,
        "detection_count": len(detections),
        "detections": detections,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
