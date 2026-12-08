"""Lightweight Document Acquisition Assessment Service for OFPHIL Pipeline 1.

Determines document acquisition characteristics where sufficient evidence is available:
  - camera_captured
  - scanned
  - photocopied
  - digitally_generated_pdf
  - rasterized_pdf
  - unknown

Never claims a definite acquisition type when insufficient evidence is available.
"""
from __future__ import annotations

import io
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
from PIL import Image


def assess_document_acquisition(
    raw_bytes: bytes,
    filename: str = "",
    mime_type: str = "",
    img_bgr: Optional[np.ndarray] = None,
    is_pdf: bool = False,
) -> Dict[str, Any]:
    """Assess acquisition modality from file format, EXIF metadata, and image statistics."""
    signals: List[str] = []
    fn_lower = (filename or "").lower()
    mime_lower = (mime_type or "").lower()

    if is_pdf or fn_lower.endswith(".pdf") or "pdf" in mime_lower:
        has_text_stream = b"/Font" in raw_bytes[:65536] or b"BT\n" in raw_bytes[:65536]
        if has_text_stream:
            signals.append("PDF contains embedded font/text objects")
            return {
                "acquisition_type": "digitally_generated_pdf",
                "display_label": "Digitally Generated PDF",
                "confidence": "MODERATE",
                "signals": signals,
                "note": "Embedded text/vector structure detected; absent camera EXIF and repeated vector graphics are expected.",
            }
        signals.append("PDF without obvious embedded font headers in initial stream")
        return {
            "acquisition_type": "rasterized_pdf",
            "display_label": "Rasterized PDF",
            "confidence": "LOW",
            "signals": signals,
            "note": "Likely scanned or rasterized PDF page; absent camera EXIF is expected.",
        }

    # Inspect EXIF metadata safely
    has_camera_exif = False
    exif_make_model = None
    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        exif = pil_img.getexif()
        if exif:
            make = exif.get(271)
            model = exif.get(272)
            if make or model:
                has_camera_exif = True
                exif_make_model = f"{make or ''} {model or ''}".strip()
                signals.append(f"Camera EXIF present ({exif_make_model})")
    except Exception:
        pass

    if has_camera_exif:
        return {
            "acquisition_type": "camera_captured",
            "display_label": "Camera-Captured Document",
            "confidence": "HIGH",
            "signals": signals,
            "note": "Natural lighting variation, perspective, shadows, and camera sensor noise are expected.",
        }

    if img_bgr is None and raw_bytes:
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)

    if img_bgr is None or img_bgr.size == 0:
        return {
            "acquisition_type": "unknown",
            "display_label": "Unknown Acquisition Type",
            "confidence": "LOW",
            "signals": ["Unable to decode image for acquisition analysis"],
            "note": "Insufficient evidence to determine document acquisition modality.",
        }

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    mean_sat = float(np.mean(hsv[:, :, 1]))
    p95_sat = float(np.percentile(hsv[:, :, 1], 95))
    bright_ratio = float(np.mean(gray > 235))
    border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
    border_std = float(np.std(border))

    if p95_sat < 18.0 and mean_sat < 8.0:
        signals.append(f"Near-grayscale chroma (mean_sat={mean_sat:.1f}, p95_sat={p95_sat:.1f})")
        if bright_ratio > 0.55 and border_std < 22.0:
            signals.append(f"Uniform bright background (bright_ratio={bright_ratio:.2f})")
            return {
                "acquisition_type": "photocopied",
                "display_label": "Photocopied / Grayscale Scanned Document",
                "confidence": "MODERATE",
                "signals": signals,
                "note": "Grayscale conversion, uniform background, and reduced chromatic signal are expected and are not evidence of forgery.",
            }
        return {
            "acquisition_type": "scanned",
            "display_label": "Scanned Document",
            "confidence": "MODERATE",
            "signals": signals,
            "note": "Scanner noise, flat illumination, and absent camera EXIF are expected.",
        }

    if bright_ratio > 0.60 and border_std < 18.0:
        signals.append(f"Flat uniform document margins (border_std={border_std:.1f}, bright_ratio={bright_ratio:.2f})")
        return {
            "acquisition_type": "scanned",
            "display_label": "Scanned or Digitally Exported Document",
            "confidence": "MODERATE",
            "signals": signals,
            "note": "Uniform background and absent EXIF metadata are expected for scans and digital exports.",
        }

    signals.append("No camera EXIF and non-uniform color/lighting; acquisition modality uncertain")
    return {
        "acquisition_type": "unknown",
        "display_label": "Unknown Acquisition Type",
        "confidence": "LOW",
        "signals": signals,
        "note": "Insufficient evidence to definitively classify acquisition modality; missing EXIF is common after messaging/web uploads and is not evidence of forgery.",
    }
