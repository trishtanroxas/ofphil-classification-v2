"""Non-destructive, CPU-only OCR Preprocessing Service for OFPHIL Pipeline 1 Stage 2.

- Applies gentle deskewing, L-channel CLAHE local contrast enhancement, mild denoising,
  and aspect-ratio-preserving padding/resizing to 48 x 640 for PaddleOCR recognition.
- Preserves original images untouched and records preprocessing provenance.
- Compatible with Live Document Scanner captures and existing file uploads.
- NEVER fabricates or backfills missing/unreadable OCR text from patient records.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import cv2
import numpy as np


def estimate_skew_angle(gray: np.ndarray) -> float:
    """Estimate mild skew angle (-15 to +15 deg) using minAreaRect on foreground pixels."""
    inv = cv2.bitwise_not(gray)
    _, thresh = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 30:
        return 0.0
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    if abs(angle) > 15.0 or abs(angle) < 0.8:
        return 0.0
    return float(angle)


def preprocess_ocr_crop(
    img_bgr: np.ndarray,
    target_h: int = 48,
    target_w: int = 640,
    enable_deskew: bool = True,
    enable_clahe: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Return a non-destructive preprocessed BGR crop and provenance dict."""
    if img_bgr is None or img_bgr.size == 0:
        raise ValueError("Empty OCR crop provided.")

    work = img_bgr.copy()
    h, w = work.shape[:2]
    applied_ops = []

    # 1. Mild deskewing (preserves thin handwritten strokes)
    skew_deg = 0.0
    if enable_deskew and h >= 20 and w >= 40:
        gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
        skew_deg = estimate_skew_angle(gray)
        if abs(skew_deg) >= 0.8:
            M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), skew_deg, 1.0)
            work = cv2.warpAffine(work, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            applied_ops.append(f"deskew({skew_deg:.2f}deg)")

    # 2. Gentle L-channel CLAHE for faint/low-contrast printed & handwritten strokes
    if enable_clahe:
        lab = cv2.cvtColor(work, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        l_enh = clahe.apply(l_ch)
        work = cv2.cvtColor(cv2.merge([l_enh, a_ch, b_ch]), cv2.COLOR_LAB2BGR)
        applied_ops.append("clahe_L(clip=1.8)")

    # 3. Mild edge-preserving bilateral denoise (does not erase thin strokes)
    work = cv2.bilateralFilter(work, d=3, sigmaColor=25, sigmaSpace=25)
    applied_ops.append("bilateral_mild")

    # 4. Aspect-ratio-preserving resize + right padding to (target_h, target_w)
    scale = target_h / float(max(h, 1))
    new_w = min(target_w, max(1, int(round(w * scale))))
    resized = cv2.resize(work, (new_w, target_h), interpolation=cv2.INTER_CUBIC if scale > 1.0 else cv2.INTER_AREA)
    canvas = np.full((target_h, target_w, 3), 255, dtype=np.uint8)
    canvas[:, :new_w, :] = resized
    applied_ops.append(f"aspect_resize_pad({new_w}x{target_h}->{target_w}x{target_h})")

    provenance = {
        "original_preserved": True,
        "original_shape": [int(h), int(w)],
        "output_shape": [int(target_h), int(target_w)],
        "skew_angle_deg": round(skew_deg, 2),
        "operations": applied_ops,
        "ground_truth_used": False,
    }
    return canvas, provenance
