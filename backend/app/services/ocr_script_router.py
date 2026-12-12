"""
Lightweight, Non-Training Printed vs. Handwritten Text Crop Router (Stage 2).

Operates at the individual detected text-box crop level so a single document
can contain mixed printed and handwritten fields (never assumes all medical
fields are handwritten or all ID fields are printed).

Uses interpretable OpenCV/NumPy stroke-geometry features:
  1. Diagonal gradient energy ratio (handwriting has higher non-orthogonal strokes).
  2. Connected-component height & baseline irregularity (printed text has uniform baselines).
  3. Foreground stroke-width / ink-density uniformity.

Outputs explicit `"uncertain"` classification when the score falls inside the
calibrated uncertainty band, preventing overconfident misrouting.
"""
from __future__ import annotations

from typing import Any, Dict

import cv2
import numpy as np

# Default thresholds calibrated strictly on validation crops (never tuned on locked test).
DEFAULT_PRINTED_MAX_SCORE = 0.42
DEFAULT_HANDWRITTEN_MIN_SCORE = 0.58


def extract_script_features(crop_bgr: np.ndarray) -> Dict[str, float]:
    """Extract lightweight, deterministic visual features from a text crop."""
    if crop_bgr is None or crop_bgr.size == 0:
        return {
            "diag_grad_ratio": 0.5,
            "cc_height_cv": 0.5,
            "baseline_std_norm": 0.5,
            "ink_ratio": 0.0,
        }

    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY) if crop_bgr.ndim == 3 else crop_bgr.copy()
    h, w = gray.shape[:2]
    # Normalize height to 48px for scale-invariant stroke analysis
    target_h = 48
    scale = target_h / float(max(1, h))
    new_w = max(16, min(640, int(round(w * scale))))
    resized = cv2.resize(gray, (new_w, target_h), interpolation=cv2.INTER_AREA)

    # 1. Diagonal vs. orthogonal Sobel gradient energy
    gx = cv2.Sobel(resized, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(resized, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(np.abs(gy), np.abs(gx) + 1e-6)))  # [0, 90]
    strong = mag > (np.percentile(mag, 75) + 1e-3)
    if np.any(strong):
        diag_mask = strong & (ang >= 20.0) & (ang <= 70.0)
        diag_grad_ratio = float(mag[diag_mask].sum() / (mag[strong].sum() + 1e-6))
    else:
        diag_grad_ratio = 0.5

    # 2. Adaptive binary ink mask (dark ink on lighter background)
    blur = cv2.GaussianBlur(resized, (3, 3), 0)
    _, bw = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    ink_ratio = float(np.mean(bw > 0))
    if ink_ratio > 0.65:
        bw = 255 - bw
        ink_ratio = float(np.mean(bw > 0))

    # 3. Connected-component height & baseline irregularity
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    heights = []
    bottoms = []
    for idx in range(1, num_labels):
        area = stats[idx, cv2.CC_STAT_AREA]
        ch = stats[idx, cv2.CC_STAT_HEIGHT]
        top = stats[idx, cv2.CC_STAT_TOP]
        if area >= 12 and ch >= 6:
            heights.append(float(ch))
            bottoms.append(float(top + ch))

    if len(heights) >= 3:
        cc_height_cv = float(np.std(heights) / (np.mean(heights) + 1e-6))
        baseline_std_norm = float(np.std(bottoms) / float(target_h))
    else:
        cc_height_cv = 0.45
        baseline_std_norm = 0.15

    return {
        "diag_grad_ratio": round(diag_grad_ratio, 4),
        "cc_height_cv": round(min(1.5, cc_height_cv), 4),
        "baseline_std_norm": round(min(1.0, baseline_std_norm), 4),
        "ink_ratio": round(ink_ratio, 4),
    }


def classify_text_crop_script(
    crop_bgr: np.ndarray,
    printed_max_score: float = DEFAULT_PRINTED_MAX_SCORE,
    handwritten_min_score: float = DEFAULT_HANDWRITTEN_MIN_SCORE,
) -> Dict[str, Any]:
    """
    Classify a single text crop as 'printed', 'handwritten', or 'uncertain'.

    Returns:
      - script_type: 'printed' | 'handwritten' | 'uncertain'
      - route_branch: 'printed' | 'handwritten' (fallback branch when uncertain)
      - handwritten_score: float in [0, 1]
      - confidence: float in [0, 1]
      - uncertain: bool
      - features: dict of raw interpretable features
    """
    feats = extract_script_features(crop_bgr)
    # Weighted interpretable linear score in [0, 1] (no trained parameters)
    # Printed text: lower diagonal gradient ratio (~0.25-0.45), lower height CV (~0.15-0.35), tighter baseline (~0.04-0.10)
    # Handwritten text: higher diagonal gradient ratio (~0.45-0.65), higher height CV (~0.35-0.65), looser baseline (~0.10-0.25)
    f_diag = np.clip((feats["diag_grad_ratio"] - 0.25) / 0.35, 0.0, 1.0)
    f_hcv = np.clip((feats["cc_height_cv"] - 0.18) / 0.45, 0.0, 1.0)
    f_base = np.clip((feats["baseline_std_norm"] - 0.05) / 0.18, 0.0, 1.0)

    hw_score = float(0.45 * f_diag + 0.30 * f_hcv + 0.25 * f_base)

    if hw_score <= printed_max_score:
        script_type = "printed"
        route_branch = "printed"
        uncertain = False
        conf = float(np.clip(1.0 - (hw_score / max(1e-6, printed_max_score)) * 0.35, 0.55, 0.99))
    elif hw_score >= handwritten_min_score:
        script_type = "handwritten"
        route_branch = "handwritten"
        uncertain = False
        conf = float(np.clip(0.65 + ((hw_score - handwritten_min_score) / max(1e-6, 1.0 - handwritten_min_score)) * 0.34, 0.55, 0.99))
    else:
        script_type = "uncertain"
        # Conservative fallback: route uncertain crops to printed V4 if below midpoint, else handwritten official
        mid = 0.5 * (printed_max_score + handwritten_min_score)
        route_branch = "handwritten" if hw_score >= mid else "printed"
        uncertain = True
        conf = 0.50

    return {
        "script_type": script_type,
        "route_branch": route_branch,
        "handwritten_score": round(hw_score, 4),
        "confidence": round(conf, 4),
        "uncertain": uncertain,
        "features": feats,
    }
