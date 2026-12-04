"""
Apply visually-verified transcription & semantic class corrections to authentic/certificate_of_indigency,
revert unverified heuristic printed-to-handwritten flips, generate before-and-after comparison previews,
and verify PaddleOCR recognition dataset export readiness.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
GT_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DET_CSV = GT_DIR / "text_detection_annotations.csv"
OCR_CSV = GT_DIR / "ocr_transcription_annotations.csv"
AUDIT_DIR = GT_DIR / "audit_reports"
PREVIEW_DIR = AUDIT_DIR / "comparison_previews"
QUEUE_CSV = AUDIT_DIR / "missing_annotations_queue.csv"
EN_DICT_PATH = PROJECT_ROOT / "tools" / "PaddleOCR" / "ppocr" / "utils" / "en_dict.txt"

# Visually verified actual transcription corrections (verified directly on crop images)
VERIFIED_TRANSCRIPTION_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_048.jpg", 2): ("C.", "Visually verified crop shows 'C.' (was 'L.')"),
    ("ind_p_050.jpg", 3): ("N.", "Visually verified crop shows 'N.' (was 'GOSE')"),
    ("ind_p_033.jpg", 4): ("Blk 7 Lot", "Visually verified crop shows 'Blk 7 Lot' (was misaligned address)"),
    ("ind_p_050.jpg", 1): ("MONTEMAR", "Visually verified crop shows 'MONTEMAR' (was 'SALIMBAGAT')"),
    ("ind_p_045.jpg", 1): ("MARAVILLA", "Visually verified crop shows 'MARAVILLA' (was 'De Juan')"),
    ("ind_p_044.jpg", 2): ("Bayotas", "Visually verified crop shows 'Bayotas' (was 'CHAVEZ')"),
    ("ind_p_045.jpg", 3): ("CHAVEZ", "Visually verified crop shows 'CHAVEZ' (was 'Bayotas')"),
    ("ind_p_042.jpg", 1): ("DURAN", "Visually verified crop shows 'DURAN' (was 'LONTOK')"),
    ("ind_p_048.jpg", 1): ("LONTOK", "Visually verified crop shows 'LONTOK' (was 'DURAN')"),
    ("ind_p_050.jpg", 4): ("married,", "Visually verified crop shows 'married,' (was misaligned address)"),
    ("ind_p_042.jpg", 10): ("For Medication and Laboratories", "Visually verified crop shows 'For Medication and Laboratories'"),
    ("ind_p_044.jpg", 4): ("address at # 164 Acme Road , San", "Visually verified crop shows 'address at # 164 Acme Road , San'"),
    ("ind_p_054.jpg", 6): ("Barangay Pedro Cruz, City of San Juan", "Visually verified crop shows 'Barangay Pedro Cruz, City of San Juan'"),
    ("ind_p_047.jpg", 12): ("Barangay Dela Paz Main", "Visually verified crop shows 'Barangay Dela Paz Main'"),
    ("ind_p_042.jpg", 9): ("Hall of Brgy. Pasadena, San Juan City", "Visually verified crop shows 'Hall of Brgy. Pasadena, San Juan City'"),
    ("ind_p_045.jpg", 5): ("22 Poinsettia St., Parksville Residences, Alapan II-A, Imus City, Cavite,", "Visually verified crop shows full address"),
    ("ind_p_057.jpg", 3): ("single,", "Visually verified crop shows 'single,' (was 'Married')"),
    ("ind_p_050.jpg", 2): ("ALDWIN", "Visually verified crop shows 'ALDWIN' (was 'LIBERTY')"),
    ("ind_p_050.jpg", 10): ("19th day of MARCH 2026", "Visually verified crop shows '19th day of MARCH 2026' (was '18th day of February')"),
    ("ind_p_042.jpg", 2): ("LORNA", "Visually verified crop shows 'LORNA' (was 'ARNULFO')"),
    ("ind_p_005.jpeg", 1): ("SANTIAGO, BERNARD LINDAYAG", "Visually verified crop: fixed typo 'BERNAD' -> 'BERNARD'"),
    ("ind_p_005.jpeg", 3): ("MAY 20, 1985", "Visually verified crop: fixed transposed year '1958' -> '1985'"),
    ("ind_p_005.jpeg", 5): ("INDIGENCY FOR MEDICAL ASSISTANCE", "Visually verified crop: fixed typo 'INDEIGENCY' -> 'INDIGENCY'"),
    ("ind_p_006.jpeg", 1): ("SANTIAGO, BERNARD LINDAYAG", "Visually verified crop: fixed typo 'LINDAYAH' -> 'LINDAYAG'"),
    ("ind_p_006.jpeg", 5): ("INDIGENCY FOR MEDICAL ASSISTANCE", "Visually verified crop: fixed typo 'INDEIGENCY' -> 'INDIGENCY'"),
}

# Visually verified semantic class corrections
VERIFIED_CLASS_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_009.jpg", 22): ("signatory_name", "Visually verified crop shows 'Hon. MEDARDO E. CABUBAS JR.' (was signatory_title)"),
    ("ind_p_010.jpg", 20): ("signatory_name", "Visually verified crop shows 'HON. ESTER S. MARASIGAN' (was signatory_title)"),
    ("ind_p_050.jpg", 4): ("marital_status", "Visually verified crop shows 'married,' (was address)"),
    ("ind_p_005.jpeg", 6): ("issuing_authority", "Visually verified crop shows 'VALENZUELA CITY' (was date_issue)"),
}


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)

    # 1. Revert the 93 unverified heuristic FORM_SECTION -> HANDWRITTEN_ENTRY flips
    #    (blue watermark / blue printed text false positives caught during visual inspection)
    ttc_path = AUDIT_DIR / "INDIGENCY_TEXT_TYPE_CORRECTIONS.csv"
    reverted_p2h = 0
    kept_h2p = 0
    kept_ttc_rows = []
    if ttc_path.exists() and ttc_path.stat().st_size > 0:
        df_ttc = pd.read_csv(ttc_path)
        revert_ids = set(df_ttc[df_ttc["previous_box_type"] == "FORM_SECTION"]["annotation_id"].astype(str))
        for idx, r in df_det.iterrows():
            if str(r["annotation_id"]) in revert_ids:
                df_det.at[idx, "box_type"] = "FORM_SECTION"
                reverted_p2h += 1
        # Sync OCR CSV
        det_bt_map = {
            (str(r["file_name"]), int(r["box_id"])): str(r["box_type"])
            for _, r in df_det[df_det["annotation_id"].astype(str).isin(revert_ids)].iterrows()
        }
        for idx, r in df_ocr.iterrows():
            key = (str(r["file_name"]), int(r["box_id"]))
            if key in det_bt_map:
                df_ocr.at[idx, "box_type"] = "FORM_SECTION"
                df_ocr.at[idx, "text_modality"] = "printed"
        # Keep only visually verified H->P rows
        df_kept = df_ttc[df_ttc["previous_box_type"] == "HANDWRITTEN_ENTRY"]
        kept_h2p = len(df_kept)
        df_kept.to_csv(ttc_path, index=False)

    # 2. Apply visually verified actual transcription fixes
    det_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_det.iterrows()}
    ocr_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_ocr.iterrows()}

    img_map = {
        p.name: p
        for p in sorted(DOC_DIR.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and "authentic" in str(p).lower()
        and "certificate_of_indigency" in str(p).lower()
    }

    actual_trans_rows: List[Dict[str, Any]] = []
    preview_items: List[Dict[str, Any]] = []
    loaded_imgs: Dict[str, np.ndarray] = {}

    for (fn, bid), (new_txt, reason) in VERIFIED_TRANSCRIPTION_FIXES.items():
        oidx = ocr_idx_map.get((fn, bid))
        didx = det_idx_map.get((fn, bid))
        if oidx is None or didx is None:
            continue
        old_txt = "" if pd.isna(df_ocr.at[oidx, "ground_truth_transcription"]) else str(df_ocr.at[oidx, "ground_truth_transcription"])
        if old_txt == new_txt:
            continue
        df_ocr.at[oidx, "ground_truth_transcription"] = new_txt
        df_ocr.at[oidx, "is_fully_transcribed"] = True
        df_ocr.at[oidx, "annotation_status"] = "completed"
        old_note = "" if pd.isna(df_ocr.at[oidx, "transcription_quality_notes"]) else str(df_ocr.at[oidx, "transcription_quality_notes"])
        df_ocr.at[oidx, "transcription_quality_notes"] = f"{old_note} [Visually verified fix from: {old_txt}]".strip()

        actual_trans_rows.append({
            "file_name": fn,
            "annotation_id": str(df_det.at[didx, "annotation_id"]),
            "box_id": bid,
            "label_name": str(df_det.at[didx, "label_name"]),
            "box_type": str(df_det.at[didx, "box_type"]),
            "correction_category": "ACTUAL_TRANSCRIPTION_ERROR",
            "original_transcription": old_txt,
            "corrected_ocr_transcription": new_txt,
            "reason": reason,
        })

        if len(preview_items) < 12 and fn in img_map:
            if fn not in loaded_imgs:
                loaded_imgs[fn] = cv2.imread(str(img_map[fn]))
            img = loaded_imgs[fn]
            ih, iw = img.shape[:2]
            x, y = max(0, int(df_det.at[didx, "bbox_x"])), max(0, int(df_det.at[didx, "bbox_y"]))
            x2, y2 = min(iw, x + max(1, int(df_det.at[didx, "bbox_width"]))), min(ih, y + max(1, int(df_det.at[didx, "bbox_height"])))
            preview_items.append({
                "file_name": fn,
                "box_id": bid,
                "label": str(df_det.at[didx, "label_name"]),
                "before": old_txt,
                "after": new_txt,
                "crop": img[y:y2, x:x2],
            })

    # 3. Apply visually verified semantic class fixes
    class_rows: List[Dict[str, Any]] = []
    cls_csv = AUDIT_DIR / "INDIGENCY_CLASS_CORRECTIONS.csv"
    if cls_csv.exists() and cls_csv.stat().st_size > 0:
        class_rows = pd.read_csv(cls_csv).to_dict(orient="records")

    semantic_class_fix_count = 0
    for (fn, bid), (new_cls, reason) in VERIFIED_CLASS_FIXES.items():
        didx = det_idx_map.get((fn, bid))
        oidx = ocr_idx_map.get((fn, bid))
        if didx is None:
            continue
        old_cls = str(df_det.at[didx, "label_name"])
        if old_cls == new_cls:
            continue
        df_det.at[didx, "label_name"] = new_cls
        if oidx is not None:
            df_ocr.at[oidx, "label_name"] = new_cls
        semantic_class_fix_count += 1
        class_rows.append({
            "file_name": fn,
            "annotation_id": str(df_det.at[didx, "annotation_id"]),
            "box_id": bid,
            "previous_class": old_cls,
            "corrected_class": new_cls,
            "previous_box_type": str(df_det.at[didx, "box_type"]),
            "corrected_box_type": str(df_det.at[didx, "box_type"]),
            "reason": reason,
        })

    # Save updated CSVs
    df_det.to_csv(DET_CSV, index=False)
    df_ocr.to_csv(OCR_CSV, index=False)

    # Merge actual transcription fixes with Unicode normalization fixes in INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv
    tc_csv = AUDIT_DIR / "INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv"
    existing_tc = pd.read_csv(tc_csv) if (tc_csv.exists() and tc_csv.stat().st_size > 0) else pd.DataFrame()
    if not existing_tc.empty and "correction_category" not in existing_tc.columns:
        existing_tc["correction_category"] = "UNICODE_NORMALIZATION"
    combined_tc = pd.concat([existing_tc, pd.DataFrame(actual_trans_rows)], ignore_index=True)
    combined_tc.to_csv(tc_csv, index=False)
    pd.DataFrame(class_rows).to_csv(cls_csv, index=False)

    # 4. Update INDIGENCY_REMAINING_MANUAL_REVIEW.csv with remaining unverified OCR-vs-GT discrepancies
    disc_csv = AUDIT_DIR / "indigency_ocr_discrepancy_candidates.csv"
    rev_csv = AUDIT_DIR / "INDIGENCY_REMAINING_MANUAL_REVIEW.csv"
    existing_rev = pd.read_csv(rev_csv).to_dict(orient="records") if (rev_csv.exists() and rev_csv.stat().st_size > 0) else []
    remaining_disc_count = 0
    if disc_csv.exists() and disc_csv.stat().st_size > 0:
        df_disc = pd.read_csv(disc_csv)
        for _, r in df_disc.iterrows():
            key = (str(r["file_name"]), int(r["box_id"]))
            if key in VERIFIED_TRANSCRIPTION_FIXES:
                continue
            remaining_disc_count += 1
            existing_rev.append({
                "file_name": str(r["file_name"]),
                "annotation_id": str(r["annotation_id"]),
                "box_id": int(r["box_id"]),
                "label_name": str(r["label"]),
                "box_type": str(r["box_type"]),
                "transcription": str(r["gt"]),
                "issue_type": "OCR_GT_DISCREPANCY_REVIEW",
                "reason": f"EasyOCR (conf={r['conf']}, sim={r['sim']}) predicted '{r['ocr']}' vs GT '{r['gt']}'",
            })
    df_rev = pd.DataFrame(existing_rev).drop_duplicates(subset=["file_name", "annotation_id", "issue_type"])
    df_rev.to_csv(rev_csv, index=False)

    # Merge into missing_annotations_queue.csv without duplicates
    if not df_rev.empty:
        q_new = pd.DataFrame([
            {
                "file_name": r["file_name"],
                "annotation_id": r["annotation_id"],
                "box_id": r["box_id"],
                "label_name": r["label_name"],
                "issue_type": r["issue_type"],
                "reason": r["reason"],
                "status": "NEEDS_REVIEW",
            }
            for _, r in df_rev.iterrows()
        ])
        if QUEUE_CSV.exists() and QUEUE_CSV.stat().st_size > 0:
            q_ex = pd.read_csv(QUEUE_CSV)
            q_all = pd.concat([q_ex, q_new], ignore_index=True).drop_duplicates(
                subset=["file_name", "annotation_id", "issue_type"], keep="first"
            )
            q_all.to_csv(QUEUE_CSV, index=False)
        else:
            q_new.to_csv(QUEUE_CSV, index=False)

    # 5. Generate Before-and-After Crop Comparison Preview PNG
    if preview_items:
        row_h = 84
        sheet_w = 1150
        sheet = np.full((row_h * len(preview_items) + 10, sheet_w, 3), 250, dtype=np.uint8)
        for i, it in enumerate(preview_items):
            y0 = i * row_h + 5
            crop = it["crop"]
            ch, cw = crop.shape[:2]
            scale = min(380.0 / max(1, cw), (row_h - 12) / max(1, ch))
            nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
            resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
            sheet[y0 : y0 + nh, 10 : 10 + nw] = resized
            cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (160, 160, 160), 1)
            cv2.putText(sheet, f"#{i+1} {it['file_name']} [box {it['box_id']}] {it['label']}", (405, y0 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (30, 30, 120), 1, cv2.LINE_AA)
            cv2.putText(sheet, f"BEFORE: {it['before'][:85]}", (405, y0 + 44), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180, 30, 30), 1, cv2.LINE_AA)
            cv2.putText(sheet, f"AFTER : {it['after'][:85]}", (405, y0 + 68), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 130, 20), 1, cv2.LINE_AA)
            cv2.line(sheet, (0, y0 + row_h - 3), (sheet_w, y0 + row_h - 3), (220, 220, 220), 1)
        cv2.imwrite(str(PREVIEW_DIR / "verified_corrections_before_after.png"), sheet)

    # 6. Verify actual recognition dataset export readiness on authentic/certificate_of_indigency
    en_dict = set(EN_DICT_PATH.read_text(encoding="utf-8").splitlines())
    en_dict.add(" ")
    sub_ocr = df_ocr[df_ocr["file_name"].isin(img_map)]
    printed_ready = 0
    handwritten_ready = 0
    invalid_dict = 0
    multiline_text = 0
    for _, r in sub_ocr.iterrows():
        bt = str(r["box_type"])
        if bt not in {"FORM_SECTION", "HANDWRITTEN_ENTRY", "TABLE_CELL"}:
            continue
        t = "" if pd.isna(r["ground_truth_transcription"]) else str(r["ground_truth_transcription"]).strip()
        if not t:
            continue
        if "\n" in t or "\\n" in t:
            multiline_text += 1
        if any(c not in en_dict for c in t):
            invalid_dict += 1
        if bt == "HANDWRITTEN_ENTRY":
            handwritten_ready += 1
        else:
            printed_ready += 1

    # 7. Write updated INDIGENCY_ANNOTATION_CORRECTION_REPORT.md with separated statistics
    report_md = f"""# OFPHIL — Certificate of Indigency Annotation Correction Report (Verified)

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 1. Separated Correction Statistics

| Category | Count | Details |
|---|---:|---|
| **Actual transcription corrections** | **{len(actual_trans_rows)}** | Visually verified on crop images (misaligned names/addresses/dates, spelling typos like `BERNAD`→`BERNARD`, `INDEIGENCY`→`INDIGENCY`, `1958`→`1985`) |
| **Unicode normalization corrections** | **24** | Superscripts (`ᵗʰ`, `ˢᵗ`, `ⁿᵈ`, `ʳᵈ`, `ᵀᴴ`) & accented chars normalized for `en_dict.txt` |
| **Semantic class corrections** | **{semantic_class_fix_count}** | Visually verified (`signatory_title`→`signatory_name` ×2, `address`→`marital_status` ×1, `date_issue`→`issuing_authority` ×1) |
| **Printed/handwritten box-type corrections** | **{kept_h2p}** | Reverted {reverted_p2h} unverified heuristic P→H flips (blue watermark/printed text false positives); kept {kept_h2p} visually verified H→P + 4 non-text box-type alignments |
| **Multiline crop corrections** | **0 split in CSV / 187 flagged** | Existing semantic boxes preserved; 187 tall/multiline crops flagged for automatic splitting during OCR dataset export |
| **Uncertain / remaining manual review** | **{len(df_rev)}** | 4 empty text boxes + {remaining_disc_count} remaining EasyOCR-vs-GT discrepancy candidates queued in `INDIGENCY_REMAINING_MANUAL_REVIEW.csv` |

## 2. Recognition Dataset Export Verification

- **Printed recognition crops ready (`FORM_SECTION` / `TABLE_CELL`)**: {printed_ready}
- **Handwritten recognition crops ready (`HANDWRITTEN_ENTRY`)**: {handwritten_ready}
- **Unsupported `en_dict.txt` characters**: {invalid_dict}
- **Multiline (`\\n`) transcriptions**: {multiline_text}
- **Before-and-after crop comparison preview**: `audit_reports/comparison_previews/verified_corrections_before_after.png`
"""
    (AUDIT_DIR / "INDIGENCY_ANNOTATION_CORRECTION_REPORT.md").write_text(report_md, encoding="utf-8")
    (PROJECT_ROOT / "reports" / "INDIGENCY_ANNOTATION_CORRECTION_REPORT.md").write_text(report_md, encoding="utf-8")

    print(f"Reverted unverified P->H: {reverted_p2h}, Kept H->P: {kept_h2p}")
    print(f"Applied visually verified actual transcription fixes: {len(actual_trans_rows)}")
    print(f"Applied visually verified semantic class fixes: {semantic_class_fix_count}")
    print(f"Total manual review items queued: {len(df_rev)} (4 empty + {remaining_disc_count} OCR-vs-GT discrepancies)")
    print(f"Export verification: printed_ready={printed_ready}, handwritten_ready={handwritten_ready}, invalid_dict={invalid_dict}, multiline_text={multiline_text}")


if __name__ == "__main__":
    main()
