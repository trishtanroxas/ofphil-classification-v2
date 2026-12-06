"""Service layer for the OFPHIL Document Annotator V2.

Ports the Flask annotator_app.py business logic into FastAPI V2 while
preserving exact CSV schemas, ground-truth transcriptions, backups,
and visualization directory structure.
"""

import json
import logging
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import pandas as pd
from fastapi import HTTPException

from app.core.paths import PROJECT_ROOT

logger = logging.getLogger(__name__)

DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
CAPTURE_DIR = DOC_DIR / "capture"
GROUND_TRUTH_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DEFAULT_CSV = GROUND_TRUTH_DIR / "text_detection_annotations.csv"
DEFAULT_OCR_CSV = GROUND_TRUTH_DIR / "ocr_transcription_annotations.csv"
DEFAULT_IMAGE_METADATA_CSV = GROUND_TRUTH_DIR / "image_quality_authenticity_annotations.csv"
DEFAULT_VIS_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "bounding_box_visualizations"
BACKUP_DIR = GROUND_TRUTH_DIR / "backups"
LABELS_CONFIG = PROJECT_ROOT / "data" / "interim" / "document_processing" / "annotation_label_classes.json"
BOX_TYPES_CONFIG = PROJECT_ROOT / "data" / "interim" / "document_processing" / "annotation_box_types.json"

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

IMAGE_METADATA_COLUMNS = [
    "image_filename",
    "image_path",
    "document_type",
    "image_quality_label",
    "authenticity_label",
    "verification_status",
    "annotator",
    "annotation_timestamp",
    "notes",
]

VALID_IMAGE_QUALITY_LABELS = ("CLEAR", "BLURRED", "LOW_RESOLUTION")
VALID_AUTHENTICITY_LABELS = (
    "AUTHENTIC",
    "COUNTERFEIT",
    "SYNTHETIC_AUTHENTIC",
    "SYNTHETIC_MANIPULATED",
    "UNVERIFIED",
    "NEEDS_VERIFICATION",
)
VALID_VERIFICATION_STATUSES = ("VERIFIED", "UNVERIFIED", "NEEDS_VERIFICATION", "PENDING")
VERIFIED_ONLY_AUTHENTICITY_LABELS = ("AUTHENTIC", "COUNTERFEIT")

VALID_BOX_TYPES = {
    "FORM_SECTION",
    "HANDWRITTEN_ENTRY",
    "CHECKMARK_OR_CHECKBOX",
    "SIGNATURE",
    "SEAL",
    "STAMP",
    "LOGO",
    "STAMP_OR_SEAL",
    "THUMBMARK",
    "TABLE_CELL",
}

DEFAULT_BOX_TYPES = [
    {"id": "FORM_SECTION", "label": "📋 Printed Form Section / Text"},
    {"id": "HANDWRITTEN_ENTRY", "label": "✍️ Handwritten Entry"},
    {"id": "SIGNATURE", "label": "✒️ Signature"},
    {"id": "SEAL", "label": "🔘 Official Seal"},
    {"id": "STAMP", "label": "🪧 Official Stamp"},
    {"id": "LOGO", "label": "🖼️ Logo"},
    {"id": "TABLE_CELL", "label": "📊 Table Cell"},
    {"id": "CHECKMARK_OR_CHECKBOX", "label": "☑️ Checkmark / Checkbox"},
    {"id": "THUMBMARK", "label": "👍 Thumbmark"},
]

DEFAULT_LABELS = [
    "msws_no", "clinic_no", "referred_by", "surname", "first_name", "middle_name",
    "middle_initial", "sex", "marital_status", "address", "place_of_birth",
    "nationality", "date_of_birth", "age", "contact_no", "religion",
    "educational_attainment", "source_of_income", "occupation", "philhealth_membership",
    "housing_condition", "water_source", "total_family_income", "per_capita_income",
    "total_amount_billed", "amount_granted", "account_number", "diagnosis",
    "findings_or_diagnosis", "procedure", "laterality", "admission_date",
    "discharge_date", "hospital_name", "doctor_signature", "barangay_seal",
    "hospital_stamp", "prescription_date", "patient_name", "medication_name",
    "dosage_instructions", "doctor_name", "license_no", "ptr_no",
    "issuing_authority", "purpose", "date_issue", "barangay_signature",
    "document_number", "document_title", "signatory_sign", "signatory_name",
    "designation", "evaluator_signature", "recipient", "remarks",
    "sector_verification", "thumbmark", "family_member_name", "relationship",
    "charity_classification",
]

PALETTE_BGR = [
    (255, 229, 0),   # Cyan
    (11, 158, 245),  # Amber
    (129, 185, 16),  # Emerald
    (153, 72, 236),  # Pink
    (246, 92, 139),  # Violet
    (212, 182, 6),   # Teal
    (72, 29, 225),   # Rose
    (22, 204, 132),  # Lime
    (246, 130, 59),  # Blue
]


def safe_resolve_under(base_dir: Path, raw_path: str) -> Path:
    """Resolve a relative or project-relative path safely within base_dir."""
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        if (PROJECT_ROOT / candidate).exists():
            candidate = PROJECT_ROOT / candidate
        else:
            candidate = base_dir / candidate
    resolved = candidate.resolve()
    base_resolved = base_dir.resolve()
    if resolved != base_resolved and base_resolved not in resolved.parents:
        raise HTTPException(status_code=403, detail="Access denied: path outside authorized directory.")
    return resolved


def load_json_list(path: Path, default: List[Any]) -> List[Any]:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass
    return default


def save_json_list(path: Path, data: List[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_image_dimensions(img_path: Path) -> Tuple[int, int]:
    try:
        from PIL import Image
        with Image.open(img_path) as img:
            return int(img.width), int(img.height)
    except Exception:
        pass
    try:
        im = cv2.imread(str(img_path))
        if im is not None:
            return int(im.shape[1]), int(im.shape[0])
    except Exception:
        pass
    return 0, 0


def _infer_doc_category(rel_path: str) -> str:
    low = rel_path.lower()
    for cat in (
        "case_study", "clinical_abstract", "expense_receipt", "hospital_bill",
        "medical_certificate", "prescription", "treatment_plan",
        "certificate_of_indigency", "electricity_bill", "government_id", "water_bill",
    ):
        if cat in low:
            return cat
    return "assessment"


def _infer_box_type(raw_type: str, label_name: str, trans_text: str) -> str:
    rt = raw_type.strip()
    if rt and rt in VALID_BOX_TYPES:
        return rt
    b_lbl = label_name.strip().lower()
    b_trans = trans_text.strip().lower()
    if b_lbl.startswith("family_member"):
        return "TABLE_CELL"
    if "[signature]" in b_trans or ("sign" in b_lbl and "name" not in b_lbl and "title" not in b_lbl):
        return "SIGNATURE"
    if "[seal]" in b_trans or "[stamp]" in b_trans or "seal" in b_lbl or "stamp" in b_lbl:
        return "STAMP_OR_SEAL"
    if "[✓]" in trans_text or "[ ]" in trans_text or trans_text.strip() == "✓" or "check" in b_lbl:
        return "CHECKMARK_OR_CHECKBOX"
    return "FORM_SECTION"


from contextlib import contextmanager


@contextmanager
def _csv_file_lock(target_csv: Path, timeout_sec: float = 10.0):
    """Cross-process file lock (msvcrt on Windows, fcntl on POSIX) around CSV read-modify-write."""
    import os
    lock_path = target_csv.parent / f".{target_csv.name}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    f = open(lock_path, "a+b")
    acquired = False
    deadline = time.time() + timeout_sec
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except OSError:
                if time.time() >= deadline:
                    raise HTTPException(status_code=503, detail=f"CSV lock timeout for {target_csv.name}; retry shortly.")
                time.sleep(0.05)
        yield
    finally:
        if acquired:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        f.close()


def _atomic_write_csv(df: pd.DataFrame, target_csv: Path) -> None:
    """Write DataFrame atomically via temp file + os.replace to prevent concurrent truncation."""
    import os
    tmp_path = target_csv.parent / f".{target_csv.name}.tmp.{os.getpid()}.{int(time.time() * 1000)}"
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, target_csv)


def _create_backup(csv_path: Path) -> Optional[Path]:
    """Create a timestamped backup of an existing CSV before modifying it."""
    if not csv_path.exists() or csv_path.stat().st_size == 0:
        return None
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = BACKUP_DIR / f"{csv_path.stem}_{ts}{csv_path.suffix}"
        shutil.copy2(csv_path, backup_path)
        return backup_path
    except Exception:
        return None


def get_annotated_file_stats(target_csv: Optional[Path] = None) -> Dict[str, int]:
    csv_path = target_csv or DEFAULT_CSV
    stats: Dict[str, int] = {}
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path)
            col = "file_name" if "file_name" in df.columns else ("image_name" if "image_name" in df.columns else None)
            if col:
                for fname, cnt in df[col].value_counts().items():
                    stats[str(fname)] = int(cnt)
        except Exception:
            pass
    return stats


def list_categories() -> List[str]:
    """Scan DOC_DIR dynamically and return all existing category and subcategory folders.
    Supports arbitrarily deep sub-folders such as:
    authentic/government_id/license, authentic/government_id/passport, etc.
    """
    scan_root = DOC_DIR
    categories = set()
    if scan_root.exists():
        for p in scan_root.rglob("*"):
            if p.is_dir():
                try:
                    rel = p.relative_to(scan_root)
                    parts = rel.parts
                    if len(parts) >= 2:
                        # Full relative subfolder path (e.g. authentic/government_id/license)
                        categories.add("/".join(parts).replace("\\", "/"))
                    elif len(parts) == 1 and not any(p.iterdir()):
                        categories.add(parts[0])
                except Exception:
                    pass
    return sorted(list(categories))


def upload_image(file_bytes: bytes, filename: str, category: str) -> Dict[str, Any]:
    """Save an uploaded image into DOC_DIR under the designated category or sub-category."""
    clean_filename = Path(filename).name
    ext = Path(clean_filename).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(ALLOWED_IMAGE_EXTS)}",
        )

    cat_clean = category.strip().replace("\\", "/").strip("/")
    if not cat_clean or cat_clean.lower() == "all":
        cat_clean = "authentic/certificate_of_indigency"

    target_dir = DOC_DIR / Path(cat_clean)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / clean_filename

    target_path.write_bytes(file_bytes)

    rel_project = str(target_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
    return {
        "status": "ok",
        "file_name": clean_filename,
        "relative_path": rel_project,
        "category": cat_clean,
        "message": f"Successfully uploaded '{clean_filename}' to '{cat_clean}'.",
    }


def list_images(category: Optional[str] = None) -> Dict[str, Any]:
    scan_root = DOC_DIR
    stats = get_annotated_file_stats()
    meta_map = load_image_metadata_map()
    images: List[Dict[str, Any]] = []
    discovered_categories = list_categories()

    if scan_root.exists():
        for p in sorted(scan_root.rglob("*")):
            if p.is_file() and p.suffix.lower() in ALLOWED_IMAGE_EXTS:
                rel = p.relative_to(DOC_DIR) if DOC_DIR in p.parents else p.relative_to(scan_root)
                parts = rel.parts
                # Exact parent relative directory becomes the category
                if len(parts) > 1:
                    cat = "/".join(parts[:-1]).replace("\\", "/")
                else:
                    cat = "general"

                # Also track any category that has files
                if cat not in discovered_categories:
                    discovered_categories.append(cat)
                    discovered_categories.sort()

                # Filter matching: matches exact category or any subcategory
                # e.g., if category='authentic/government_id', also match 'authentic/government_id/license'
                if category and category.lower() != "all":
                    req_cat = category.lower().strip("/")
                    cat_lower = cat.lower()
                    if cat_lower != req_cat and not cat_lower.startswith(f"{req_cat}/"):
                        continue

                fname = p.name
                rel_proj = str(p.relative_to(PROJECT_ROOT)).replace("\\", "/")
                box_count = stats.get(fname, 0)
                meta = meta_map.get(rel_proj) or meta_map.get(fname) or {}
                images.append({
                    "file_name": fname,
                    "relative_path": rel_proj,
                    "category": cat,
                    "mode": parts[0] if len(parts) > 1 else "authentic",
                    "is_annotated": box_count > 0,
                    "box_count": box_count,
                    "image_quality_label": str(meta.get("image_quality_label", "") or ""),
                    "authenticity_label": str(meta.get("authenticity_label", "") or ""),
                    "verification_status": str(meta.get("verification_status", "") or ""),
                })

    return {
        "images": images,
        "total": len(images),
        "categories": discovered_categories,
    }

    return {
        "images": images,
        "total": len(images),
        "categories": discovered_categories,
    }


def _compute_doc_revision(target_csv: Path, target_ocr_csv: Path, file_name: str) -> str:
    """Compute a deterministic SHA-256 revision token for a document's current DET + OCR rows."""
    import hashlib
    h = hashlib.sha256()
    for path in (target_csv, target_ocr_csv):
        if path.exists() and path.stat().st_size > 0:
            try:
                df = pd.read_csv(path).fillna("")
                col = "file_name" if "file_name" in df.columns else ("image_name" if "image_name" in df.columns else None)
                if col:
                    sub = df[df[col].astype(str) == file_name]
                    h.update(sub.to_csv(index=False).encode("utf-8", errors="ignore"))
            except Exception:
                pass
    return h.hexdigest()[:16]


def get_boxes(file_name: str, csv_path: Optional[Path] = None, ocr_csv_path: Optional[Path] = None) -> Dict[str, Any]:
    target_csv = csv_path or DEFAULT_CSV
    target_ocr_csv = ocr_csv_path or DEFAULT_OCR_CSV
    raw_boxes: List[Dict[str, Any]] = []

    if target_csv.exists():
        try:
            df = pd.read_csv(target_csv).fillna("")
            col = "file_name" if "file_name" in df.columns else ("image_name" if "image_name" in df.columns else None)
            if col:
                sub = df[df[col].astype(str) == file_name]
                raw_boxes = sub.to_dict(orient="records")
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to parse detection CSV: {exc}")

    # Merge existing transcriptions from OCR CSV
    if target_ocr_csv.exists() and raw_boxes:
        try:
            ocr_df = pd.read_csv(target_ocr_csv).fillna("")
            if "file_name" in ocr_df.columns:
                file_ocr = ocr_df[ocr_df["file_name"].astype(str) == file_name]
                ocr_map: Dict[Any, str] = {}
                notes_map: Dict[Any, str] = {}
                for _, row in file_ocr.iterrows():
                    bid = row.get("box_id", "")
                    text = str(row.get("ground_truth_transcription") or row.get("ocr_predicted_text") or "")
                    if text == "nan":
                        text = ""
                    note = str(row.get("transcription_quality_notes") or "")
                    if note == "nan":
                        note = ""
                    if bid != "" and str(bid) != "nan":
                        try:
                            clean_bid = int(float(bid))
                            for k in (clean_bid, str(clean_bid), f"{clean_bid}.0"):
                                ocr_map[k] = text
                                notes_map[k] = note
                        except Exception:
                            ocr_map[str(bid)] = text
                            notes_map[str(bid)] = note
                    ann_id = str(row.get("transcription_id") or row.get("annotation_id") or "")
                    if ann_id and ann_id != "nan":
                        ocr_map[ann_id] = text
                        notes_map[ann_id] = note

                for idx, b in enumerate(raw_boxes, start=1):
                    raw_bid = b.get("box_id", idx)
                    ann_id = str(b.get("annotation_id", ""))
                    try:
                        clean_bid = int(float(raw_bid))
                    except Exception:
                        clean_bid = idx
                    for k in (clean_bid, str(clean_bid), f"{clean_bid}.0", str(raw_bid), ann_id):
                        if k in ocr_map:
                            b["transcription_text"] = ocr_map[k]
                            b["transcription_quality_notes"] = notes_map.get(k, "")
                            break
        except Exception:
            pass

    # Normalize to V2 frontend format while preserving Flask fields
    boxes: List[Dict[str, Any]] = []
    for b in raw_boxes:
        x = int(float(b.get("bbox_x", b.get("x_min", b.get("x", 0))) or 0))
        y = int(float(b.get("bbox_y", b.get("y_min", b.get("y", 0))) or 0))
        w = int(float(b.get("bbox_width", b.get("width", b.get("w", 0))) or 0))
        h = int(float(b.get("bbox_height", b.get("height", b.get("h", 0))) or 0))
        lbl = str(b.get("label_name", b.get("label", "unlabeled")) or "unlabeled")
        btype = str(b.get("box_type", "FORM_SECTION") or "FORM_SECTION")
        txt = str(b.get("transcription_text", b.get("ocr_text", "")) or "")
        notes = str(b.get("transcription_quality_notes", "") or "")
        raw_poly = b.get("polygon_points", "")
        poly_pts: Optional[List[List[float]]] = None
        if isinstance(raw_poly, list) and len(raw_poly) >= 4:
            poly_pts = raw_poly
        elif isinstance(raw_poly, str) and raw_poly.strip().startswith("["):
            try:
                parsed = json.loads(raw_poly)
                if isinstance(parsed, list) and len(parsed) >= 4:
                    poly_pts = parsed
            except Exception:
                poly_pts = None
        try:
            rot_angle = float(b.get("rotation_angle", 0.0) or 0.0)
        except Exception:
            rot_angle = 0.0
        geom_type = str(b.get("geometry_type", "") or "").strip().lower()
        if not geom_type:
            geom_type = "polygon" if poly_pts else ("rotated" if abs(rot_angle) > 1e-3 else "rect")

        box_out: Dict[str, Any] = {
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "label": lbl,
            "box_type": btype,
            "text": txt,
            "notes": notes,
            "annotation_id": str(b.get("annotation_id", "")),
            "box_id": b.get("box_id", ""),
            "image_width": int(float(b.get("image_width", 0) or 0)),
            "image_height": int(float(b.get("image_height", 0) or 0)),
            "geometry_type": geom_type,
            "rotation_angle": rot_angle,
        }
        if poly_pts:
            box_out["polygon_points"] = poly_pts
        boxes.append(box_out)

    rev = _compute_doc_revision(target_csv, target_ocr_csv, file_name)
    return {"file_name": file_name, "boxes": boxes, "revision": rev}


def _render_visualization(img_path: Path, rel_path: str, file_name: str, boxes: List[Dict[str, Any]], vis_dir: Path) -> Optional[Path]:
    if not img_path.exists() or not boxes:
        return None
    img = cv2.imread(str(img_path))
    if img is None:
        return None

    for b in boxes:
        x = int(b.get("x", b.get("bbox_x", 0)))
        y = int(b.get("y", b.get("bbox_y", 0)))
        bw = int(b.get("w", b.get("bbox_width", 0)))
        bh = int(b.get("h", b.get("bbox_height", 0)))
        lbl = str(b.get("label", b.get("label_name", "")))
        ch = abs(sum(ord(c) for c in lbl)) % len(PALETTE_BGR)
        color = PALETTE_BGR[ch]
        cv2.rectangle(img, (x, y), (x + bw, y + bh), color, 3)

        font_scale = 0.55
        thickness = 1
        (tw, th), baseline = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
        badge_h = th + baseline + 8
        badge_w = tw + 10
        badge_y1 = max(0, y - badge_h)
        badge_y2 = y
        cv2.rectangle(img, (x, badge_y1), (x + badge_w, badge_y2), color, -1)
        cv2.putText(img, lbl, (x + 5, badge_y2 - baseline - 2), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness, cv2.LINE_AA)

    doc_category = _infer_doc_category(rel_path)
    try:
        p_parts = list(Path(rel_path).parts)
        if "supporting_docu" in p_parts:
            idx = p_parts.index("supporting_docu")
            sub_parts = p_parts[idx + 1:-1]
        elif "supporting document" in p_parts:
            idx = p_parts.index("supporting document")
            sub_parts = p_parts[idx + 1:-1]
        else:
            sub_parts = [p_parts[-3], p_parts[-2]] if len(p_parts) >= 3 else [doc_category]
        out_dir = vis_dir / (Path(*sub_parts) if sub_parts else Path(doc_category))
    except Exception:
        out_dir = vis_dir

    out_dir.mkdir(parents=True, exist_ok=True)
    vis_out = out_dir / f"{Path(file_name).stem}_annotated.jpg"
    cv2.imwrite(str(vis_out), img)
    return vis_out


def save_boxes(
    file_name: str,
    rel_path: str,
    boxes: List[Dict[str, Any]],
    export_csv: bool = True,
    export_ocr: bool = True,
    export_img: bool = True,
    csv_path: Optional[Path] = None,
    ocr_csv_path: Optional[Path] = None,
    vis_dir: Optional[Path] = None,
    expected_revision: Optional[str] = None,
) -> Dict[str, Any]:
    target_csv = csv_path or DEFAULT_CSV
    target_ocr_csv = ocr_csv_path or DEFAULT_OCR_CSV
    target_vis_dir = vis_dir or DEFAULT_VIS_DIR

    # Optimistic concurrency guard: reject stale frontend saves
    if expected_revision:
        current_rev = _compute_doc_revision(target_csv, target_ocr_csv, file_name)
        if current_rev != expected_revision:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Stale revision conflict for '{file_name}' "
                    f"(expected={expected_revision}, current={current_rev}). "
                    "Reload the document to avoid overwriting newer backend corrections."
                ),
            )

    doc_category = _infer_doc_category(rel_path)
    stem = Path(file_name).stem

    img_w, img_h = 0, 0
    resolved_img: Optional[Path] = None
    if rel_path:
        try:
            resolved_img = safe_resolve_under(DOC_DIR, rel_path)
            img_w, img_h = get_image_dimensions(resolved_img)
        except HTTPException:
            resolved_img = None

    warnings: List[str] = []

    # 0. TRANSCRIPTION VALIDATION GUARD (prevent multiline transcriptions in single-line CTC OCR export)
    if export_ocr and boxes:
        from app.services.multiline_line_split import validate_single_line_transcription

        invalid_entries: List[str] = []
        for idx, b in enumerate(boxes, start=1):
            lbl = str(b.get("label", b.get("label_name", "unlabeled")) or "unlabeled")
            trans_raw = str(b.get("text", b.get("transcription_text", "")) or "")
            raw_type = str(b.get("box_type", "") or "")
            b_type = _infer_box_type(raw_type, lbl, trans_raw)
            v = validate_single_line_transcription(trans_raw, b_type)
            if not v["is_valid"]:
                invalid_entries.append(f"#{idx} ({lbl}): {v['reason']}")
        if invalid_entries:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Export blocked: multiline transcription detected in single-line recognition annotation(s). "
                    "Use Auto Split Lines (Alt+S) before exporting. Issues: " + " | ".join(invalid_entries)
                ),
            )

    # 1. SAVE DETECTION CSV
    if export_csv:
        target_csv.parent.mkdir(parents=True, exist_ok=True)
        with _csv_file_lock(target_csv):
            _create_backup(target_csv)
            if target_csv.exists() and target_csv.stat().st_size > 0:
                try:
                    df = pd.read_csv(target_csv)
                    if "file_name" in df.columns:
                        df = df[df["file_name"].astype(str) != file_name]
                    elif "image_name" in df.columns:
                        df = df[df["image_name"].astype(str) != file_name]
                except Exception as exc:
                    raise HTTPException(status_code=500, detail=f"Failed to read existing detection CSV: {exc}")
            else:
                df = pd.DataFrame()

            if boxes:
                formatted_records = []
                for idx, b in enumerate(boxes, start=1):
                    lbl = str(b.get("label", b.get("label_name", "unlabeled")) or "unlabeled")
                    trans = str(b.get("text", b.get("transcription_text", "")) or "")
                    raw_type = str(b.get("box_type", "") or "")
                    b_type = _infer_box_type(raw_type, lbl, trans)
                    bw_val = int(b.get("image_width") or img_w or 0)
                    bh_val = int(b.get("image_height") or img_h or 0)
                    raw_poly = b.get("polygon_points")
                    poly_json = ""
                    if isinstance(raw_poly, list) and len(raw_poly) >= 4:
                        poly_json = json.dumps(raw_poly)
                    elif isinstance(raw_poly, str) and raw_poly.strip().startswith("["):
                        poly_json = raw_poly.strip()
                    try:
                        rot_angle = float(b.get("rotation_angle", 0.0) or 0.0)
                    except Exception:
                        rot_angle = 0.0
                    geom_type = str(b.get("geometry_type", "") or "").strip().lower()
                    if not geom_type:
                        geom_type = "polygon" if poly_json else ("rotated" if abs(rot_angle) > 1e-3 else "rect")

                    formatted_records.append({
                        "annotation_id": f"DET_{stem}_{idx:02d}",
                        "file_name": file_name,
                        "relative_path": rel_path,
                        "document_category": doc_category,
                        "box_id": idx,
                        "bbox_x": int(b.get("x", b.get("bbox_x", 0))),
                        "bbox_y": int(b.get("y", b.get("bbox_y", 0))),
                        "bbox_width": int(b.get("w", b.get("bbox_width", 0))),
                        "bbox_height": int(b.get("h", b.get("bbox_height", 0))),
                        "box_type": b_type,
                        "confidence_score": "",
                        "annotation_status": "VERIFIED",
                        "label_name": lbl,
                        "image_name": file_name,
                        "image_width": bw_val,
                        "image_height": bh_val,
                        "geometry_type": geom_type,
                        "rotation_angle": rot_angle,
                        "polygon_points": poly_json,
                    })
                df = pd.concat([df, pd.DataFrame(formatted_records)], ignore_index=True)

            try:
                _atomic_write_csv(df, target_csv)
            except PermissionError:
                fallback_csv = target_csv.parent / f"{target_csv.stem}_saved_{int(time.time())}.csv"
                df.to_csv(fallback_csv, index=False)
                return {
                    "status": "warning",
                    "message": f"Detection CSV is locked by Excel! Saved to backup: {fallback_csv.name}. Please close Excel.",
                    "saved_path": str(fallback_csv),
                    "saved_boxes": len(boxes),
                    "visualization_saved": False,
                }
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"Detection CSV Save Error: {exc}")

    # 2. SAVE OCR TRANSCRIPTION CSV
    if export_ocr:
        target_ocr_csv.parent.mkdir(parents=True, exist_ok=True)
        _create_backup(target_ocr_csv)
        if target_ocr_csv.exists() and target_ocr_csv.stat().st_size > 0:
            try:
                ocr_df = pd.read_csv(target_ocr_csv)
                if "file_name" in ocr_df.columns:
                    ocr_df = ocr_df[ocr_df["file_name"].astype(str) != file_name]
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"Failed to read existing OCR CSV: {exc}")
        else:
            ocr_df = pd.DataFrame()

        if boxes:
            ocr_records = []
            for idx, b in enumerate(boxes, start=1):
                lbl = str(b.get("label", b.get("label_name", "unlabeled")) or "unlabeled")
                trans_text = str(b.get("text", b.get("transcription_text", "")) or "").strip()
                raw_type = str(b.get("box_type", "") or "")
                b_type = _infer_box_type(raw_type, lbl, trans_text)
                modality = "handwritten" if b_type in ("HANDWRITTEN_ENTRY", "SIGNATURE") else "printed"
                q_note = str(b.get("notes", b.get("transcription_quality_notes", "")) or "").strip()
                if not q_note:
                    q_note = "Manual human ground truth"

                ocr_records.append({
                    "transcription_id": f"TRN_{stem}_{idx:02d}",
                    "file_name": file_name,
                    "relative_path": rel_path,
                    "document_category": doc_category,
                    "text_modality": modality,
                    "ocr_predicted_text": "",
                    "ground_truth_transcription": trans_text,
                    "character_error_rate_cer": "",
                    "word_error_rate_wer": "",
                    "is_fully_transcribed": (trans_text != ""),
                    "transcription_quality_notes": q_note,
                    "box_id": idx,
                    "label_name": lbl,
                    "box_type": b_type,
                    "ocr_model_confidence": "",
                    "is_ground_truth_verified": True,
                    "annotation_status": "completed" if trans_text else "pending",
                    "transcription_confidence": "",
                })
            ocr_df = pd.concat([ocr_df, pd.DataFrame(ocr_records)], ignore_index=True)

        try:
            _atomic_write_csv(ocr_df, target_ocr_csv)
        except PermissionError:
            fallback_ocr = target_ocr_csv.parent / f"{target_ocr_csv.stem}_saved_{int(time.time())}.csv"
            ocr_df.to_csv(fallback_ocr, index=False)
            return {
                "status": "warning",
                "message": f"OCR CSV is locked by Excel! Saved to backup: {fallback_ocr.name}. Please close Excel.",
                "saved_path": str(fallback_ocr),
                "saved_boxes": len(boxes),
                "visualization_saved": False,
            }
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"OCR CSV Save Error: {exc}")

    # 3. RENDER VISUALIZATION JPG
    vis_saved = False
    vis_path_str = ""
    if export_img and resolved_img is not None and boxes:
        try:
            vis_out = _render_visualization(resolved_img, rel_path, file_name, boxes, target_vis_dir)
            if vis_out is not None:
                vis_saved = True
                vis_path_str = str(vis_out)
        except Exception as exc:
            warnings.append(f"Visualization render failed: {exc}")

    new_rev = _compute_doc_revision(target_csv, target_ocr_csv, file_name)
    return {
        "status": "ok",
        "saved_boxes": len(boxes),
        "saved_count": len(boxes),
        "revision": new_rev,
        "visualization_saved": vis_saved,
        "visualization_path": vis_path_str,
        "warnings": warnings,
    }


def ai_detect_boxes(rel_path: str, active_label: str = "auto_detected") -> Dict[str, Any]:
    """Dual-kernel OpenCV adaptive thresholding & morphological detection."""
    img_path = safe_resolve_under(DOC_DIR, rel_path)
    img = cv2.imread(str(img_path))
    if img is None:
        raise HTTPException(status_code=404, detail="Unable to load image.")

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    adapt_gauss = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 6)
    adapt_mean = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 10)
    thresh = cv2.bitwise_or(adapt_gauss, adapt_mean)

    k_print = cv2.getStructuringElement(cv2.MORPH_RECT, (20, 3))
    morph_print = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, k_print)

    k_hand = cv2.getStructuringElement(cv2.MORPH_RECT, (8, 4))
    morph_hand = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, k_hand)

    combined_morph = cv2.bitwise_or(morph_print, morph_hand)
    contours, _ = cv2.findContours(combined_morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    ai_boxes: List[Dict[str, Any]] = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw > 30 and 10 < bh < 140 and bw < (w * 0.95):
            ai_boxes.append({
                "x": int(x),
                "y": int(y),
                "w": int(bw),
                "h": int(bh),
                "label": active_label,
                "box_type": "FORM_SECTION",
                "text": "",
                "notes": "",
                "image_width": int(w),
                "image_height": int(h),
            })

    ai_boxes.sort(key=lambda b: (b["y"] // 25, b["x"]))
    return {"status": "ok", "boxes": ai_boxes[:45]}


# Global lazy-loaded OCR reader for fast crop text extraction
_OCR_READER = None
_OCR_BACKEND: Optional[str] = None


def get_ocr_reader():
    global _OCR_READER, _OCR_BACKEND
    if _OCR_READER is None:
        try:
            from paddleocr import PaddleOCR  # type: ignore[import-not-found]
            _OCR_READER = PaddleOCR(lang="en")
            _OCR_BACKEND = "paddleocr"
        except Exception as paddle_exc:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _OCR_READER = RapidOCR()
                _OCR_BACKEND = "rapidocr"
            except Exception as rapid_exc:
                try:
                    import easyocr  # type: ignore[import-not-found]
                    _OCR_READER = easyocr.Reader(["en"], gpu=False, verbose=False)
                    _OCR_BACKEND = "easyocr"
                except Exception as easy_exc:
                    logger.warning(f"OCR reader init failed (paddleocr: {paddle_exc}; rapidocr: {rapid_exc}; easyocr: {easy_exc})")
                    return None
    return _OCR_READER


def _run_easyocr_on_crop(reader, img_crop) -> Tuple[str, float, int]:
    """Run EasyOCR on a single orientation crop and return (text, avg_conf, line_count) in spatial reading order."""
    from app.services.ocr_reading_order import sort_ocr_detections_reading_order

    ch, cw = img_crop.shape[:2]
    work = img_crop
    if ch < 32:
        scale = 32.0 / max(1, ch)
        work = cv2.resize(work, (max(1, int(cw * scale)), 32), interpolation=cv2.INTER_CUBIC)
    results = reader.readtext(work)
    combined, avg_conf, line_count, _ = sort_ocr_detections_reading_order(results)
    return combined, avg_conf, line_count


def ocr_extract_box(rel_path: str, x: float, y: float, w: float, h: float) -> Dict[str, Any]:
    """Crops the specified ROI from the image and runs orientation-aware OCR (0°, 90° CW, 270° CCW)."""
    img_path = safe_resolve_under(DOC_DIR, rel_path)
    img = cv2.imread(str(img_path))
    if img is None:
        raise HTTPException(status_code=404, detail="Unable to load image for OCR extraction.")

    img_h, img_w = img.shape[:2]
    pad = 4
    x1 = max(0, int(round(x)) - pad)
    y1 = max(0, int(round(y)) - pad)
    x2 = min(img_w, int(round(x + w)) + pad)
    y2 = min(img_h, int(round(y + h)) + pad)

    if x2 <= x1 or y2 <= y1 or (x2 - x1) < 4 or (y2 - y1) < 4:
        return {"status": "ok", "text": "", "confidence": 0.0}

    crop = img[y1:y2, x1:x2]
    reader = get_ocr_reader()
    if reader is None:
        return {"status": "warning", "text": "", "confidence": 0.0, "message": "OCR reader unavailable."}

    try:
        crop_h, crop_w = crop.shape[:2]
        is_vertical = crop_h > int(crop_w * 1.25)
        line_count = 0
        best_orient = "0"

        if _OCR_BACKEND == "rapidocr":
            # RapidOCR path: add border padding, fallback to rec-only for narrow crops
            padded = cv2.copyMakeBorder(crop, 10, 10, 10, 10, cv2.BORDER_REPLICATE)
            results, _ = reader(padded)
            texts: List[str] = []
            confs: List[float] = []
            if results:
                for item in results:
                    t = str(item[1]).strip()
                    if t:
                        texts.append(t)
                        confs.append(float(item[2]))
            else:
                rec_results, _ = reader(crop, use_det=False, use_cls=False, use_rec=True)
                if rec_results:
                    for item in rec_results:
                        t = str(item[0]).strip()
                        if t:
                            texts.append(t)
                            confs.append(float(item[1]))
            combined_text = " ".join(texts)
            avg_conf = float(sum(confs) / len(confs)) if confs else 0.0
            line_count = len(texts)
        else:
            # EasyOCR path: orientation-aware (0°, 90° CW, 90° CCW)
            candidates = []
            if is_vertical:
                # Vertical / sideways text: test 90° CW (reading upward) and 90° CCW (reading downward) first, plus 0°
                orientations = [
                    ("90_cw", cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)),
                    ("90_ccw", cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE)),
                    ("0", crop),
                ]
            else:
                orientations = [("0", crop)]

            for orient_name, orient_img in orientations:
                txt, conf, n_lines = _run_easyocr_on_crop(reader, orient_img)
                score = conf * (1.0 + min(len(txt), 40) / 40.0) if txt else 0.0
                candidates.append((score, txt, conf, n_lines, orient_name))

            # Fallback: if horizontal crop produced weak/empty text, also check rotated orientations
            best = max(candidates, key=lambda c: c[0])
            if not is_vertical and (not best[1] or best[2] < 0.45):
                for orient_name, orient_img in [
                    ("90_cw", cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)),
                    ("90_ccw", cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE)),
                ]:
                    txt, conf, n_lines = _run_easyocr_on_crop(reader, orient_img)
                    score = conf * (1.0 + min(len(txt), 40) / 40.0) if txt else 0.0
                    candidates.append((score, txt, conf, n_lines, orient_name))
                best = max(candidates, key=lambda c: c[0])

            _, combined_text, avg_conf, line_count, best_orient = best
        return {
            "status": "ok",
            "text": combined_text,
            "confidence": round(avg_conf, 4),
            "line_count": line_count,
            "orientation_used": best_orient,
        }
    except Exception as exc:
        logger.warning(f"OCR crop extraction failed: {exc}")
        return {"status": "error", "text": "", "confidence": 0.0, "message": str(exc)}


def find_counterpart_file(file_path: Path, target_mode: Optional[str] = None) -> Optional[Path]:
    parts = list(file_path.parts)
    stem = file_path.stem

    if "physical_capture" in parts:
        source_mode = "physical_capture"
        target_mode = target_mode or "scan_capture"
        mode_idx = parts.index("physical_capture")
    elif "scan_capture" in parts:
        source_mode = "scan_capture"
        target_mode = target_mode or "physical_capture"
        mode_idx = parts.index("scan_capture")
    else:
        return None

    candidate_stems: List[str] = []
    if source_mode == "physical_capture":
        if "_p_" in stem:
            candidate_stems.append(stem.replace("_p_", "_s_"))
        if stem.endswith("_p"):
            candidate_stems.append(stem[:-2] + "_s")
    else:
        if "_s_" in stem:
            candidate_stems.append(stem.replace("_s_", "_p_"))
        if stem.endswith("_s"):
            candidate_stems.append(stem[:-2] + "_p")

    if stem not in candidate_stems:
        candidate_stems.append(stem)

    parts[mode_idx] = target_mode
    target_dir = DOC_DIR / Path(*parts[mode_idx:-1])
    if not target_dir.exists():
        return None

    for c_stem in candidate_stems:
        for ext in [".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"]:
            cand = target_dir / f"{c_stem}{ext}"
            if cand.is_file():
                return cand
        matches = list(target_dir.glob(f"{c_stem}.*"))
        if matches and matches[0].is_file():
            return matches[0]

    return None


def get_counterpart_info(rel_path: str) -> Dict[str, Any]:
    if not rel_path:
        return {"has_counterpart": False}
    src_path = safe_resolve_under(DOC_DIR, rel_path)
    parts = list(src_path.parts)
    direction = "scan" if "physical_capture" in parts else ("physical" if "scan_capture" in parts else None)
    if not direction:
        return {"has_counterpart": False}

    cp_path = find_counterpart_file(src_path)
    if not cp_path or not cp_path.is_file():
        return {"has_counterpart": False}

    cp_rel = str(cp_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
    sw, sh = get_image_dimensions(src_path)
    tw, th = get_image_dimensions(cp_path)
    return {
        "has_counterpart": True,
        "direction": direction,
        "counterpart_name": cp_path.name,
        "counterpart_rel_path": cp_rel,
        "source_dimensions": {"width": sw, "height": sh},
        "target_dimensions": {"width": tw, "height": th},
    }


def copy_counterpart_boxes(
    source_boxes: List[Dict[str, Any]],
    source_width: float,
    source_height: float,
    target_width: float,
    target_height: float,
) -> Dict[str, Any]:
    sw = float(source_width or 1)
    sh = float(source_height or 1)
    tw = float(target_width or 1)
    th = float(target_height or 1)
    scale_x = tw / sw
    scale_y = th / sh

    scaled_boxes: List[Dict[str, Any]] = []
    for b in source_boxes:
        nb = dict(b)
        bx = int(b.get("x", b.get("bbox_x", 0)))
        by = int(b.get("y", b.get("bbox_y", 0)))
        bw = int(b.get("w", b.get("bbox_width", 0)))
        bh = int(b.get("h", b.get("bbox_height", 0)))

        nx = max(0, round(bx * scale_x))
        ny = max(0, round(by * scale_y))
        nw = max(5, round(bw * scale_x))
        nh = max(5, round(bh * scale_y))
        if nx + nw > tw:
            nw = max(5, int(tw - nx))
        if ny + nh > th:
            nh = max(5, int(th - ny))

        nb["x"] = nx
        nb["y"] = ny
        nb["w"] = nw
        nb["h"] = nh
        nb["image_width"] = int(tw)
        nb["image_height"] = int(th)
        scaled_boxes.append(nb)

    return {"status": "ok", "boxes": scaled_boxes}


def get_batch_counterpart_summary(category: str, direction: str = "physical_to_scan") -> Dict[str, Any]:
    if not category:
        raise HTTPException(status_code=400, detail="Category is required.")
    source_mode = "physical_capture" if direction == "physical_to_scan" else "scan_capture"
    target_mode = "scan_capture" if direction == "physical_to_scan" else "physical_capture"

    source_dir = DOC_DIR / source_mode / category
    source_files = (
        [f for f in sorted(source_dir.glob("*")) if f.is_file() and f.suffix.lower() in ALLOWED_IMAGE_EXTS]
        if source_dir.exists()
        else []
    )
    det_stats = get_annotated_file_stats()

    annotated_source_count = 0
    total_source_boxes = 0
    matched_counterparts = 0
    matched_annotated_count = 0
    already_annotated_targets = 0

    for sf in source_files:
        box_count = det_stats.get(sf.name, 0)
        if box_count > 0:
            annotated_source_count += 1
            total_source_boxes += box_count
        cp = find_counterpart_file(sf, target_mode=target_mode)
        if cp:
            matched_counterparts += 1
            if box_count > 0:
                matched_annotated_count += 1
            if det_stats.get(cp.name, 0) > 0:
                already_annotated_targets += 1

    return {
        "status": "ok",
        "category": category,
        "direction": direction,
        "source_mode": source_mode,
        "target_mode": target_mode,
        "total_source_files": len(source_files),
        "annotated_source_files": annotated_source_count,
        "total_source_boxes": total_source_boxes,
        "matched_counterparts": matched_counterparts,
        "matched_annotated_count": matched_annotated_count,
        "transferable_files_count": matched_annotated_count,
        "already_annotated_targets": already_annotated_targets,
    }


def batch_copy_counterparts(
    category: str,
    direction: str = "physical_to_scan",
    overwrite: bool = False,
    export_img: bool = True,
) -> Dict[str, Any]:
    if not category:
        raise HTTPException(status_code=400, detail="Category is required.")

    _create_backup(DEFAULT_CSV)
    _create_backup(DEFAULT_OCR_CSV)

    source_mode = "physical_capture" if direction == "physical_to_scan" else "scan_capture"
    target_mode = "scan_capture" if direction == "physical_to_scan" else "physical_capture"
    source_dir = DOC_DIR / source_mode / category
    if not source_dir.exists():
        raise HTTPException(status_code=404, detail=f"Source directory not found: {source_mode}/{category}")

    source_files = [f for f in sorted(source_dir.glob("*")) if f.is_file() and f.suffix.lower() in ALLOWED_IMAGE_EXTS]
    det_stats = get_annotated_file_stats()

    transferred = 0
    skipped = 0
    errors: List[str] = []

    for sf in source_files:
        if det_stats.get(sf.name, 0) == 0:
            continue
        cp = find_counterpart_file(sf, target_mode=target_mode)
        if not cp:
            skipped += 1
            continue
        if not overwrite and det_stats.get(cp.name, 0) > 0:
            skipped += 1
            continue
        try:
            src_boxes = get_boxes(sf.name)["boxes"]
            sw, sh = get_image_dimensions(sf)
            tw, th = get_image_dimensions(cp)
            scaled = copy_counterpart_boxes(src_boxes, sw, sh, tw, th)["boxes"]
            cp_rel = str(cp.relative_to(PROJECT_ROOT)).replace("\\", "/")
            save_boxes(
                file_name=cp.name,
                rel_path=cp_rel,
                boxes=scaled,
                export_csv=True,
                export_ocr=True,
                export_img=export_img,
            )
            transferred += 1
        except Exception as exc:
            errors.append(f"{sf.name} -> {cp.name}: {exc}")

    return {
        "status": "ok" if not errors else "partial",
        "transferred_files": transferred,
        "skipped_files": skipped,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Image-Level Quality & Authenticity Ground-Truth Metadata
# ---------------------------------------------------------------------------

def _normalize_path(p: str) -> str:
    return str(p or "").strip().replace("\\", "/")


def ensure_image_metadata_csv(metadata_csv_path: Optional[Path] = None) -> Path:
    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.stat().st_size == 0:
        pd.DataFrame(columns=IMAGE_METADATA_COLUMNS).to_csv(target, index=False)
    return target


def load_image_metadata_map(metadata_csv_path: Optional[Path] = None) -> Dict[str, Dict[str, str]]:
    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    result: Dict[str, Dict[str, str]] = {}
    if not target.exists() or target.stat().st_size == 0:
        return result
    try:
        df = pd.read_csv(target, dtype=str).fillna("")
        for _, row in df.iterrows():
            rec = {col: str(row.get(col, "") or "").strip() for col in IMAGE_METADATA_COLUMNS}
            ipath = _normalize_path(rec["image_path"])
            fname = rec["image_filename"]
            if ipath:
                result[ipath] = rec
            if fname and fname not in result:
                result[fname] = rec
    except Exception as exc:
        logger.warning(f"Failed to load image metadata CSV {target}: {exc}")
    return result


def validate_image_metadata_record(record: Dict[str, Any]) -> List[str]:
    """Validate a single image-level metadata record against all quality/authenticity rules."""
    errors: List[str] = []
    image_path = _normalize_path(record.get("image_path", ""))
    image_filename = str(record.get("image_filename", "") or "").strip()
    quality = str(record.get("image_quality_label", "") or "").strip()
    auth = str(record.get("authenticity_label", "") or "").strip()
    vstatus = str(record.get("verification_status", "") or "").strip()

    if not image_filename:
        errors.append("Missing image_filename.")
    if not image_path:
        errors.append("Missing image_path.")
    if quality and quality not in VALID_IMAGE_QUALITY_LABELS:
        errors.append(f"Invalid image_quality_label '{quality}'. Must be one of: {', '.join(VALID_IMAGE_QUALITY_LABELS)}.")
    if auth and auth not in VALID_AUTHENTICITY_LABELS:
        errors.append(f"Invalid authenticity_label '{auth}'. Must be one of: {', '.join(VALID_AUTHENTICITY_LABELS)}.")
    if vstatus and vstatus not in VALID_VERIFICATION_STATUSES:
        errors.append(f"Invalid verification_status '{vstatus}'. Must be one of: {', '.join(VALID_VERIFICATION_STATUSES)}.")

    # Rule: Unverified samples must NOT be marked as AUTHENTIC or COUNTERFEIT
    if auth in VERIFIED_ONLY_AUTHENTICITY_LABELS and vstatus != "VERIFIED":
        errors.append(
            f"Unverified sample cannot be marked as '{auth}'. "
            f"Human verification_status must be 'VERIFIED' (got '{vstatus or 'EMPTY'}')."
        )
    return errors


def get_image_metadata(
    file_name: str,
    rel_path: str = "",
    metadata_csv_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Retrieve saved image-level metadata for a single image without inferring labels from folder."""
    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    norm_path = _normalize_path(rel_path)
    clean_name = str(file_name or "").strip()

    default_rec = {
        "image_filename": clean_name,
        "image_path": norm_path,
        "document_type": _infer_doc_category(norm_path) if norm_path else "",
        "image_quality_label": "",
        "authenticity_label": "",
        "verification_status": "UNVERIFIED",
        "annotator": "",
        "annotation_timestamp": "",
        "notes": "",
    }

    if not target.exists() or target.stat().st_size == 0:
        return {"found": False, "metadata": default_rec}

    try:
        df = pd.read_csv(target, dtype=str).fillna("")
        match = pd.DataFrame()
        if norm_path and "image_path" in df.columns:
            match = df[df["image_path"].astype(str).map(_normalize_path) == norm_path]
        if match.empty and clean_name and "image_filename" in df.columns:
            match = df[df["image_filename"].astype(str).str.strip() == clean_name]
        if not match.empty:
            row = match.iloc[-1]
            rec = {col: str(row.get(col, "") or "").strip() for col in IMAGE_METADATA_COLUMNS}
            if not rec["document_type"] and norm_path:
                rec["document_type"] = _infer_doc_category(norm_path)
            return {"found": True, "metadata": rec}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read image metadata CSV: {exc}")

    return {"found": False, "metadata": default_rec}


def save_image_metadata(
    file_name: str,
    rel_path: str,
    document_type: str = "",
    image_quality_label: str = "",
    authenticity_label: str = "",
    verification_status: str = "",
    annotator: str = "",
    notes: str = "",
    metadata_csv_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate and upsert a single image's quality & authenticity metadata into CSV."""
    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    norm_path = _normalize_path(rel_path)
    clean_name = str(file_name or "").strip()
    quality = str(image_quality_label or "").strip()
    auth = str(authenticity_label or "").strip()
    vstatus = str(verification_status or "").strip()
    clean_annotator = str(annotator or "").strip()
    clean_notes = str(notes or "").strip()
    doc_type = str(document_type or "").strip() or (_infer_doc_category(norm_path) if norm_path else "")

    # Never automatically promote UNVERIFIED to VERIFIED
    if not vstatus:
        if auth in ("UNVERIFIED", "NEEDS_VERIFICATION"):
            vstatus = auth
        else:
            vstatus = "UNVERIFIED"

    record = {
        "image_filename": clean_name,
        "image_path": norm_path,
        "document_type": doc_type,
        "image_quality_label": quality,
        "authenticity_label": auth,
        "verification_status": vstatus,
        "annotator": clean_annotator,
        "annotation_timestamp": datetime.now().isoformat(timespec="seconds"),
        "notes": clean_notes,
    }

    errors = validate_image_metadata_record(record)
    if errors:
        raise HTTPException(status_code=400, detail=" ".join(errors))

    target.parent.mkdir(parents=True, exist_ok=True)
    _create_backup(target)

    if target.exists() and target.stat().st_size > 0:
        try:
            df = pd.read_csv(target, dtype=str).fillna("")
            for col in IMAGE_METADATA_COLUMNS:
                if col not in df.columns:
                    df[col] = ""
            df = df[IMAGE_METADATA_COLUMNS]
            # Remove any existing row matching the same image_path (prevents duplicates)
            df = df[df["image_path"].astype(str).map(_normalize_path) != norm_path]
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to read existing image metadata CSV: {exc}")
    else:
        df = pd.DataFrame(columns=IMAGE_METADATA_COLUMNS)

    df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)

    try:
        df.to_csv(target, index=False)
    except PermissionError:
        fallback_csv = target.parent / f"{target.stem}_saved_{int(time.time())}.csv"
        df.to_csv(fallback_csv, index=False)
        return {
            "status": "warning",
            "message": f"Metadata CSV is locked by Excel! Saved to backup: {fallback_csv.name}. Please close Excel.",
            "saved_path": str(fallback_csv),
            "metadata": record,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Image Metadata CSV Save Error: {exc}")

    return {
        "status": "ok",
        "metadata": record,
        "csv_path": str(target),
    }


def validate_image_metadata_csv(
    metadata_csv_path: Optional[Path] = None,
    include_dataset_images: bool = True,
) -> Dict[str, Any]:
    """Run comprehensive validation checks across image_quality_authenticity_annotations.csv."""
    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    issues: Dict[str, List[str]] = {
        "missing_quality_label": [],
        "missing_authenticity_label": [],
        "invalid_label_values": [],
        "missing_image_path": [],
        "duplicate_records": [],
        "unverified_marked_verified_label": [],
    }

    records: List[Dict[str, str]] = []
    if target.exists() and target.stat().st_size > 0:
        df = pd.read_csv(target, dtype=str).fillna("")
        seen_paths: set = set()
        for idx, row in df.iterrows():
            rec = {col: str(row.get(col, "") or "").strip() for col in IMAGE_METADATA_COLUMNS}
            records.append(rec)
            ipath = _normalize_path(rec["image_path"])
            fname = rec["image_filename"] or f"row_{idx + 1}"
            quality = rec["image_quality_label"]
            auth = rec["authenticity_label"]
            vstatus = rec["verification_status"]

            if not ipath:
                issues["missing_image_path"].append(fname)
            elif ipath in seen_paths:
                issues["duplicate_records"].append(ipath)
            else:
                seen_paths.add(ipath)

            if not quality:
                issues["missing_quality_label"].append(ipath or fname)
            elif quality not in VALID_IMAGE_QUALITY_LABELS:
                issues["invalid_label_values"].append(f"{ipath or fname}: quality={quality}")

            if not auth:
                issues["missing_authenticity_label"].append(ipath or fname)
            elif auth not in VALID_AUTHENTICITY_LABELS:
                issues["invalid_label_values"].append(f"{ipath or fname}: authenticity={auth}")

            if vstatus and vstatus not in VALID_VERIFICATION_STATUSES:
                issues["invalid_label_values"].append(f"{ipath or fname}: verification_status={vstatus}")

            if auth in VERIFIED_ONLY_AUTHENTICITY_LABELS and vstatus != "VERIFIED":
                issues["unverified_marked_verified_label"].append(f"{ipath or fname}: {auth} (status={vstatus or 'EMPTY'})")

    with_quality = sum(1 for r in records if r["image_quality_label"] in VALID_IMAGE_QUALITY_LABELS)
    with_authenticity = sum(1 for r in records if r["authenticity_label"] in VALID_AUTHENTICITY_LABELS)

    total_dataset_images = len(records)
    if include_dataset_images:
        dataset_imgs = list_images()["images"]
        total_dataset_images = len(dataset_imgs)
        annotated_paths = {_normalize_path(r["image_path"]) for r in records if r["image_path"]}
        for im in dataset_imgs:
            p = _normalize_path(im["relative_path"])
            if p not in annotated_paths:
                issues["missing_quality_label"].append(p)
                issues["missing_authenticity_label"].append(p)

    return {
        "total_images": total_dataset_images,
        "recorded_rows": len(records),
        "with_quality_label": with_quality,
        "with_authenticity_label": with_authenticity,
        "missing_quality_count": len(issues["missing_quality_label"]),
        "missing_authenticity_count": len(issues["missing_authenticity_label"]),
        "issue_counts": {k: len(v) for k, v in issues.items()},
        "issues_preview": {k: v[:20] for k, v in issues.items()},
    }


def import_image_metadata_csv(
    csv_bytes: bytes,
    metadata_csv_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate and import/merge records from an uploaded CSV into image_quality_authenticity_annotations.csv."""
    import io

    target = metadata_csv_path or DEFAULT_IMAGE_METADATA_CSV
    try:
        in_df = pd.read_csv(io.BytesIO(csv_bytes), dtype=str).fillna("")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid CSV file: {exc}")

    missing_cols = [c for c in ("image_filename", "image_path") if c not in in_df.columns]
    if missing_cols:
        raise HTTPException(status_code=400, detail=f"CSV missing required columns: {', '.join(missing_cols)}")

    valid_rows: List[Dict[str, str]] = []
    rejected_rows: List[str] = []
    seen_paths: set = set()

    for idx, row in in_df.iterrows():
        rec = {col: str(row.get(col, "") or "").strip() for col in IMAGE_METADATA_COLUMNS}
        rec["image_path"] = _normalize_path(rec["image_path"])
        if rec["image_path"] in seen_paths:
            rejected_rows.append(f"Row {idx + 1}: duplicate image_path '{rec['image_path']}'")
            continue
        errs = validate_image_metadata_record(rec)
        if errs:
            rejected_rows.append(f"Row {idx + 1} ({rec['image_filename'] or 'unknown'}): {' '.join(errs)}")
            continue
        seen_paths.add(rec["image_path"])
        if not rec["annotation_timestamp"]:
            rec["annotation_timestamp"] = datetime.now().isoformat(timespec="seconds")
        valid_rows.append(rec)

    target.parent.mkdir(parents=True, exist_ok=True)
    _create_backup(target)

    if target.exists() and target.stat().st_size > 0:
        existing_df = pd.read_csv(target, dtype=str).fillna("")
        for col in IMAGE_METADATA_COLUMNS:
            if col not in existing_df.columns:
                existing_df[col] = ""
        existing_df = existing_df[IMAGE_METADATA_COLUMNS]
        existing_df = existing_df[~existing_df["image_path"].astype(str).map(_normalize_path).isin(seen_paths)]
    else:
        existing_df = pd.DataFrame(columns=IMAGE_METADATA_COLUMNS)

    merged_df = pd.concat([existing_df, pd.DataFrame(valid_rows, columns=IMAGE_METADATA_COLUMNS)], ignore_index=True)
    merged_df.to_csv(target, index=False)

    return {
        "status": "ok" if not rejected_rows else "partial",
        "imported_count": len(valid_rows),
        "rejected_count": len(rejected_rows),
        "rejected_details": rejected_rows[:20],
        "total_records": len(merged_df),
    }
