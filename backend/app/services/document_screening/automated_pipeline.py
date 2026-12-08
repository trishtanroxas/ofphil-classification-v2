"""
Pipeline 1 — Fully Automated Document Authenticity Assessment Pipeline.

Operates end-to-end without manual signature comparison, manual stamp verification,
manual document classification, manual cropping, or manual authenticity labeling.

Architecture:
  1. Image Quality & EXIF-Aware Preprocessing (OpenCV + PIL)
  2. Document Classification (ResNet-50 — 5 classes)
  3. Text Extraction (PaddleOCR)
  4. Visual Element Localization (YOLO11n — SIGNATURE, SEAL_OR_STAMP, LOGO)
  5. Forgery & Manipulation Detection (EfficientNetV2-S — Stage 4A ID / Stage 4B Doc)
  6. Reference-Free Signature Stroke Analysis (OpenCV — no reference signature, no SigNet/Siamese)
  7. Reference-Free Stamp & Seal Anomaly Analysis (OpenCV — no reference stamp)
  8. Digital Image Forensics (ELA, Noise Residual Inconsistency, ORB+RANSAC Copy-Move, EXIF Metadata)
  9. Rule-Based Information & Consistency Validation (OCR fields, dates, class-text alignment)
 10. Automated Evidence Consolidation, Decision Engine & Centralized Consolidation Forwarding

Training-Label Audit Note:
  Both EfficientNetV2-S checkpoints (Stage 4A ID Forgery and Stage 4B Document Manipulation)
  were trained on binary labels {0: 'AUTHENTIC', 1: 'SYNTHETIC_MANIPULATED'}. Because neither
  model has a distinct 'COUNTERFEIT' training class, SUSPECTED_COUNTERFEIT is disabled and
  all suspected manipulation/forgery cases are emitted as SUSPECTED_MANIPULATED.

Active Target Classification Outputs:
  - LIKELY_AUTHENTIC
  - SUSPECTED_MANIPULATED
  - INCONCLUSIVE

Scope Boundary:
  Provides automated document authenticity screening only — not legal authentication,
  signer identity verification, or final charity eligibility authorization.
"""
from __future__ import annotations

import io
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageChops, ImageOps
from torchvision import models, transforms

# Ensure project root is importable for Stage 4 EfficientNetV2-S loader
_PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import (
    load_stage4_checkpoint,
)

# Default trained checkpoint paths (preserved, read-only)
from app.services.document_screening.checkpoints import (
    resolve_resnet50_checkpoint,
    resolve_stage4a_checkpoint,
    resolve_stage4b_checkpoint,
    resolve_yolo11n_checkpoint,
)
from app.services.document_screening.classification.resnet_classifier import DOCUMENT_CATEGORIES

DEFAULT_RESNET50_CKPT = resolve_resnet50_checkpoint()[0] or resolve_resnet50_checkpoint()[1][0]
DEFAULT_YOLO11N_CKPT = resolve_yolo11n_checkpoint()[0] or resolve_yolo11n_checkpoint()[1][0]
DEFAULT_STAGE4A_CKPT = resolve_stage4a_checkpoint()[0] or resolve_stage4a_checkpoint()[1][0]
DEFAULT_STAGE4B_CKPT = resolve_stage4b_checkpoint()[0] or resolve_stage4b_checkpoint()[1][0]

# Validated decision thresholds & evidence weights (Stage 4 V3/V4 Verified)
DEFAULT_THRESHOLDS: Dict[str, float] = {
    "stage4a_threshold": 0.55,
    "stage4b_threshold": 0.15,
    "uncertainty_margin": 0.08,
    "min_applicable_weight": 0.40,
    "min_image_side_px": 120.0,
    "min_laplacian_blur_var": 15.0,
    "ela_suspicious_ratio": 3.2,
    "noise_suspicious_ratio": 6.0,
    "orb_suspicious_inliers": 25.0,
    "yolo_conf_threshold": 0.25,
}

DEFAULT_EVIDENCE_WEIGHTS: Dict[str, float] = {
    "efficientnetv2s_forgery": 0.80,
    "ela_forensics": 0.05,
    "noise_forensics": 0.05,
    "copy_move_forensics": 0.05,
    "metadata_forensics": 0.05,
}

DOC_CLASS_KEYWORDS: Dict[str, List[str]] = {
    "certificate_of_indigency": ["indigency", "barangay", "certify", "resident", "punong"],
    "electricity_bill": ["electric", "meralco", "kwh", "kilowatt", "power", "bill", "meter"],
    "government_id": ["republic", "philippines", "identification", "license", "passport", "id", "birth"],
    "medical_certificate": ["medical", "hospital", "clinic", "physician", "diagnosis", "patient", "doctor", "md"],
    "water_bill": ["water", "maynilad", "manila water", "cubic", "meter", "bill"],
}

EDITING_SOFTWARE_SIGNATURES = (
    "photoshop",
    "gimp",
    "canva",
    "illustrator",
    "coreldraw",
    "picsart",
    "snapseed",
    "lightroom",
    "paint.net",
    "affinity",
)


def _load_exif_aware_rgb(image_path: Path) -> Tuple[Image.Image, Dict[str, Any]]:
    """Load an image with EXIF orientation normalization and raw EXIF extraction."""
    with Image.open(image_path) as raw_img:
        fmt = (raw_img.format or image_path.suffix.lstrip(".")).upper()
        exif_dict: Dict[str, Any] = {}
        try:
            raw_exif = raw_img.getexif()
            if raw_exif:
                for tag_id, val in raw_exif.items():
                    exif_dict[str(tag_id)] = str(val)[:200]
        except Exception:
            pass
        orientation = int(exif_dict.get("274", "1")) if str(exif_dict.get("274", "1")).isdigit() else 1
        img = ImageOps.exif_transpose(raw_img).convert("RGB")
        meta = {
            "format": fmt,
            "exif_orientation": orientation,
            "exif_transposed": orientation != 1,
            "exif_tags_count": len(exif_dict),
            "software_tag": exif_dict.get("305", ""),
            "datetime_tag": exif_dict.get("306", ""),
            "make_tag": exif_dict.get("271", ""),
            "model_tag": exif_dict.get("272", ""),
        }
        return img, meta


def assess_image_quality(rgb_np: np.ndarray) -> Dict[str, Any]:
    """Compute automated image quality metrics (resolution, blur, contrast, brightness)."""
    h, w = rgb_np.shape[:2]
    gray = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast_std = float(np.std(gray))
    mean_brightness = float(np.mean(gray))

    issues: List[str] = []
    if min(h, w) < DEFAULT_THRESHOLDS["min_image_side_px"]:
        issues.append(f"LOW_RESOLUTION ({w}x{h}px)")
    if lap_var < DEFAULT_THRESHOLDS["min_laplacian_blur_var"]:
        issues.append(f"SEVERE_BLUR (laplacian_var={lap_var:.2f})")
    if contrast_std < 12.0:
        issues.append(f"LOW_CONTRAST (std={contrast_std:.2f})")

    if len(issues) >= 2 or min(h, w) < 64:
        quality_tier = "CRITICAL_LOW"
    elif len(issues) == 1:
        quality_tier = "DEGRADED"
    else:
        quality_tier = "ADEQUATE"

    return {
        "width": int(w),
        "height": int(h),
        "laplacian_sharpness": round(lap_var, 2),
        "contrast_std": round(contrast_std, 2),
        "mean_brightness": round(mean_brightness, 2),
        "quality_tier": quality_tier,
        "quality_issues": issues,
    }


def analyze_signature_strokes_reference_free(
    rgb_np: np.ndarray,
    signature_boxes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Reference-free OpenCV signature stroke analysis.
    - Requires NO reference signature and NO SigNet/Siamese network.
    - NEVER treats undetected signatures or irregular strokes as automatic evidence of forgery.
    """
    if not signature_boxes:
        return {
            "status": "NOT_DETECTED",
            "detected_count": 0,
            "regions": [],
            "anomaly_indicators": [],
            "note": (
                "No signature region localized by YOLO11n. Undetected signatures are "
                "not treated as automatic evidence of forgery."
            ),
        }

    h, w = rgb_np.shape[:2]
    regions_out: List[Dict[str, Any]] = []
    anomalies: List[str] = []

    for idx, det in enumerate(signature_boxes):
        x1, y1, x2, y2 = [int(v) for v in det["bbox_xyxy"]]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        if (x2 - x1) < 12 or (y2 - y1) < 8:
            continue

        crop_rgb = rgb_np[y1:y2, x1:x2]
        gray = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

        total_px = max(1, binary.size)
        ink_px = int(cv2.countNonZero(binary))
        ink_density = ink_px / float(total_px)

        dist = cv2.distanceTransform(binary, cv2.DIST_L2, 3)
        nz = dist[dist > 0]
        mean_stroke_w = float(np.mean(nz) * 2.0) if nz.size > 0 else 0.0
        std_stroke_w = float(np.std(nz) * 2.0) if nz.size > 0 else 0.0

        num_labels, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
        comp_count = max(0, int(num_labels - 1))
        if comp_count > 0 and ink_px > 0:
            dominant_area = int(np.max(stats[1:, cv2.CC_STAT_AREA]))
            continuity = float(dominant_area / float(ink_px))
        else:
            continuity = 0.0

        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        # Check for hard rectangular paste boundary around the signature box
        border_edge_ratio = 0.0
        if (x2 - x1) >= 20 and (y2 - y1) >= 16:
            edges = cv2.Canny(gray, 50, 150)
            border_px = (
                int(np.count_nonzero(edges[0:2, :]))
                + int(np.count_nonzero(edges[-2:, :]))
                + int(np.count_nonzero(edges[:, 0:2]))
                + int(np.count_nonzero(edges[:, -2:]))
            )
            perimeter = 2 * ((x2 - x1) + (y2 - y1))
            border_edge_ratio = border_px / float(max(1, perimeter))

        region_notes: List[str] = []
        if lap_var < 25.0:
            region_notes.append("LOW_STROKE_SHARPNESS_OBSERVED")
        if border_edge_ratio > 0.65:
            region_notes.append("RECTANGULAR_BOUNDARY_EDGE_OBSERVED")
            anomalies.append(f"signature_{idx}: elevated rectangular boundary edge ratio ({border_edge_ratio:.2f})")

        regions_out.append(
            {
                "region_index": idx,
                "bbox_xyxy": [x1, y1, x2, y2],
                "detection_confidence": round(float(det.get("confidence", 0.0)), 4),
                "ink_density": round(ink_density, 4),
                "mean_stroke_width_px": round(mean_stroke_w, 2),
                "stroke_width_std_px": round(std_stroke_w, 2),
                "connected_components": comp_count,
                "stroke_continuity_ratio": round(continuity, 4),
                "laplacian_sharpness": round(lap_var, 2),
                "boundary_edge_ratio": round(border_edge_ratio, 4),
                "observations": region_notes,
            }
        )

    return {
        "status": "ANALYZED" if regions_out else "INSUFFICIENT_REGION_SIZE",
        "detected_count": len(regions_out),
        "regions": regions_out,
        "anomaly_indicators": anomalies,
        "note": (
            "Reference-free stroke morphology analysis completed. Irregular strokes are "
            "recorded as contextual observations and never treated as standalone forgery proof."
        ),
    }


def analyze_stamps_and_seals_reference_free(
    rgb_np: np.ndarray,
    stamp_boxes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Reference-free OpenCV stamp and seal anomaly analysis.
    - Requires NO reference stamp template.
    - Evaluates circularity/geometry, ink color saturation, edge sharpness, and paste-boundary cues.
    """
    if not stamp_boxes:
        return {
            "status": "NOT_DETECTED",
            "detected_count": 0,
            "regions": [],
            "anomaly_indicators": [],
            "note": (
                "No stamp or seal localized by YOLO11n. Absence of a detected stamp is "
                "not treated as automatic evidence of forgery."
            ),
        }

    h, w = rgb_np.shape[:2]
    regions_out: List[Dict[str, Any]] = []
    anomalies: List[str] = []

    for idx, det in enumerate(stamp_boxes):
        x1, y1, x2, y2 = [int(v) for v in det["bbox_xyxy"]]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        if (x2 - x1) < 16 or (y2 - y1) < 16:
            continue

        crop_rgb = rgb_np[y1:y2, x1:x2]
        gray = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2HSV)

        sat = hsv[:, :, 1]
        colored_ink_ratio = float(np.count_nonzero(sat > 55)) / float(max(1, sat.size))
        mean_sat = float(np.mean(sat))

        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        circularity = 0.0
        if contours:
            largest = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest)
            perim = cv2.arcLength(largest, True)
            if perim > 0:
                circularity = min(1.0, float((4.0 * np.pi * area) / (perim ** 2)))

        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        geom = "CIRCULAR_SEAL" if circularity >= 0.55 else "NON_CIRCULAR_STAMP"

        region_notes: List[str] = []
        if lap_var < 25.0:
            region_notes.append("LOW_STAMP_SHARPNESS_OBSERVED")
        if colored_ink_ratio < 0.01:
            region_notes.append("MONOCHROME_OR_PHOTOCOPIED_APPEARANCE")

        regions_out.append(
            {
                "region_index": idx,
                "bbox_xyxy": [x1, y1, x2, y2],
                "detection_confidence": round(float(det.get("confidence", 0.0)), 4),
                "geometry_estimate": geom,
                "circularity": round(circularity, 4),
                "colored_ink_ratio": round(colored_ink_ratio, 4),
                "mean_saturation": round(mean_sat, 2),
                "laplacian_sharpness": round(lap_var, 2),
                "observations": region_notes,
            }
        )

    return {
        "status": "ANALYZED" if regions_out else "INSUFFICIENT_REGION_SIZE",
        "detected_count": len(regions_out),
        "regions": regions_out,
        "anomaly_indicators": anomalies,
        "note": (
            "Reference-free stamp/seal visual analysis completed. Does not verify "
            "issuing-authority legitimacy."
        ),
    }


def run_digital_forensics(
    pil_img: Image.Image,
    rgb_np: np.ndarray,
    exif_meta: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Run digital image forensic checks:
      1. Error Level Analysis (ELA) — JPEG-aware (NOT_APPLICABLE for non-JPEG lossless formats)
      2. Noise Residual Block Variance Inconsistency
      3. ORB + RANSAC Copy-Move Detection
      4. EXIF / Software Editing Metadata Analysis
    """
    results: Dict[str, Any] = {}
    fmt = exif_meta.get("format", "").upper()

    # 1. Error Level Analysis (ELA)
    if fmt in ("JPEG", "JPG"):
        try:
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            resaved = Image.open(buf).convert("RGB")
            diff = np.asarray(ImageChops.difference(pil_img, resaved), dtype=np.float32)
            diff_gray = np.mean(diff, axis=2)
            global_mean = float(np.mean(diff_gray)) + 1e-6

            # 8x8 grid block peak-to-mean ratio
            bh = max(16, diff_gray.shape[0] // 8)
            bw = max(16, diff_gray.shape[1] // 8)
            block_means = [
                float(np.mean(diff_gray[r : r + bh, c : c + bw]))
                for r in range(0, diff_gray.shape[0] - bh + 1, bh)
                for c in range(0, diff_gray.shape[1] - bw + 1, bw)
            ]
            max_block = max(block_means) if block_means else global_mean
            ela_ratio = max_block / global_mean
            ela_score = float(min(1.0, max(0.0, (ela_ratio - 1.2) / 2.5)))
            results["ela_forensics"] = {
                "status": "OK",
                "score": round(ela_score, 4),
                "ela_peak_to_mean_ratio": round(ela_ratio, 4),
                "flagged": ela_ratio >= DEFAULT_THRESHOLDS["ela_suspicious_ratio"],
            }
        except Exception as exc:
            results["ela_forensics"] = {"status": "UNAVAILABLE", "score": None, "error": str(exc)}
    else:
        results["ela_forensics"] = {
            "status": "NOT_APPLICABLE",
            "score": None,
            "reason": f"ELA requires JPEG compression history; input format is {fmt or 'UNKNOWN'}.",
            "flagged": False,
        }

    # 2. Noise Residual Variance Inconsistency
    try:
        gray = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY).astype(np.float32)
        denoised = cv2.GaussianBlur(gray, (5, 5), 1.0)
        residual = gray - denoised
        bh = max(32, residual.shape[0] // 6)
        bw = max(32, residual.shape[1] // 6)
        variances = [
            float(np.var(residual[r : r + bh, c : c + bw]))
            for r in range(0, residual.shape[0] - bh + 1, bh)
            for c in range(0, residual.shape[1] - bw + 1, bw)
        ]
        if len(variances) >= 4:
            p90 = float(np.percentile(variances, 90))
            p10 = float(np.percentile(variances, 10)) + 1e-4
            noise_ratio = p90 / p10
            noise_score = float(min(1.0, max(0.0, (noise_ratio - 1.5) / 5.0)))
            results["noise_forensics"] = {
                "status": "OK",
                "score": round(noise_score, 4),
                "p90_to_p10_variance_ratio": round(noise_ratio, 4),
                "flagged": noise_ratio >= DEFAULT_THRESHOLDS["noise_suspicious_ratio"],
            }
        else:
            results["noise_forensics"] = {
                "status": "NOT_APPLICABLE",
                "score": None,
                "reason": "Image too small for multi-block noise residual comparison.",
                "flagged": False,
            }
    except Exception as exc:
        results["noise_forensics"] = {"status": "UNAVAILABLE", "score": None, "error": str(exc)}

    # 3. ORB + RANSAC Copy-Move Detection
    try:
        gray_u8 = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY)
        # Downscale very large images for deterministic speed
        max_dim = max(gray_u8.shape)
        if max_dim > 1000:
            scale = 1000.0 / max_dim
            gray_u8 = cv2.resize(gray_u8, (int(gray_u8.shape[1] * scale), int(gray_u8.shape[0] * scale)))

        orb = cv2.ORB_create(nfeatures=1200)
        kps, desc = orb.detectAndCompute(gray_u8, None)
        if desc is None or len(kps) < 20:
            results["copy_move_forensics"] = {
                "status": "NOT_APPLICABLE",
                "score": None,
                "inlier_count": 0,
                "reason": "Insufficient ORB keypoints for copy-move analysis.",
                "flagged": False,
            }
        else:
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
            matches = bf.knnMatch(desc, desc, k=3)
            src_pts = []
            dst_pts = []
            for m_list in matches:
                if len(m_list) < 2:
                    continue
                for m in m_list[1:]:
                    if m.distance < 32:
                        pt1 = kps[m.queryIdx].pt
                        pt2 = kps[m.trainIdx].pt
                        dist_px = float(np.hypot(pt1[0] - pt2[0], pt1[1] - pt2[1]))
                        if dist_px > 25.0:
                            src_pts.append(pt1)
                            dst_pts.append(pt2)
                            break

            inlier_count = 0
            if len(src_pts) >= 8:
                src_arr = np.float32(src_pts).reshape(-1, 1, 2)
                dst_arr = np.float32(dst_pts).reshape(-1, 1, 2)
                _, mask = cv2.findHomography(src_arr, dst_arr, cv2.RANSAC, 5.0)
                if mask is not None:
                    inlier_count = int(np.sum(mask))

            cmfd_score = float(min(1.0, inlier_count / 30.0))
            results["copy_move_forensics"] = {
                "status": "OK",
                "score": round(cmfd_score, 4),
                "inlier_count": inlier_count,
                "flagged": inlier_count >= DEFAULT_THRESHOLDS["orb_suspicious_inliers"],
            }
    except Exception as exc:
        results["copy_move_forensics"] = {"status": "UNAVAILABLE", "score": None, "error": str(exc)}

    # 4. EXIF / Software Metadata Analysis
    sw = (exif_meta.get("software_tag") or "").strip().lower()
    if exif_meta.get("exif_tags_count", 0) == 0:
        results["metadata_forensics"] = {
            "status": "NOT_APPLICABLE",
            "score": None,
            "software_tag": "",
            "reason": "No EXIF metadata present (common in scanned/re-encoded images).",
            "flagged": False,
        }
    else:
        editing_hit = any(sig in sw for sig in EDITING_SOFTWARE_SIGNATURES)
        results["metadata_forensics"] = {
            "status": "OK",
            "score": 0.85 if editing_hit else 0.05,
            "software_tag": exif_meta.get("software_tag", ""),
            "editing_software_detected": editing_hit,
            "flagged": editing_hit,
        }

    return results


def validate_ocr_and_consistency(
    predicted_doc_class: str,
    ocr_text: str,
    ocr_confidence: Optional[float],
    expected_patient_name: str = "",
) -> Dict[str, Any]:
    """Rule-based information extraction and consistency validation."""
    text_clean = (ocr_text or "").strip()
    text_lower = text_clean.lower()

    dates = re.findall(
        r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})\b",
        text_clean,
        flags=re.IGNORECASE,
    )
    amounts = re.findall(r"(?:PHP|Php|P|₱)\s*[\d,]+(?:\.\d{2})?", text_clean)

    discrepancies: List[str] = []
    notes: List[str] = []

    if not text_clean:
        notes.append("NO_OCR_TEXT_EXTRACTED")
    else:
        # Check keyword alignment with ResNet-50 predicted class
        expected_kws = DOC_CLASS_KEYWORDS.get(predicted_doc_class, [])
        matched_kws = [kw for kw in expected_kws if kw in text_lower]
        if expected_kws and not matched_kws:
            notes.append(
                f"CLASS_KEYWORD_NOT_FOUND: No typical keywords for '{predicted_doc_class}' found in OCR text."
            )

        if not dates:
            notes.append("NO_STANDARD_DATE_PATTERN_EXTRACTED")

        if expected_patient_name:
            parts = [p for p in expected_patient_name.strip().lower().split() if len(p) > 2]
            if parts and not any(p in text_lower for p in parts):
                discrepancies.append(
                    "PATIENT_NAME_DISCREPANCY: Expected patient name tokens not found in extracted OCR text."
                )

    return {
        "status": "COMPLETED" if text_clean else "INSUFFICIENT_TEXT",
        "extracted_dates": dates[:10],
        "extracted_amounts": amounts[:10],
        "character_count": len(text_clean),
        "ocr_mean_confidence": round(float(ocr_confidence), 4) if ocr_confidence is not None else None,
        "discrepancies": discrepancies,
        "informational_notes": notes,
    }


def consolidate_evidence_and_decide(
    quality: Dict[str, Any],
    stage4_result: Dict[str, Any],
    forensics: Dict[str, Any],
    signature_analysis: Dict[str, Any],
    stamp_analysis: Dict[str, Any],
    validation_result: Dict[str, Any],
    thresholds: Optional[Dict[str, float]] = None,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Automated Evidence Consolidation & Decision Engine.

    Target Outputs (per training-label audit):
      - LIKELY_AUTHENTIC
      - SUSPECTED_MANIPULATED
      - INCONCLUSIVE
      (SUSPECTED_COUNTERFEIT is disabled because binary checkpoints do not have a counterfeit class.)

    Guarantees:
      - Missing/UNAVAILABLE/NOT_APPLICABLE evidence is NEVER treated as zero risk.
      - Undetected signatures or irregular strokes NEVER automatically trigger SUSPECTED_MANIPULATED.
      - No manual review dependency within Pipeline 1.
    """
    th = thresholds or DEFAULT_THRESHOLDS
    wt = weights or DEFAULT_EVIDENCE_WEIGHTS

    scores: Dict[str, Optional[float]] = {
        "efficientnetv2s_forgery": stage4_result.get("manipulation_probability"),
        "ela_forensics": forensics.get("ela_forensics", {}).get("score"),
        "noise_forensics": forensics.get("noise_forensics", {}).get("score"),
        "copy_move_forensics": forensics.get("copy_move_forensics", {}).get("score"),
        "metadata_forensics": forensics.get("metadata_forensics", {}).get("score"),
    }
    statuses: Dict[str, str] = {
        "efficientnetv2s_forgery": stage4_result.get("status", "UNAVAILABLE"),
        "ela_forensics": forensics.get("ela_forensics", {}).get("status", "UNAVAILABLE"),
        "noise_forensics": forensics.get("noise_forensics", {}).get("status", "UNAVAILABLE"),
        "copy_move_forensics": forensics.get("copy_move_forensics", {}).get("status", "UNAVAILABLE"),
        "metadata_forensics": forensics.get("metadata_forensics", {}).get("status", "UNAVAILABLE"),
    }

    applicable: Dict[str, Dict[str, float]] = {}
    excluded: Dict[str, str] = {}
    for k, w_val in wt.items():
        st = str(statuses.get(k, "UNAVAILABLE")).upper()
        sc = scores.get(k)
        if st == "OK" and sc is not None:
            applicable[k] = {"weight": float(w_val), "score": float(sc)}
        else:
            excluded[k] = st

    w_sum = sum(v["weight"] for v in applicable.values())
    agg_score: Optional[float] = None
    if w_sum > 0.0:
        agg_score = sum(v["weight"] * v["score"] for v in applicable.values()) / w_sum

    forensic_flags = [
        name
        for name in ("ela_forensics", "noise_forensics", "copy_move_forensics", "metadata_forensics")
        if forensics.get(name, {}).get("flagged") is True
    ]

    detected_anomalies: List[str] = []
    stage4_prob = stage4_result.get("manipulation_probability")
    model_stage = str(stage4_result.get("model_stage", "STAGE_4B_DOCUMENT_MANIPULATION"))
    stage_th = th["stage4a_threshold"] if "4A" in model_stage else th["stage4b_threshold"]
    margin = th["uncertainty_margin"]

    if stage4_prob is not None and stage4_prob >= stage_th:
        detected_anomalies.append(
            f"{model_stage}: manipulation probability {stage4_prob:.4f} >= threshold {stage_th:.2f}"
        )
    for f_name in forensic_flags:
        detected_anomalies.append(f"{f_name}: supplementary forensic anomaly indicator")
    for d in validation_result.get("discrepancies", []):
        detected_anomalies.append(d)

    # Decision Rules (Validation-Optimized Defense-Lock)
    # Ordinary scanning, photocopying, compression, or an isolated classical forensic
    # indicator never overrides high-confidence neural authenticity.
    if quality.get("quality_tier") == "CRITICAL_LOW":
        decision = "INCONCLUSIVE"
        rationale = (
            f"Critical low image quality ({', '.join(quality.get('quality_issues', []))}) "
            "prevents reliable automated authenticity assessment."
        )
    elif w_sum < th["min_applicable_weight"] or agg_score is None:
        decision = "INCONCLUSIVE"
        rationale = (
            f"Insufficient applicable evidence weight ({w_sum:.2f} < {th['min_applicable_weight']:.2f}); "
            "missing evidence is not treated as zero risk."
        )
    elif stage4_prob is not None and stage4_prob >= stage_th + margin:
        decision = "SUSPECTED_MANIPULATED"
        rationale = (
            f"High-confidence neural manipulation probability ({stage4_prob:.4f} >= {stage_th + margin:.2f}) "
            f"from {model_stage} (threshold={stage_th:.2f}, aggregate risk={agg_score:.4f})."
        )
    elif stage4_prob is not None and stage4_prob <= stage_th - margin:
        decision = "LIKELY_AUTHENTIC"
        rationale = (
            f"High-confidence neural authenticity ({stage4_prob:.4f} <= {stage_th - margin:.2f}) "
            f"from {model_stage} (threshold={stage_th:.2f}, aggregate risk={agg_score:.4f}). "
            "Supplementary forensic/CV signals recorded without overriding neural authenticity."
        )
    elif stage4_prob is not None:
        # Borderline neural zone: [stage_th - margin, stage_th + margin]
        if agg_score >= stage_th or len(forensic_flags) >= 2:
            decision = "SUSPECTED_MANIPULATED"
            rationale = (
                f"Borderline neural score ({stage4_prob:.4f} near {stage_th:.2f}) corroborated by "
                f"aggregate risk ({agg_score:.4f}) or multiple forensic flags ({forensic_flags})."
            )
        elif agg_score <= stage_th - 0.15 and len(forensic_flags) == 0:
            decision = "LIKELY_AUTHENTIC"
            rationale = (
                f"Borderline neural score ({stage4_prob:.4f}) supported by low aggregate risk "
                f"({agg_score:.4f}) and zero supplementary forensic anomalies."
            )
        else:
            decision = "INCONCLUSIVE"
            rationale = (
                f"Genuine borderline uncertainty ({stage4_prob:.4f} within +/-{margin:.2f} of "
                f"{stage_th:.2f}; aggregate risk={agg_score:.4f})."
            )
    else:
        decision = "INCONCLUSIVE"
        rationale = "Primary neural forgery detector unavailable; supplementary forensics alone are insufficient."

    return {
        "classification": decision,
        "aggregate_risk_score": round(agg_score, 6) if agg_score is not None else None,
        "applicable_weight_sum": round(w_sum, 4),
        "applicable_sources": list(applicable.keys()),
        "excluded_sources": excluded,
        "detected_anomalies": detected_anomalies,
        "decision_rationale": rationale,
        "manual_review_required": False,
        "automated_pipeline_complete": True,
        "label_audit_capability": {
            "active_classes": ["LIKELY_AUTHENTIC", "SUSPECTED_MANIPULATED", "INCONCLUSIVE"],
            "disabled_classes": ["SUSPECTED_COUNTERFEIT"],
            "reason": (
                "Training-label audit confirmed Stage 4A and Stage 4B EfficientNetV2-S checkpoints "
                "are binary {0: AUTHENTIC, 1: SYNTHETIC_MANIPULATED} classifiers without a distinct "
                "COUNTERFEIT label."
            ),
        },
        "scope_disclaimer": (
            "Automated document authenticity screening only. Does not establish legal "
            "authentication, signer identity verification, or final charity eligibility authorization."
        ),
    }


class AutomatedDocumentAuthenticityPipeline:
    """
    Finalized Pipeline 1 — Fully Automated Document Authenticity Assessment.
    Loads existing trained checkpoints (ResNet-50, YOLO11n, EfficientNetV2-S 4A/4B)
    and PaddleOCR lazily and runs end-to-end screening without any manual steps.
    """

    def __init__(
        self,
        resnet50_ckpt: Optional[Path] = None,
        yolo11n_ckpt: Optional[Path] = None,
        stage4a_ckpt: Optional[Path] = None,
        stage4b_ckpt: Optional[Path] = None,
        device: Optional[str] = None,
        enable_ocr: bool = True,
        consolidation_callback: Optional[Callable[[Dict[str, Any]], Any]] = None,
    ) -> None:
        self.resnet50_ckpt = Path(resnet50_ckpt) if resnet50_ckpt else DEFAULT_RESNET50_CKPT
        self.yolo11n_ckpt = Path(yolo11n_ckpt) if yolo11n_ckpt else DEFAULT_YOLO11N_CKPT
        self.stage4a_ckpt = Path(stage4a_ckpt) if stage4a_ckpt else DEFAULT_STAGE4A_CKPT
        self.stage4b_ckpt = Path(stage4b_ckpt) if stage4b_ckpt else DEFAULT_STAGE4B_CKPT
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.enable_ocr = enable_ocr
        self.consolidation_callback = consolidation_callback

        self._resnet_model: Optional[nn.Module] = None
        self._resnet_classes: List[str] = []
        self._yolo_model: Any = None
        self._stage4a_model: Optional[nn.Module] = None
        self._stage4b_model: Optional[nn.Module] = None
        self._ocr_engine: Any = None
        self._ocr_init_attempted: bool = False

        self._resnet_tf = transforms.Compose(
            [
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ]
        )
        self._stage4_tf = transforms.Compose(
            [
                transforms.Resize((384, 384)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ]
        )

    def _load_resnet50(self) -> None:
        if self._resnet_model is not None:
            return
        if not self.resnet50_ckpt.exists():
            resolved, _ = resolve_resnet50_checkpoint()
            if resolved is None:
                return
            self.resnet50_ckpt = resolved
        ckpt = torch.load(self.resnet50_ckpt, map_location=self.device, weights_only=False)
        sd = ckpt.get("model_state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
        classes = list(ckpt.get("classes") or ckpt.get("class_names") or DOCUMENT_CATEGORIES) if isinstance(ckpt, dict) else list(DOCUMENT_CATEGORIES)
        model = models.resnet50(weights=None)
        if isinstance(sd, dict) and "fc.1.weight" in sd:
            dropout_p = float(ckpt.get("dropout", 0.3)) if isinstance(ckpt, dict) else 0.3
            model.fc = nn.Sequential(
                nn.Dropout(p=dropout_p),
                nn.Linear(model.fc.in_features, len(classes)),
            )
        else:
            model.fc = nn.Linear(model.fc.in_features, len(classes))
        model.load_state_dict(sd, strict=True)
        model.to(self.device).eval()
        self._resnet_model = model
        self._resnet_classes = classes

    def _load_yolo11n(self) -> None:
        if self._yolo_model is not None:
            return
        if not self.yolo11n_ckpt.exists():
            resolved, _ = resolve_yolo11n_checkpoint()
            if resolved is None:
                return
            self.yolo11n_ckpt = resolved
        try:
            from ultralytics import YOLO
            self._yolo_model = YOLO(str(self.yolo11n_ckpt))
        except Exception:
            self._yolo_model = None

    def _load_stage4_model(self, ckpt_path: Path, stage: str) -> Optional[nn.Module]:
        if not ckpt_path.exists():
            resolver = resolve_stage4a_checkpoint if stage.upper() == "4A" else resolve_stage4b_checkpoint
            resolved, _ = resolver()
            if resolved is None:
                return None
            ckpt_path = resolved
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        sd = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
        if any(k.startswith("features.") for k in sd.keys()):
            model = models.efficientnet_v2_s(weights=None)
            in_features = model.classifier[1].in_features
            num_out = int(sd["classifier.1.weight"].shape[0]) if "classifier.1.weight" in sd else 2
            model.classifier[1] = nn.Linear(in_features, num_out)
            model.load_state_dict(sd, strict=True)
            model._num_outputs = num_out  # type: ignore[attr-defined]
            return model.to(self.device).eval()
        model, _ = load_stage4_checkpoint(str(ckpt_path), stage=stage, device=self.device)
        model._num_outputs = 2  # type: ignore[attr-defined]
        return model.eval()

    def _load_stage4a(self) -> None:
        if self._stage4a_model is not None:
            return
        self._stage4a_model = self._load_stage4_model(self.stage4a_ckpt, stage="4A")

    def _load_stage4b(self) -> None:
        if self._stage4b_model is not None:
            return
        self._stage4b_model = self._load_stage4_model(self.stage4b_ckpt, stage="4B")

    def _load_ocr(self) -> None:
        if self._ocr_init_attempted or not self.enable_ocr:
            return
        self._ocr_init_attempted = True
        try:
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
            from paddleocr import PaddleOCR

            self._ocr_engine = PaddleOCR(use_angle_cls=True, lang="en")
        except Exception:
            self._ocr_engine = None

    def classify_document(self, pil_img: Image.Image) -> Dict[str, Any]:
        self._load_resnet50()
        if self._resnet_model is None or not self._resnet_classes:
            return {"status": "UNAVAILABLE", "predicted_class": "unknown", "confidence": 0.0, "probabilities": {}}
        x = self._resnet_tf(pil_img).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = self._resnet_model(x)
            probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
        top_idx = int(np.argmax(probs))
        return {
            "status": "OK",
            "predicted_class": self._resnet_classes[top_idx],
            "confidence": round(float(probs[top_idx]), 4),
            "probabilities": {cls: round(float(p), 4) for cls, p in zip(self._resnet_classes, probs)},
        }

    def localize_elements(self, rgb_np: np.ndarray) -> Dict[str, Any]:
        self._load_yolo11n()
        if self._yolo_model is None:
            return {"status": "UNAVAILABLE", "detections": [], "counts": {}}
        bgr_np = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2BGR)
        preds = self._yolo_model.predict(
            source=bgr_np,
            imgsz=1024,
            conf=DEFAULT_THRESHOLDS["yolo_conf_threshold"],
            verbose=False,
        )
        detections: List[Dict[str, Any]] = []
        counts: Dict[str, int] = {"SIGNATURE": 0, "SEAL_OR_STAMP": 0, "LOGO": 0}
        if preds:
            res = preds[0]
            names = res.names or {}
            for box in res.boxes:
                cls_id = int(box.cls.item())
                label = str(names.get(cls_id, cls_id))
                conf = float(box.conf.item())
                x1, y1, x2, y2 = [int(round(v)) for v in box.xyxy[0].tolist()]
                detections.append(
                    {"label": label, "confidence": round(conf, 4), "bbox_xyxy": [x1, y1, x2, y2]}
                )
                counts[label] = counts.get(label, 0) + 1
        return {"status": "OK", "detections": detections, "counts": counts}

    def extract_ocr(self, rgb_np: np.ndarray) -> Dict[str, Any]:
        if not self.enable_ocr:
            return {"status": "DISABLED", "text": "", "word_count": 0, "mean_confidence": None}
        self._load_ocr()
        if self._ocr_engine is None:
            return {"status": "UNAVAILABLE", "text": "", "word_count": 0, "mean_confidence": None}
        try:
            bgr_np = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2BGR)
            res = self._ocr_engine.ocr(bgr_np)
            texts: List[str] = []
            confs: List[float] = []
            if res:
                for page in res:
                    if isinstance(page, dict) and "rec_texts" in page:
                        texts.extend([str(t) for t in page.get("rec_texts", []) if t])
                        confs.extend([float(c) for c in page.get("rec_scores", [])])
                    elif isinstance(page, list):
                        for line in page:
                            if isinstance(line, (list, tuple)) and len(line) >= 2:
                                txt_pair = line[1]
                                if isinstance(txt_pair, (list, tuple)) and len(txt_pair) >= 2:
                                    texts.append(str(txt_pair[0]))
                                    confs.append(float(txt_pair[1]))
            mean_conf = float(np.mean(confs)) if confs else None
            return {
                "status": "OK",
                "text": "\n".join(texts),
                "word_count": len(texts),
                "mean_confidence": round(mean_conf, 4) if mean_conf is not None else None,
            }
        except Exception as exc:
            return {"status": "UNAVAILABLE", "text": "", "word_count": 0, "mean_confidence": None, "error": str(exc)}

    def detect_forgery(self, pil_img: Image.Image, predicted_doc_class: str) -> Dict[str, Any]:
        is_id = predicted_doc_class == "government_id"
        if is_id:
            self._load_stage4a()
            model = self._stage4a_model
            stage = "STAGE_4A_ID_FORGERY"
        else:
            self._load_stage4b()
            model = self._stage4b_model
            stage = "STAGE_4B_DOCUMENT_MANIPULATION"

        if model is None:
            return {
                "status": "UNAVAILABLE",
                "model_stage": stage,
                "authentic_probability": None,
                "manipulation_probability": None,
                "predicted_label": None,
            }

        x = self._stage4_tf(pil_img).unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits = model(x)
            num_out = getattr(model, "_num_outputs", logits.shape[-1] if logits.ndim >= 2 else 1)
            if num_out == 1:
                p_manip = float(torch.sigmoid(logits.squeeze()).item())
                p_auth = 1.0 - p_manip
            else:
                probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
                p_auth = float(probs[0])
                p_manip = float(probs[1])
        stage_threshold = (
            DEFAULT_THRESHOLDS["stage4a_threshold"] if is_id else DEFAULT_THRESHOLDS["stage4b_threshold"]
        )
        return {
            "status": "OK",
            "model_stage": stage,
            "authentic_probability": round(p_auth, 6),
            "manipulation_probability": round(p_manip, 6),
            "threshold": stage_threshold,
            "predicted_label": "SYNTHETIC_MANIPULATED" if p_manip >= stage_threshold else "AUTHENTIC",
        }

    def forward_to_centralized_consolidation(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Build and forward standardized Pipeline 1 evidence payload to centralized consolidation."""
        payload = {
            "source_pipeline": "PIPELINE_1_DOCUMENT_AUTHENTICITY",
            "assessment_id": report["assessment_id"],
            "document_id": report["document_id"],
            "timestamp_utc": report["timestamp_utc"],
            "document_class": report["document_classification"].get("predicted_class"),
            "document_class_confidence": report["document_classification"].get("confidence"),
            "authenticity_classification": report["decision"]["classification"],
            "aggregate_risk_score": report["decision"]["aggregate_risk_score"],
            "forgery_manipulation_probability": report["forgery_detection"].get("manipulation_probability"),
            "detected_anomalies": report["decision"]["detected_anomalies"],
            "image_quality_tier": report["image_quality"]["quality_tier"],
            "ocr_extracted_dates": report["information_validation"]["extracted_dates"],
            "ocr_discrepancies": report["information_validation"]["discrepancies"],
            "manual_review_required": False,
        }
        if self.consolidation_callback is not None:
            self.consolidation_callback(payload)
        return payload

    def assess_document(
        self,
        image_path: str | Path,
        document_id: Optional[str] = None,
        expected_patient_name: str = "",
    ) -> Dict[str, Any]:
        """Run complete automated Pipeline 1 document authenticity assessment."""
        path = Path(image_path)
        doc_id = document_id or path.stem
        assessment_id = f"p1-{uuid.uuid4().hex[:12]}"

        pil_img, exif_meta = _load_exif_aware_rgb(path)
        rgb_np = np.asarray(pil_img)

        # 1. Image Quality
        quality = assess_image_quality(rgb_np)

        # 2. ResNet-50 Document Classification
        doc_cls = self.classify_document(pil_img)

        # 3. YOLO11n Localization
        localization = self.localize_elements(rgb_np)
        sig_boxes = [d for d in localization["detections"] if d["label"] == "SIGNATURE"]
        stamp_boxes = [d for d in localization["detections"] if d["label"] == "SEAL_OR_STAMP"]

        # 4. PaddleOCR Text Extraction
        ocr_res = self.extract_ocr(rgb_np)

        # 5. EfficientNetV2-S Forgery / Manipulation Detection
        stage4_res = self.detect_forgery(pil_img, doc_cls.get("predicted_class", "unknown"))

        # 6. Reference-Free OpenCV Signature & Stamp Analysis
        sig_res = analyze_signature_strokes_reference_free(rgb_np, sig_boxes)
        stamp_res = analyze_stamps_and_seals_reference_free(rgb_np, stamp_boxes)

        # 7. Digital Image Forensics
        forensics_res = run_digital_forensics(pil_img, rgb_np, exif_meta)

        # 8. Rule-Based Information Validation
        val_res = validate_ocr_and_consistency(
            predicted_doc_class=doc_cls.get("predicted_class", "unknown"),
            ocr_text=ocr_res.get("text", ""),
            ocr_confidence=ocr_res.get("mean_confidence"),
            expected_patient_name=expected_patient_name,
        )

        # 9. Automated Evidence Consolidation & Decision
        decision = consolidate_evidence_and_decide(
            quality=quality,
            stage4_result=stage4_res,
            forensics=forensics_res,
            signature_analysis=sig_res,
            stamp_analysis=stamp_res,
            validation_result=val_res,
        )

        report: Dict[str, Any] = {
            "assessment_id": assessment_id,
            "document_id": doc_id,
            "filename": path.name,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "image_quality": quality,
            "exif_metadata": exif_meta,
            "document_classification": doc_cls,
            "element_localization": localization,
            "ocr_extraction": {
                "status": ocr_res.get("status"),
                "word_count": ocr_res.get("word_count"),
                "mean_confidence": ocr_res.get("mean_confidence"),
                "text_preview": (ocr_res.get("text") or "")[:400],
            },
            "forgery_detection": stage4_res,
            "signature_analysis": sig_res,
            "stamp_seal_analysis": stamp_res,
            "digital_forensics": forensics_res,
            "information_validation": val_res,
            "decision": decision,
        }

        # 10. Forward to Centralized Evidence Consolidation
        report["centralized_consolidation_payload"] = self.forward_to_centralized_consolidation(report)
        return report
