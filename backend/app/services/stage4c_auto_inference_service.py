"""Experimental Stage 4C Automatic Element-Level Random Forest Inference Service.
Pipeline: Document -> YOLO11n localization -> Crop -> Auto Otsu Mask -> 12 Features -> Category-Specific RF.
Strict routing:
  - signature -> Signature RF (Experimental)
  - logo -> Logo RF (Experimental)
  - stamp -> Stamp RF (Experimental)
  - ink_seal / dry_seal / SEAL_OR_STAMP (ambiguous) -> UNSUPPORTED_CATEGORY
"""
from __future__ import annotations

import time
from pathlib import Path
import cv2
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RF_DIR = ROOT / "models/pipeline_1/stage_04_authenticity_assessment/element_level/random_forest"
SUPPORTED_CATEGORIES = {"signature", "logo", "stamp"}
_RF_BUNDLE_CACHE: dict[str, dict] = {}


def _get_rf_bundle(cat: str) -> dict | None:
    if cat in _RF_BUNDLE_CACHE:
        return _RF_BUNDLE_CACHE[cat]
    ckpt_path = RF_DIR / f"stage4c_rf_{cat}_experimental.joblib"
    if not ckpt_path.is_file():
        return None
    bundle = joblib.load(ckpt_path)
    _RF_BUNDLE_CACHE[cat] = bundle
    return bundle


def get_available_rf_categories() -> list[str]:
    return [cat for cat in sorted(SUPPORTED_CATEGORIES) if (RF_DIR / f"stage4c_rf_{cat}_experimental.joblib").is_file()]

FEATURE_ORDER_12 = [
    "width", "height", "aspect_ratio", "fg_pixels", "fg_ratio",
    "connected_components", "perimeter", "solidity",
    "stroke_width_mean", "stroke_width_std", "edge_density", "hu_moment_0_log",
]


def generate_auto_mask(crop_bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return mask


def extract_12_morphological_features(mask_gray: np.ndarray) -> np.ndarray:
    h, w = mask_gray.shape[:2]
    b = (mask_gray > 127).astype(np.uint8)
    fg = int(b.sum())
    n_cc, _ = cv2.connectedComponents(b)
    cnts, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    perim = float(sum(cv2.arcLength(c, True) for c in cnts))
    hull = float(sum(cv2.contourArea(cv2.convexHull(c)) for c in cnts)) if cnts else 0.0
    sol = fg / hull if hull > 0 else 0.0
    dist = cv2.distanceTransform(b, cv2.DIST_L2, 5)
    fgd = dist[b > 0]
    sw_m = float(2.0 * fgd.mean()) if fgd.size else 0.0
    sw_s = float(2.0 * fgd.std()) if fgd.size else 0.0
    ed = float((cv2.Canny(mask_gray, 50, 150) > 0).mean())
    hu = cv2.HuMoments(cv2.moments(b)).flatten()
    hu0 = float(-np.sign(hu[0]) * np.log10(abs(hu[0]) + 1e-12))
    vec = np.array([[w, h, w / max(1, h), fg, fg / float(max(1, h * w)), max(0, n_cc - 1), perim, sol, sw_m, sw_s, ed, hu0]], dtype=float)
    return np.clip(np.nan_to_num(vec, nan=0.0, posinf=0.0, neginf=0.0), -1e6, 1e6)


def assess_element_crop(crop_bgr: np.ndarray, element_category: str) -> dict:
    cat = element_category.lower().strip()
    if cat in ("seal", "ink_seal", "dry_seal", "seal_or_stamp") or cat not in SUPPORTED_CATEGORIES:
        return {
            "element_category": element_category,
            "status": "UNSUPPORTED_CATEGORY",
            "reason": "Ink seals, dry seals, and ambiguous SEAL_OR_STAMP detections are not supported for binary Stage 4C RF classification.",
            "experimental_only": True,
        }
    t0 = time.perf_counter()
    bundle = _get_rf_bundle(cat)
    if bundle is None:
        return {
            "element_category": cat,
            "status": "MODEL_NOT_CONFIGURED",
            "reason": f"Stage 4C RF checkpoint for '{cat}' not found.",
            "experimental_only": True,
        }
    mask = generate_auto_mask(crop_bgr)
    feats = extract_12_morphological_features(mask)
    probs = bundle["model"].predict_proba(feats)[0]
    return {
        "element_category": cat,
        "status": "EXPERIMENTAL_PREDICTION_OK",
        "experimental_only": True,
        "advisory_note": "Experimental Stage 4C indicator only; not definitive proof of forgery.",
        "p_authentic": round(float(probs[0]), 4),
        "p_manipulated": round(float(probs[1]), 4),
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def evaluate_document_elements(
    img_bgr: np.ndarray | None,
    sig_regions: list[dict],
    logo_regions: list[dict],
    stamp_regions: list[dict],
) -> dict:
    """Run actual Stage 4C RF inference on localized element crops and distinguish localized vs evaluated counts."""
    available_cats = get_available_rf_categories()
    total_localized = len(sig_regions) + len(logo_regions) + len(stamp_regions)

    if not available_cats:
        return {
            "status": "MODEL_NOT_CONFIGURED",
            "model_stage": "STAGE_4C_ELEMENT_LEVEL_RF",
            "model_name": "Random Forest (Stage 4C — Element-Level Assessment)",
            "model_loading_status": "MODEL_NOT_CONFIGURED",
            "available_categories": [],
            "elements_localized": total_localized,
            "elements_evaluated": 0,
            "elements_unsupported": 0,
            "elements_inspected": 0,
            "element_assessments": [],
            "details": "Stage 4C Random Forest checkpoints are not configured.",
        }

    if img_bgr is None or total_localized == 0:
        return {
            "status": "LOADED_NO_ELEMENTS",
            "model_stage": "STAGE_4C_ELEMENT_LEVEL_RF",
            "model_name": "Random Forest (Stage 4C — Element-Level Assessment)",
            "model_loading_status": "LOADED",
            "available_categories": available_cats,
            "elements_localized": total_localized,
            "elements_evaluated": 0,
            "elements_unsupported": 0,
            "elements_inspected": 0,
            "element_assessments": [],
            "details": (
                f"Stage 4C RF loaded ({', '.join(available_cats)}), "
                "but no localized elements were available for element-level RF evaluation."
            ),
        }

    h, w = img_bgr.shape[:2]
    assessments: list[dict] = []
    evaluated_count = 0
    unsupported_count = 0

    def _run_group(regions: list[dict], default_cat: str) -> None:
        nonlocal evaluated_count, unsupported_count
        for reg in regions:
            box = reg.get("box") or reg.get("bbox_xyxy")
            if not box or len(box) != 4:
                continue
            x1, y1, x2, y2 = [int(v) for v in box]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if x2 - x1 < 8 or y2 - y1 < 8:
                continue
            crop = img_bgr[y1:y2, x1:x2]
            cat = default_cat
            if default_cat == "stamp" and "seal" in str(reg.get("label", "")).lower():
                cat = "seal_or_stamp"
            res = assess_element_crop(crop, cat)
            res["bbox_xyxy"] = [x1, y1, x2, y2]
            res["localization_confidence"] = reg.get("confidence")
            assessments.append(res)
            if res.get("status") == "EXPERIMENTAL_PREDICTION_OK":
                evaluated_count += 1
            elif res.get("status") == "UNSUPPORTED_CATEGORY":
                unsupported_count += 1

    _run_group(sig_regions, "signature")
    _run_group(logo_regions, "logo")
    _run_group(stamp_regions, "stamp")

    status = "EVALUATED" if evaluated_count > 0 else "LOADED_NO_ELIGIBLE_ELEMENTS"
    return {
        "status": status,
        "model_stage": "STAGE_4C_ELEMENT_LEVEL_RF",
        "model_name": "Random Forest (Stage 4C — Element-Level Assessment)",
        "model_loading_status": "LOADED",
        "available_categories": available_cats,
        "elements_localized": total_localized,
        "elements_evaluated": evaluated_count,
        "elements_unsupported": unsupported_count,
        "elements_inspected": evaluated_count,
        "element_assessments": assessments,
        "details": (
            f"Stage 4C RF evaluated {evaluated_count} of {total_localized} localized element(s) "
            f"({unsupported_count} unsupported/ambiguous)."
        ),
    }
