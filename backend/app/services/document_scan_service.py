"""CPU-only OpenCV Live Document Scanning & Provenance Service for OFPHIL.

Design guarantees:
- Strictly CPU-only (no GPU usage; safe while YOLO11s-Seg trains on GPU).
- Original captured image bytes are NEVER modified, sharpened, recompressed, or color-shifted.
- Perspective-corrected / cropped derivatives are generated separately for OCR/preview only.
- Explicit scan provenance metadata is recorded so scanning geometry corrections are never
  misinterpreted as document manipulation by Stage 4A/4C.
- No patient PII is logged.
"""

from __future__ import annotations

import base64
import hashlib
import time
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

ALLOWED_SCAN_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_SCAN_FILE_BYTES = 15 * 1024 * 1024  # 15 MB


def _order_quad_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]  # top-left
    rect[2] = pts[np.argmax(s)]  # bottom-right
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]  # top-right
    rect[3] = pts[np.argmax(diff)]  # bottom-left
    return rect


def _detect_document_quad(img_bgr: np.ndarray) -> Tuple[Optional[np.ndarray], float]:
    """Detect largest 4-point document contour on a downscaled copy for fast CPU execution."""
    h, w = img_bgr.shape[:2]
    max_dim = 800.0
    scale = min(1.0, max_dim / max(h, w))
    small = cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1.0 else img_bgr
    sh, sw = small.shape[:2]
    img_area = float(sh * sw)

    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:8]

    for c in contours:
        area = cv2.contourArea(c)
        area_ratio = area / max(img_area, 1.0)
        if area_ratio < 0.18 or area_ratio > 0.98:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            quad = approx.reshape(4, 2).astype("float32") / scale
            return _order_quad_points(quad), round(area_ratio, 4)

    return None, 0.0


def _four_point_transform(img_bgr: np.ndarray, quad: np.ndarray) -> np.ndarray:
    tl, tr, br, bl = quad
    width_a = float(np.linalg.norm(br - bl))
    width_b = float(np.linalg.norm(tr - tl))
    max_w = max(int(max(width_a, width_b)), 64)

    height_a = float(np.linalg.norm(tr - br))
    height_b = float(np.linalg.norm(tl - bl))
    max_h = max(int(max(height_a, height_b)), 64)

    dst = np.array(
        [[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]],
        dtype="float32",
    )
    M = cv2.getPerspectiveTransform(quad, dst)
    warped = cv2.warpPerspective(img_bgr, M, (max_w, max_h), flags=cv2.INTER_CUBIC)
    return warped


def assess_image_quality(img_bgr: np.ndarray, quad: Optional[np.ndarray], area_ratio: float) -> Dict[str, Any]:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(np.mean(gray))
    glare_ratio = float(np.mean(gray >= 248))

    issues: List[str] = []
    guidance = "Document ready for capture."

    if brightness_mean < 55.0:
        issues.append("low_light")
        guidance = "Improve lighting."
    elif brightness_mean > 225.0:
        issues.append("excessive_brightness")
        guidance = "Reduce excessive brightness."
    elif glare_ratio > 0.12:
        issues.append("glare")
        guidance = "Tilt slightly to reduce glare."

    if blur_score < 60.0:
        issues.append("blurry")
        if guidance == "Document ready for capture.":
            guidance = "Hold the camera steady."

    if quad is None:
        issues.append("boundary_not_detected")
        if guidance == "Document ready for capture.":
            guidance = "Position the document within the frame."
    elif area_ratio < 0.25:
        issues.append("too_far")
        if guidance == "Document ready for capture.":
            guidance = "Move the document closer."

    return {
        "blur_score": round(blur_score, 2),
        "brightness_mean": round(brightness_mean, 2),
        "glare_ratio": round(glare_ratio, 4),
        "boundary_detected": quad is not None,
        "document_area_ratio": round(area_ratio, 4),
        "issues": issues,
        "is_ready": len(issues) == 0,
        "guidance": guidance,
    }


def process_scan_frame(image_bytes: bytes) -> Dict[str, Any]:
    """Decode captured frame, assess quality, and build a non-destructive perspective-corrected derivative."""
    if not image_bytes:
        raise ValueError("Empty image payload.")
    if len(image_bytes) > MAX_SCAN_FILE_BYTES:
        raise ValueError("Captured image exceeds 15 MB limit.")

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError("Unable to decode captured image.")

    h, w = img_bgr.shape[:2]
    original_sha256 = hashlib.sha256(image_bytes).hexdigest()
    quad, area_ratio = _detect_document_quad(img_bgr)
    quality = assess_image_quality(img_bgr, quad, area_ratio)

    perspective_applied = False
    derivative_bgr = img_bgr
    if quad is not None:
        try:
            derivative_bgr = _four_point_transform(img_bgr, quad)
            perspective_applied = True
        except Exception:
            derivative_bgr = img_bgr
            perspective_applied = False

    # Encode derivative without artificial sharpening or color shifts
    ok, deriv_buf = cv2.imencode(".jpg", derivative_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    derivative_bytes = deriv_buf.tobytes() if ok else image_bytes
    derivative_sha256 = hashlib.sha256(derivative_bytes).hexdigest()
    dh, dw = derivative_bgr.shape[:2]

    provenance = {
        "capture_source": "live_camera_scan",
        "original_preserved_unmodified": True,
        "original_sha256": original_sha256,
        "derivative_sha256": derivative_sha256,
        "perspective_corrected": perspective_applied,
        "destructive_enhancement_applied": False,
        "original_dimensions": {"width": int(w), "height": int(h)},
        "derivative_dimensions": {"width": int(dw), "height": int(dh)},
        "processed_at_unix": round(time.time(), 3),
        "forensic_note": (
            "Original unmodified capture is retained for Stage 4A/4C forensic analysis. "
            "Perspective-corrected derivative is recorded separately for OCR/preview provenance."
        ),
    }

    return {
        "quality": quality,
        "provenance": provenance,
        "derivative_bytes": derivative_bytes,
        "derivative_preview_b64": base64.b64encode(derivative_bytes).decode("ascii"),
        "quad_normalized": (
            [[round(float(x / w), 4), round(float(y / h), 4)] for x, y in quad]
            if quad is not None
            else None
        ),
    }
