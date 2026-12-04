"""
OFPHIL Smart Document Annotation Validator.

Unified backend validator powering `POST /api/v1/annotations/validate-document`.
Validates every annotation in a document for Unicode, multiline, missing GT,
invalid geometry, overlaps/duplicates, semantic class mismatches, stale revision,
and optional PaddleOCR transcription alignment.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2

from app.core.paths import PROJECT_ROOT
from app.services import annotator_service as svc
from app.services import polygon_crop_utils as pcu
from app.services.multiline_line_split import (
    NON_RECOGNITION_BOX_TYPES,
    validate_single_line_transcription,
)

EN_DICT_PATH = PROJECT_ROOT / "tools" / "PaddleOCR" / "ppocr" / "utils" / "en_dict.txt"
_EN_DICT_CACHE: Optional[set] = None

SUPERSCRIPT_MAP = str.maketrans({
    "ᵗ": "t", "ʰ": "h", "ˢ": "s", "ⁿ": "n", "ᵈ": "d", "ʳ": "r",
    "ᵀ": "T", "ᴴ": "H", "‘": "'", "’": "'", "“": '"', "”": '"',
    "\u00A0": " ", "–": "-", "—": "-",
})
INVISIBLE_RE = re.compile(r"[\u200B-\u200F\uFEFF]")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")


def _get_en_dict() -> set:
    global _EN_DICT_CACHE
    if _EN_DICT_CACHE is None:
        if EN_DICT_PATH.exists():
            chars = set(EN_DICT_PATH.read_text(encoding="utf-8").splitlines())
            chars.add(" ")
            _EN_DICT_CACHE = chars
        else:
            _EN_DICT_CACHE = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,;:-/()'\"#&%$₱")
    return _EN_DICT_CACHE


def _safe_unicode_fix(raw: str, en_dict: set) -> Optional[str]:
    if not raw:
        return None
    s = INVISIBLE_RE.sub("", raw).translate(SUPERSCRIPT_MAP)
    s = MULTI_SPACE_RE.sub(" ", s).strip()
    if any(c not in en_dict for c in s):
        decomp = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
        if all(c in en_dict for c in decomp):
            s = decomp
    return s if s != raw else None


def _sim(a: str, b: str) -> float:
    na = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", a.lower())).strip()
    nb = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", b.lower())).strip()
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def validate_document_annotations(
    file_name: str,
    relative_path: str,
    boxes: List[Dict[str, Any]],
    expected_revision: Optional[str] = None,
    run_ocr: bool = False,
) -> Dict[str, Any]:
    """Validate every annotation in a document and return structured issues & summary counts."""
    en_dict = _get_en_dict()
    issues: List[Dict[str, Any]] = []

    # 1. Stale revision check
    current_rev = svc._compute_doc_revision(svc.DEFAULT_CSV, svc.DEFAULT_OCR_CSV, file_name)
    if expected_revision and expected_revision != current_rev:
        issues.append({
            "annotation_id": "DOCUMENT",
            "box_index": -1,
            "issue_type": "STALE_ANNOTATION_REVISION",
            "short_label": "Stale rev",
            "severity": "error",
            "current_value": expected_revision,
            "suggested_correction": current_rev,
            "evidence": "Document annotations were updated elsewhere; reload before saving.",
            "requires_verification": True,
            "auto_fixable": False,
        })

    # 2. Overlap & duplicate detection
    rects = []
    for b in boxes:
        poly = b.get("polygon_points")
        if isinstance(poly, list) and len(poly) == 4:
            rects.append(pcu.polygon_to_bbox(poly))
        else:
            rects.append((float(b.get("x", 0)), float(b.get("y", 0)), max(1.0, float(b.get("w", 1))), max(1.0, float(b.get("h", 1)))))

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            iou = pcu.box_iou(rects[i], rects[j])
            if iou >= 0.85:
                issues.append({
                    "annotation_id": str(boxes[j].get("annotation_id", f"box_{j+1}")),
                    "box_index": j,
                    "issue_type": "DUPLICATE_ANNOTATION",
                    "short_label": "Duplicate",
                    "severity": "error",
                    "current_value": str(boxes[j].get("label", "")),
                    "suggested_correction": "",
                    "evidence": f"Near-identical overlap (IoU={iou:.2f}) with annotation #{i+1}.",
                    "requires_verification": True,
                    "auto_fixable": False,
                })
            elif iou >= 0.35:
                bt_i = str(boxes[i].get("box_type", "FORM_SECTION")).upper()
                bt_j = str(boxes[j].get("box_type", "FORM_SECTION")).upper()
                # Ignore legitimate signature-over-printed-name overlap
                if (bt_i == "SIGNATURE") != (bt_j == "SIGNATURE"):
                    continue
                issues.append({
                    "annotation_id": str(boxes[j].get("annotation_id", f"box_{j+1}")),
                    "box_index": j,
                    "issue_type": "OVERLAPPING_TEXT",
                    "short_label": "Overlap",
                    "severity": "warning",
                    "current_value": str(boxes[j].get("label", "")),
                    "suggested_correction": "",
                    "evidence": f"Overlaps annotation #{i+1} (IoU={iou:.2f}).",
                    "requires_verification": True,
                    "auto_fixable": False,
                })

    # Optional image load for OCR validation
    img_bgr = None
    ocr_reader = None
    if run_ocr and relative_path:
        try:
            img_path = svc.safe_resolve_under(svc.DOC_DIR, relative_path)
            if img_path.exists():
                img_bgr = cv2.imread(str(img_path))
                ocr_reader = svc.get_ocr_reader()
        except Exception:
            img_bgr = None

    # 3. Per-annotation checks
    for idx, b in enumerate(boxes):
        ann_id = str(b.get("annotation_id", f"box_{idx+1}"))
        lbl = str(b.get("label", b.get("label_name", "")) or "").strip()
        bt = str(b.get("box_type", "FORM_SECTION") or "FORM_SECTION").strip().upper()
        txt = str(b.get("text", b.get("transcription_text", "")) or "")
        bx, by, bw, bh = rects[idx]

        # Invalid tiny geometry
        if bw < 6 or bh < 6:
            issues.append({
                "annotation_id": ann_id,
                "box_index": idx,
                "issue_type": "INVALID_GEOMETRY",
                "short_label": "Geometry",
                "severity": "error",
                "current_value": f"{int(bw)}x{int(bh)}",
                "suggested_correction": "",
                "evidence": "Bounding box is too small (<6px) to contain readable content.",
                "requires_verification": True,
                "auto_fixable": False,
            })

        # Semantic class vs box_type / content checks
        txt_low = txt.lower()
        if lbl == "signatory_title" and any(k in txt_low for k in ("hon.", "mr.", "ms.", "mrs.", "kgg.")):
            issues.append({
                "annotation_id": ann_id,
                "box_index": idx,
                "issue_type": "CLASS_MISMATCH",
                "short_label": "Wrong class",
                "severity": "warning",
                "current_value": lbl,
                "suggested_correction": "signatory_name",
                "evidence": f"Text '{txt[:40]}' contains personal honorific; likely signatory_name.",
                "requires_verification": True,
                "auto_fixable": False,
            })
        elif lbl == "signatory_name" and any(k in txt_low for k in ("punong barangay", "barangay captain", "barangay secretary", "barangay chairman")):
            issues.append({
                "annotation_id": ann_id,
                "box_index": idx,
                "issue_type": "CLASS_MISMATCH",
                "short_label": "Wrong class",
                "severity": "warning",
                "current_value": lbl,
                "suggested_correction": "signatory_title",
                "evidence": f"Text '{txt[:40]}' is an official title; likely signatory_title.",
                "requires_verification": True,
                "auto_fixable": False,
            })

        # Text-only recognition checks
        if bt not in NON_RECOGNITION_BOX_TYPES:
            if not txt.strip():
                issues.append({
                    "annotation_id": ann_id,
                    "box_index": idx,
                    "issue_type": "MISSING_TRANSCRIPTION",
                    "short_label": "Missing GT",
                    "severity": "error",
                    "current_value": "",
                    "suggested_correction": "",
                    "evidence": "Recognition box has empty ground-truth transcription.",
                    "requires_verification": True,
                    "auto_fixable": False,
                })
            else:
                # Multiline check
                v_ml = validate_single_line_transcription(txt, bt)
                if not v_ml["is_valid"]:
                    issues.append({
                        "annotation_id": ann_id,
                        "box_index": idx,
                        "issue_type": "MULTILINE_CROP",
                        "short_label": "Multiline",
                        "severity": "error",
                        "current_value": txt,
                        "suggested_correction": "",
                        "evidence": v_ml["reason"],
                        "requires_verification": True,
                        "auto_fixable": False,
                    })

                # Unicode & en_dict check (safe auto-fixable!)
                fixed_u = _safe_unicode_fix(txt, en_dict)
                if fixed_u is not None:
                    issues.append({
                        "annotation_id": ann_id,
                        "box_index": idx,
                        "issue_type": "UNSUPPORTED_UNICODE",
                        "short_label": "Unicode",
                        "severity": "warning",
                        "current_value": txt,
                        "suggested_correction": fixed_u,
                        "evidence": "Contains superscript, invisible Unicode, or non-en_dict characters.",
                        "requires_verification": False,
                        "auto_fixable": True,
                    })

                # Dedicated PaddleOCR Printed / Handwritten recognition check (no silent EasyOCR fallback)
                if run_ocr and img_bgr is not None:
                    from app.services.paddle_rec_router import recognize_crop

                    poly = b.get("polygon_points")
                    pts = poly if (isinstance(poly, list) and len(poly) == 4) else pcu.rect_to_polygon(bx, by, bw, bh, float(b.get("rotation_angle", 0.0) or 0.0))
                    crop = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
                    rec_out = recognize_crop(crop, box_type=bt)
                    pred_txt = rec_out.get("text", "")
                    conf = float(rec_out.get("confidence", 0.0))

                    rec_status = rec_out.get("status", "ok")
                    if rec_status in ("checkpoint_unavailable", "error"):
                        issues.append({
                            "annotation_id": ann_id,
                            "box_index": idx,
                            "issue_type": "OCR_FAILED",
                            "short_label": "OCR Failed",
                            "severity": "warning",
                            "current_value": txt,
                            "suggested_correction": "",
                            "evidence": f"OCR inference unavailable ({rec_out.get('route', 'unknown')}): {rec_out.get('error', '')[:80]}. Existing GT preserved.",
                            "requires_verification": False,
                            "auto_fixable": False,
                        })
                    elif pred_txt:
                        s = _sim(txt, pred_txt)
                        if s < 0.85:
                            issues.append({
                                "annotation_id": ann_id,
                                "box_index": idx,
                                "issue_type": "OCR_DISAGREEMENT",
                                "short_label": f"OCR Diff {int(s*100)}%",
                                "severity": "warning",
                                "current_value": txt,
                                "suggested_correction": pred_txt,
                                "evidence": f"OCR '{pred_txt}' vs GT '{txt}' (char_similarity={int(s*100)}%, conf={conf:.2f}; existing GT preserved).",
                                "requires_verification": True,
                                "auto_fixable": False,
                            })
                    else:
                        issues.append({
                            "annotation_id": ann_id,
                            "box_index": idx,
                            "issue_type": "OCR_NO_RESULT",
                            "short_label": "OCR No Result",
                            "severity": "warning",
                            "current_value": txt,
                            "suggested_correction": "",
                            "evidence": "OCR model returned no prediction; existing GT is present and preserved.",
                            "requires_verification": False,
                            "auto_fixable": False,
                        })

    # Per-box status summary
    box_status: Dict[int, str] = {}
    for iss in issues:
        bi = iss["box_index"]
        if bi < 0:
            continue
        if iss["severity"] == "error":
            box_status[bi] = "error"
        elif box_status.get(bi) != "error":
            box_status[bi] = "review"

    error_boxes = sum(1 for v in box_status.values() if v == "error")
    review_boxes = sum(1 for v in box_status.values() if v == "review")
    passed_boxes = max(0, len(boxes) - error_boxes - review_boxes)

    return {
        "status": "ok",
        "file_name": file_name,
        "revision": current_rev,
        "summary": {
            "total": len(boxes),
            "passed": passed_boxes,
            "review": review_boxes,
            "errors": error_boxes,
            "auto_fixable": sum(1 for i in issues if i["auto_fixable"]),
        },
        "issues": issues,
    }
