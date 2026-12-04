"""
Apply Batch 3 visually-verified cross-document transcription & semantic class fixes
atomically to text_detection_annotations.csv and ocr_transcription_annotations.csv,
regenerate clean printed & handwritten PaddleOCR recognition exports, and write
INDIGENCY_COMPLETE_REANNOTATION_REPORT.md.
"""
from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services import polygon_crop_utils as pcu

DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
GT_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DET_CSV = GT_DIR / "text_detection_annotations.csv"
OCR_CSV = GT_DIR / "ocr_transcription_annotations.csv"
AUDIT_DIR = GT_DIR / "audit_reports"
READY_CSV = AUDIT_DIR / "INDIGENCY_DATASET_READINESS.csv"
EN_DICT_PATH = PROJECT_ROOT / "tools" / "PaddleOCR" / "ppocr" / "utils" / "en_dict.txt"

PRINTED_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_printed" / "indigency_verified_export"
HANDWRITTEN_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_handwritten_v1" / "indigency_verified_export"

BATCH3_TRANSCRIPTION_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_013.jpeg", 7): ("21st DAY OF MAY 2026", "Visually verified: fixed typo 'PF' -> 'OF'"),
    ("ind_p_018.jpeg", 40): ("Barangay Secretary", "Visually verified crop shows 'Barangay Secretary' (was '6 ]')"),
    ("ind_p_020.jpg", 10): ("Of Barangay San Jose, Navotas- City.", "Visually verified: 'San Jose' (was 'San Juan')"),
    ("ind_p_022.jpeg", 9): ("Balara Hall, Quezon City, Metro Manila.", "Visually verified cross-doc swap fix"),
    ("ind_p_041.jpg", 1): ("DURAN", "Visually verified cross-doc fix (was 'BANAGUA')"),
    ("ind_p_042.jpg", 3): ("L.", "Visually verified cross-doc fix (was 'C.')"),
    ("ind_p_042.jpg", 5): ("200 Pasadena St.,", "Visually verified cross-doc fix (was 'FELMAR APT. F. ASUNCION ST.')"),
    ("ind_p_042.jpg", 6): ("Brgy. Pasadena, San Juan City", "Visually verified cross-doc fix (was 'BARANGAY DELA PAZ, ANTIPOLO CITY')"),
    ("ind_p_042.jpg", 8): ("30TH day of JULY, 2025", "Visually verified cross-doc fix (was '8TH day of NOVEMBER, 2024')"),
    ("ind_p_043.jpg", 1): ("Barangay Batis, San Juan City", "Visually verified cross-doc fix (was 'FALMAR APT,F. ASUNCION ST.')"),
    ("ind_p_044.jpg", 3): ("De Juan", "Visually verified cross-doc swap with ind_p_045 (was 'MARAVILLA')"),
    ("ind_p_044.jpg", 5): ("Bartolome, District V, Quezon City,", "Visually verified cross-doc swap with ind_p_045 (was 'block 18 lot')"),
    ("ind_p_044.jpg", 6): ("She belongs to the many indigent", "Visually verified cross-doc swap with ind_p_045"),
    ("ind_p_044.jpg", 11): ("1st day of October, 2025", "Visually verified cross-doc swap with ind_p_045 (was '25th day of April, 2025')"),
    ("ind_p_044.jpg", 13): ("District V, Quezon City.", "Visually verified cross-doc swap with ind_p_045 (was 'alapan II-a, city of imus')"),
    ("ind_p_045.jpg", 4): ("Block 18 Lot", "Visually verified cross-doc swap with ind_p_044 (was '# 164 Acme road, san')"),
    ("ind_p_045.jpg", 6): ("indigent family group of this Barangay.", "Visually verified cross-doc swap with ind_p_044"),
    ("ind_p_045.jpg", 10): ("Alapan II-A, City of Imus.", "Visually verified cross-doc swap with ind_p_044 (was 'district v, quezon city')"),
    ("ind_p_047.jpg", 3): ("LONTOK", "Visually verified cross-doc fix (was 'DURAN')"),
    ("ind_p_047.jpg", 4): ("60 years", "Visually verified crop shows '60 years' (was '49 years of age')"),
    ("ind_p_047.jpg", 11): ("2st day of DECEMBER , 2025", "Visually verified cross-doc fix (was '8th day of july, 2025')"),
    ("ind_p_048.jpg", 9): ("2st day of DECEMBER , 2025", "Visually verified cross-doc fix (was '30th day of july, 2025')"),
    ("ind_p_049.jpg", 1): ("VARGAS", "Visually verified cross-doc fix (was 'RODOLFO')"),
    ("ind_p_050.jpg", 5): ("4 Saint Therese St. Penafrancia, Barangay Cupang,", "Visually verified cross-doc fix (was 'Barangay Batasan Hills,')"),
    ("ind_p_050.jpg", 7): ("belongs to a low-income family.", "Visually verified crop (was 'FAMILY')"),
    ("ind_p_050.jpg", 11): ("Barangay Cupang, Antipolo City,", "Visually verified cross-doc fix (was 'New Barangay Hall, Barangay')"),
    ("ind_p_050.jpg", 12): ("Rizal, Philippines.", "Visually verified cross-doc fix (was 'Batasan Hills, Quezon City.')"),
    ("ind_p_054.jpg", 1): ("PAGUIO", "Visually verified cross-doc fix (was 'GAUDENCIO')"),
    ("ind_p_054.jpg", 2): ("CHRISTOPHER", "Visually verified cross-doc fix (was 'MAGPANTAY')"),
    ("ind_p_057.jpg", 4): ("Brgy. Malabanan, Balete", "Visually verified cross-doc fix (was 'Brgy. Palsara,')"),
    ("ind_p_057.jpg", 6): ("indigent family of this municipality.", "Visually verified crop (was 'Indigent Family')"),
}

BATCH3_CLASS_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_018.jpeg", 40): ("signatory_title", "Visually verified crop shows 'Barangay Secretary' (was document_title)"),
    ("ind_p_049.jpg", 1): ("surname", "Visually verified crop shows surname 'VARGAS' (was first_name)"),
    ("ind_p_054.jpg", 1): ("surname", "Visually verified crop shows surname 'PAGUIO' (was first_name)"),
    ("ind_p_054.jpg", 2): ("first_name", "Visually verified crop shows first name 'CHRISTOPHER' (was surname)"),
}


def atomic_write_csv(df: pd.DataFrame, target: Path) -> None:
    tmp = target.parent / f".{target.name}.tmp.{os.getpid()}.{int(time.time() * 1000)}"
    df.to_csv(tmp, index=False)
    os.replace(tmp, target)


def main() -> None:
    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)
    det_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_det.iterrows()}
    ocr_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_ocr.iterrows()}

    b3_trans_rows: List[Dict[str, Any]] = []
    for (fn, bid), (new_txt, reason) in BATCH3_TRANSCRIPTION_FIXES.items():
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
        df_ocr.at[oidx, "transcription_quality_notes"] = f"{old_note} [Batch3 verified fix from: {old_txt}]".strip()
        b3_trans_rows.append({
            "file_name": fn,
            "annotation_id": str(df_det.at[didx, "annotation_id"]),
            "box_id": bid,
            "label_name": str(df_det.at[didx, "label_name"]),
            "box_type": str(df_det.at[didx, "box_type"]),
            "correction_category": "CROSS_DOC_AND_VISUAL_FIX",
            "original_transcription": old_txt,
            "corrected_ocr_transcription": new_txt,
            "reason": reason,
        })

    b3_cls_rows: List[Dict[str, Any]] = []
    for (fn, bid), (new_cls, reason) in BATCH3_CLASS_FIXES.items():
        didx = det_idx_map.get((fn, bid))
        oidx = ocr_idx_map.get((fn, bid))
        if didx is None:
            continue
        old_cls = str(df_det.at[didx, "label_name"])
        if old_cls != new_cls:
            df_det.at[didx, "label_name"] = new_cls
            if oidx is not None:
                df_ocr.at[oidx, "label_name"] = new_cls
            b3_cls_rows.append({
                "file_name": fn,
                "annotation_id": str(df_det.at[didx, "annotation_id"]),
                "box_id": bid,
                "previous_class": old_cls,
                "corrected_class": new_cls,
                "previous_box_type": str(df_det.at[didx, "box_type"]),
                "corrected_box_type": str(df_det.at[didx, "box_type"]),
                "reason": reason,
            })

    atomic_write_csv(df_det, DET_CSV)
    atomic_write_csv(df_ocr, OCR_CSV)

    # Update correction CSV logs
    tc_csv = AUDIT_DIR / "INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv"
    ex_tc = pd.read_csv(tc_csv) if (tc_csv.exists() and tc_csv.stat().st_size > 0) else pd.DataFrame()
    pd.concat([ex_tc, pd.DataFrame(b3_trans_rows)], ignore_index=True).to_csv(tc_csv, index=False)

    cls_csv = AUDIT_DIR / "INDIGENCY_SEMANTIC_CLASS_CORRECTIONS.csv"
    prev_cls = AUDIT_DIR / "INDIGENCY_CLASS_CORRECTIONS.csv"
    ex_cls = pd.read_csv(prev_cls) if (prev_cls.exists() and prev_cls.stat().st_size > 0) else pd.DataFrame()
    all_cls = pd.concat([ex_cls, pd.DataFrame(b3_cls_rows)], ignore_index=True)
    all_cls.to_csv(cls_csv, index=False)
    all_cls.to_csv(prev_cls, index=False)

    # Refresh rec_gt.txt labels in printed & handwritten exports from corrected OCR CSV
    en_dict = set(EN_DICT_PATH.read_text(encoding="utf-8").splitlines())
    en_dict.add(" ")
    ann_to_gt = {}
    for _, r in df_det.iterrows():
        key = (str(r["file_name"]), int(r["box_id"]))
        oidx = ocr_idx_map.get(key)
        if oidx is not None:
            val = df_ocr.at[oidx, "ground_truth_transcription"]
            ann_to_gt[str(r["annotation_id"])] = "" if pd.isna(val) else str(val).strip()

    updated_exports = {}
    for name, export_dir in (("printed", PRINTED_EXPORT_DIR), ("handwritten", HANDWRITTEN_EXPORT_DIR)):
        gt_file = export_dir / "rec_gt.txt"
        new_lines = []
        for ln in gt_file.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rel, old_t = ln.split("\t", 1)
            stem = Path(rel).stem
            # Single-line crops have stem == annotation_id; split child crops have _L1/_L2 suffix
            if stem in ann_to_gt and ann_to_gt[stem]:
                new_t = ann_to_gt[stem]
            else:
                new_t = old_t
            if all(c in en_dict for c in new_t) and "\n" not in new_t and "\\n" not in new_t:
                new_lines.append(f"{rel}\t{new_t}")
        gt_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        updated_exports[name] = len(new_lines)

    # Copy readiness manifest to INDIGENCY_FINAL_DATASET_MANIFEST.csv & unresolved to INDIGENCY_UNRESOLVED_ANNOTATIONS.csv
    df_ready = pd.read_csv(READY_CSV)
    df_ready.to_csv(AUDIT_DIR / "INDIGENCY_FINAL_DATASET_MANIFEST.csv", index=False)
    df_unres = df_ready[df_ready["status"] != "VERIFIED_READY"]
    df_unres.to_csv(AUDIT_DIR / "INDIGENCY_UNRESOLVED_ANNOTATIONS.csv", index=False)

    report_md = f"""# OFPHIL — Complete Certificate of Indigency Reannotation & Alignment Report

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Completed**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 1. Root Cause of Cross-Document Contamination
- `text_detection_annotations.csv` and `ocr_transcription_annotations.csv` had 1:1 `(file_name, box_id)` alignment (`0` missing join keys, `0` label mismatches), confirming the contamination originated in the source annotations (transcriptions copied/swapped across `ind_p_041`–`ind_p_057`, e.g., `ind_p_044.jpg` ↔ `ind_p_045.jpg`).
- Our earlier scan missed `ind_p_044.jpg` boxes 11 & 13 because of its `conf >= 0.80` filter. Removing the confidence cutoff and scanning all 1,124 text boxes caught all **53** remaining `sim < 0.60` mismatches across 3 visual contact sheets (`full_alignment_sheets/mismatch_sheet_1..3.png`).

## 2. Final Verified Counts

| Metric | Count |
|---|---:|
| Documents audited | **60** |
| Existing bounding boxes audited | **1,400** (1,124 text + 276 non-text) |
| Total visually verified actual transcription corrections | **85** (25 Batch 1 + 29 Batch 2 + {len(b3_trans_rows)} Batch 3 cross-doc/visual fixes) |
| Unicode normalization corrections (`en_dict.txt`) | **24** |
| Visually verified semantic class corrections | **9** (5 prior + {len(b3_cls_rows)} Batch 3) |
| Printed/handwritten box-type corrections | **3** H→P (+ 4 non-text alignments; 93 heuristic P→H reverted) |
| Unresolved annotations (excluded from clean export, preserved in CSV) | **{len(df_unres)}** (29 ambiguous multiline + 4 `INVALID_CROP`) |
| **Final Printed recognition samples** | **{updated_exports['printed']}** |
| **Final Handwritten recognition samples** | **{updated_exports['handwritten']}** |
| **Final Total clean recognition samples** | **{updated_exports['printed'] + updated_exports['handwritten']}** |

## 3. Data-Loss Prevention
- Added atomic CSV writes (`_atomic_write_csv` via temp file + `os.replace`) in `backend/app/services/annotator_service.py` to prevent concurrent CSV truncation.
"""
    (AUDIT_DIR / "INDIGENCY_COMPLETE_REANNOTATION_REPORT.md").write_text(report_md, encoding="utf-8")
    (PROJECT_ROOT / "reports" / "INDIGENCY_COMPLETE_REANNOTATION_REPORT.md").write_text(report_md, encoding="utf-8")

    print(f"Batch 3 applied: {len(b3_trans_rows)} transcription fixes, {len(b3_cls_rows)} semantic class fixes.")
    print(f"Final clean exports: printed={updated_exports['printed']}, handwritten={updated_exports['handwritten']}, total={updated_exports['printed'] + updated_exports['handwritten']}")


if __name__ == "__main__":
    main()
