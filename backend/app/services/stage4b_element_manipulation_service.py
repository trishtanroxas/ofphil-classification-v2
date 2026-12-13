"""Stage 4B V3 — Experimental Element-Level Manipulation Screening Service (CPU-Optimized).

- Model: Unified Stage 4B V3 EfficientNetV2-S (288x288, ImageNet norm, val threshold = 0.31).
- Advisory only: NEVER replaces Stage 4A whole-document screening, NEVER auto-rejects documents,
  and NEVER influences automatic charity patient eligibility classification.
- Feature-flagged via ENABLE_STAGE4B_EXPERIMENTAL (default: false) and configurable via
  STAGE4B_MODEL_PATH for safe Azure rollout and instant rollback.
- Non-breaking: all exceptions are caught and returned as "Unable to assess".
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
import torch
import torch.nn as nn
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CKPT = ROOT / "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt"
SUPPORTED_CATEGORIES = {"SIGNATURE", "SEAL_OR_STAMP", "SEAL", "STAMP", "LOGO"}

MODEL_VERSION = "stage4b_v3_efficientnet_v2_s_unified_288"
DECISION_THRESHOLD = 0.31
UNCERTAINTY_MARGIN = 0.05
EXPERIMENTAL_NOTICE = (
    "Experimental element manipulation screening (Stage 4B V3) is advisory only and requires "
    "manual Medical Social Worker (MSW) verification. Known V3 dataset semantic limitations apply."
)


def _bbox_iou(a: List[float], b: List[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(1e-6, area_a + area_b - inter)


class Stage4BElementManipulationService:
    def __init__(self) -> None:
        self._model: Optional[nn.Module] = None
        self._device = torch.device("cpu")
        self._tfm = transforms.Compose([
            transforms.Resize((288, 288)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])

    @property
    def enabled(self) -> bool:
        return os.getenv("ENABLE_STAGE4B_EXPERIMENTAL", "false").strip().lower() in {"1", "true", "yes"}

    @property
    def checkpoint_path(self) -> Path:
        return Path(os.getenv("STAGE4B_MODEL_PATH", str(DEFAULT_CKPT)))

    def load(self) -> bool:
        if self._model is not None:
            return True
        ckpt = self.checkpoint_path
        if not ckpt.exists():
            return False
        threads = int(os.getenv("OMP_NUM_THREADS", "2"))
        torch.set_num_threads(max(1, threads))
        m = models.efficientnet_v2_s(weights=None)
        m.classifier[1] = nn.Linear(m.classifier[1].in_features, 2)
        m.load_state_dict(torch.load(ckpt, map_location=self._device, weights_only=True))
        m.to(self._device).eval()
        self._model = m
        return True

    def _validate_crop(
        self,
        doc_bgr: np.ndarray,
        bbox: List[float],
        category: str,
        yolo_conf: float,
    ) -> Tuple[Optional[Image.Image], Optional[str], float]:
        cat = category.strip().upper()
        if cat not in SUPPORTED_CATEGORIES:
            return None, f"unsupported_category:{cat}", 0.0
        if doc_bgr is None or doc_bgr.size == 0 or len(bbox) != 4:
            return None, "invalid_image_or_bbox", 0.0
        ih, iw = doc_bgr.shape[:2]
        x1, y1, x2, y2 = [float(v) for v in bbox]
        if x2 <= x1 or y2 <= y1:
            return None, "degenerate_bbox", 0.0
        bw, bh = x2 - x1, y2 - y1
        if bw < 20 or bh < 20:
            return None, "too_small_element", 0.0

        # 10% context padding matching V3 training crop extraction
        px, py = bw * 0.10, bh * 0.10
        cx1, cy1 = max(0, int(x1 - px)), max(0, int(y1 - py))
        cx2, cy2 = min(iw, int(x2 + px)), min(ih, int(y2 + py))
        crop_bgr = doc_bgr[cy1:cy2, cx1:cx2]
        if crop_bgr.size == 0 or crop_bgr.shape[0] < 16 or crop_bgr.shape[1] < 16:
            return None, "empty_crop", 0.0

        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if blur_var < 12.0:
            return None, f"excessively_blurry:{blur_var:.1f}", blur_var
        if float(gray.std()) < 6.0:
            return None, "blank_or_low_contrast", blur_var

        rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(rgb), None, blur_var

    def screen_elements(
        self,
        doc_bgr: np.ndarray,
        detections: List[Dict[str, Any]],
        force_enable: bool = False,
    ) -> Dict[str, Any]:
        """Screen YOLO11s-Seg V5 detected elements using batched CPU inference."""
        t0 = time.perf_counter()
        if not force_enable and not self.enabled:
            return {
                "enabled": False,
                "model_version": MODEL_VERSION,
                "notice": EXPERIMENTAL_NOTICE,
                "elements": [],
                "total_inference_ms": 0.0,
            }

        if not detections:
            return {
                "enabled": True,
                "model_version": MODEL_VERSION,
                "notice": EXPERIMENTAL_NOTICE,
                "elements": [],
                "total_inference_ms": round(1000.0 * (time.perf_counter() - t0), 2),
            }

        try:
            if not self.load():
                raise FileNotFoundError(f"Stage 4B checkpoint not found: {self.checkpoint_path}")

            # Deduplicate overlapping detections (IoU > 0.85 for same category)
            deduped: List[Dict[str, Any]] = []
            dups_skipped = 0
            for det in sorted(detections, key=lambda d: float(d.get("confidence", 0.0)), reverse=True):
                cat = str(det.get("category", "")).upper()
                box = det.get("bbox", [])
                if len(box) == 4 and any(
                    str(k.get("category", "")).upper() == cat and _bbox_iou(box, k["bbox"]) > 0.85
                    for k in deduped
                ):
                    dups_skipped += 1
                    continue
                deduped.append(det)

            valid_tensors: List[torch.Tensor] = []
            valid_indices: List[int] = []
            results: List[Dict[str, Any]] = []

            for idx, det in enumerate(deduped):
                cat = str(det.get("category", "UNKNOWN")).upper()
                box = det.get("bbox", [0, 0, 0, 0])
                yconf = float(det.get("confidence", 1.0))
                pil_crop, err_reason, blur_var = self._validate_crop(doc_bgr, box, cat, yconf)
                entry = {
                    "element_category": cat,
                    "bbox": box,
                    "yolo_confidence": round(yconf, 4),
                    "manipulation_score": None,
                    "screening_result": "Unable to assess",
                    "model_version": MODEL_VERSION,
                    "review_required": True,
                    "quality_note": err_reason or f"blur_var={blur_var:.1f}",
                }
                results.append(entry)
                if pil_crop is not None:
                    valid_tensors.append(self._tfm(pil_crop))
                    valid_indices.append(idx)

            if valid_tensors and self._model is not None:
                batch = torch.stack(valid_tensors).to(self._device)
                with torch.inference_mode():
                    probs = torch.softmax(self._model(batch), dim=1)[:, 1].cpu().numpy()
                for idx, prob in zip(valid_indices, probs):
                    score = round(float(prob), 4)
                    yconf = results[idx]["yolo_confidence"]
                    if yconf < 0.40 or abs(score - DECISION_THRESHOLD) <= UNCERTAINTY_MARGIN:
                        label = "Inconclusive"
                    elif score >= DECISION_THRESHOLD:
                        label = "Potential manipulation detected"
                    else:
                        label = "No manipulation detected"
                    results[idx]["manipulation_score"] = score
                    results[idx]["screening_result"] = label

            total_ms = round(1000.0 * (time.perf_counter() - t0), 2)
            return {
                "enabled": True,
                "model_version": MODEL_VERSION,
                "decision_threshold": DECISION_THRESHOLD,
                "notice": EXPERIMENTAL_NOTICE,
                "duplicates_suppressed": dups_skipped,
                "elements": results,
                "total_inference_ms": total_ms,
            }
        except Exception as exc:
            return {
                "enabled": True,
                "model_version": MODEL_VERSION,
                "notice": EXPERIMENTAL_NOTICE,
                "error": str(exc),
                "elements": [
                    {
                        "element_category": str(d.get("category", "UNKNOWN")).upper(),
                        "bbox": d.get("bbox", []),
                        "manipulation_score": None,
                        "screening_result": "Unable to assess",
                        "model_version": MODEL_VERSION,
                        "review_required": True,
                    }
                    for d in detections
                ],
                "total_inference_ms": round(1000.0 * (time.perf_counter() - t0), 2),
            }


stage4b_service = Stage4BElementManipulationService()
