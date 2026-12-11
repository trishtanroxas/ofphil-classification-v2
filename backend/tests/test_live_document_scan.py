"""Automated CPU-only functional tests for Live Document Scanning (backend)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import cv2
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.document_scan_service import process_scan_frame


def _make_synthetic_doc_bytes(dark: bool = False, with_quad: bool = True) -> bytes:
    img = np.full((600, 800, 3), 20 if dark else 40, dtype=np.uint8)
    if with_quad:
        # Draw a crisp tilted white document with high-contrast text lines
        pts = np.array([[140, 80], [660, 100], [680, 520], [120, 500]], dtype=np.int32)
        cv2.fillPoly(img, [pts], (35, 35, 35) if dark else (220, 220, 220))
        for y in range(150, 450, 35):
            cv2.line(img, (200, y), (600, y + 5), (15, 15, 15) if dark else (30, 30, 30), 3)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    assert ok
    return buf.tobytes()


def test_perspective_correction_and_original_preservation():
    raw_bytes = _make_synthetic_doc_bytes(dark=False, with_quad=True)
    expected_sha = hashlib.sha256(raw_bytes).hexdigest()

    res = process_scan_frame(raw_bytes)
    assert res["provenance"]["original_preserved_unmodified"] is True
    assert res["provenance"]["destructive_enhancement_applied"] is False
    assert res["provenance"]["original_sha256"] == expected_sha
    assert res["quality"]["boundary_detected"] is True
    assert res["provenance"]["perspective_corrected"] is True
    assert len(res["derivative_bytes"]) > 0
    assert res["quad_normalized"] is not None and len(res["quad_normalized"]) == 4


def test_low_light_and_missing_boundary_guidance():
    dark_bytes = _make_synthetic_doc_bytes(dark=True, with_quad=False)
    res = process_scan_frame(dark_bytes)
    assert res["quality"]["is_ready"] is False
    assert "low_light" in res["quality"]["issues"]
    assert res["quality"]["guidance"] == "Improve lighting."


def test_invalid_payload_rejected():
    try:
        process_scan_frame(b"not-an-image")
        assert False, "Expected ValueError"
    except ValueError:
        pass
