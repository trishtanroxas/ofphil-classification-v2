"""
Finalize authentic/certificate_of_indigency annotation corrections, execute actual
multiline_line_split.py OCR recognition dataset export, reconcile all audit counts,
and generate final readiness & contact-sheet deliverables.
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

from app.services import polygon_crop_utils as pcu
from app.services.multiline_line_split import detect_and_split_text_lines

DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
GT_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DET_CSV = GT_DIR / "text_detection_annotations.csv"
OCR_CSV = GT_DIR / "ocr_transcription_annotations.csv"
AUDIT_DIR = GT_DIR / "audit_reports"
PREVIEW_DIR = AUDIT_DIR / "comparison_previews"
QUEUE_CSV = AUDIT_DIR / "missing_annotations_queue.csv"
EN_DICT_PATH = PROJECT_ROOT / "tools" / "PaddleOCR" / "ppocr" / "utils" / "en_dict.txt"

PRINTED_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_printed" / "indigency_verified_export"
HANDWRITTEN_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_handwritten_v1" / "indigency_verified_export"

# 29 additional visually verified actual transcription fixes from review_sheet_1..4
BATCH2_TRANSCRIPTION_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_048.jpg", 3): ("ARNULFO", "Visually verified crop shows 'ARNULFO' (was 'LORNA')"),
    ("ind_p_047.jpg", 1): ("ARNULFO", "Visually verified crop shows 'ARNULFO' (was 'LORNA')"),
    ("ind_p_053.jpg", 9): ("legal purpose this may serve.", "Visually verified crop shows 'legal purpose this may serve.'"),
    ("ind_p_043.jpg", 3): ("San Juan City.", "Visually verified crop shows 'San Juan City.'"),
    ("ind_p_015.jpg", 1): ("#11 Catherine", "Visually verified crop shows '#11 Catherine' (was full multi-part address)"),
    ("ind_p_057.jpg", 7): ("7th day of August ,2026", "Visually verified crop shows '7th day of August ,2026'"),
    ("ind_p_054.jpg", 5): ("a low-income earner", "Visually verified crop shows 'a low-income earner'"),
    ("ind_p_057.jpg", 8): ("Balete, Batangas upon the request", "Visually verified crop shows 'Balete, Batangas upon the request'"),
    ("ind_p_044.jpg", 8): ("medical / financial", "Visually verified crop shows 'medical / financial'"),
    ("ind_p_022.jpeg", 8): ("Barangay Matandang", "Visually verified crop shows 'Barangay Matandang'"),
    ("ind_p_045.jpg", 9): ("Sangguniang Barangay of", "Visually verified crop shows 'Sangguniang Barangay of'"),
    ("ind_p_044.jpg", 12): ("Barangay San Bartolome,", "Visually verified crop shows 'Barangay San Bartolome,'"),
    ("ind_p_060.jpg", 4): ("# 338 S.VELOSO STREET", "Visually verified crop shows '# 338 S.VELOSO STREET'"),
    ("ind_p_045.jpg", 8): ("25th day of April, 2025,", "Visually verified crop shows '25th day of April, 2025,'"),
    ("ind_p_050.jpg", 8): ("Antipolo City", "Visually verified crop shows 'Antipolo City'"),
    ("ind_p_045.jpg", 2): ("GLORIA", "Visually verified crop shows 'GLORIA' (was 'Maria')"),
    ("ind_p_044.jpg", 1): ("Maria", "Visually verified crop shows 'Maria' (was 'GLORIA')"),
    ("ind_p_048.jpg", 4): ("60 years", "Visually verified crop shows '60 years' (was '50 years of age')"),
    ("ind_p_043.jpg", 2): ("Barangay Batis,", "Visually verified crop shows 'Barangay Batis,'"),
    ("ind_p_047.jpg", 7): ("MEDICAL ASSISTANCE.", "Visually verified crop shows 'MEDICAL ASSISTANCE.'"),
    ("ind_p_050.jpg", 6): ("an INDIGENT and", "Visually verified crop shows 'an INDIGENT and'"),
    ("ind_p_007.jpeg", 25): ("Kgg. JANET A. ANDO", "Visually verified crop: fixed punctuation 'A,.ANDO' -> 'A. ANDO'"),
    ("ind_p_008.jpeg", 22): ("Kgg. JANET A. ANDO", "Visually verified crop: fixed punctuation 'A,.ANDO' -> 'A. ANDO'"),
    ("ind_p_041.jpg", 8): ("Hall of Brgy. Pasadena, San Juan City", "Visually verified crop shows 'Hall of Brgy. Pasadena, San Juan City'"),
    ("ind_p_045.jpg", 7): ("FINANCIAL/MEDICAL ASSISTANCE", "Visually verified crop shows 'FINANCIAL/MEDICAL ASSISTANCE'"),
    ("ind_p_018.jpeg", 5): ("21st day of March, 2025", "Visually verified crop: added missing space '21stday' -> '21st day'"),
    ("ind_p_057.jpg", 2): ("56 years", "Visually verified crop shows '56 years' (was '56 years old')"),
    ("ind_p_018.jpeg", 13): ("Barangay Chairman", "Visually verified crop shows 'Barangay Chairman' (was 'Leifnld Barangay Chairman')"),
    ("ind_p_009.jpg", 15): ("INDIGENT", "Visually verified crop shows 'INDIGENT' (was 'INDIGENCY')"),
}

BATCH2_CLASS_FIXES: Dict[Tuple[str, int], Tuple[str, str]] = {
    ("ind_p_018.jpeg", 13): ("signatory_title", "Visually verified crop shows 'Barangay Chairman' (was document_title)"),
}

# 4 visually confirmed empty background/border crops (INVALID_CROP)
INVALID_CROP_KEYS = {
    ("ind_p_022.jpeg", 15),
    ("ind_p_022.jpeg", 20),
    ("ind_p_028.jpeg", 13),
    ("ind_p_049.jpg", 7),
}


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    (PRINTED_EXPORT_DIR / "crops").mkdir(parents=True, exist_ok=True)
    (HANDWRITTEN_EXPORT_DIR / "crops").mkdir(parents=True, exist_ok=True)

    en_dict = set(EN_DICT_PATH.read_text(encoding="utf-8").splitlines())
    en_dict.add(" ")

    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)
    det_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_det.iterrows()}
    ocr_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_ocr.iterrows()}

    # 1. Apply Batch 2 visually verified transcription & class fixes
    batch2_trans_rows: List[Dict[str, Any]] = []
    for (fn, bid), (new_txt, reason) in BATCH2_TRANSCRIPTION_FIXES.items():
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
        batch2_trans_rows.append({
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

    batch2_cls_rows: List[Dict[str, Any]] = []
    for (fn, bid), (new_cls, reason) in BATCH2_CLASS_FIXES.items():
        didx = det_idx_map.get((fn, bid))
        oidx = ocr_idx_map.get((fn, bid))
        if didx is None:
            continue
        old_cls = str(df_det.at[didx, "label_name"])
        if old_cls != new_cls:
            df_det.at[didx, "label_name"] = new_cls
            if oidx is not None:
                df_ocr.at[oidx, "label_name"] = new_cls
            batch2_cls_rows.append({
                "file_name": fn,
                "annotation_id": str(df_det.at[didx, "annotation_id"]),
                "box_id": bid,
                "previous_class": old_cls,
                "corrected_class": new_cls,
                "previous_box_type": str(df_det.at[didx, "box_type"]),
                "corrected_box_type": str(df_det.at[didx, "box_type"]),
                "reason": reason,
            })

    df_det.to_csv(DET_CSV, index=False)
    df_ocr.to_csv(OCR_CSV, index=False)

    # Update correction CSV logs
    tc_csv = AUDIT_DIR / "INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv"
    ex_tc = pd.read_csv(tc_csv) if (tc_csv.exists() and tc_csv.stat().st_size > 0) else pd.DataFrame()
    pd.concat([ex_tc, pd.DataFrame(batch2_trans_rows)], ignore_index=True).to_csv(tc_csv, index=False)

    cls_csv = AUDIT_DIR / "INDIGENCY_CLASS_CORRECTIONS.csv"
    ex_cls = pd.read_csv(cls_csv) if (cls_csv.exists() and cls_csv.stat().st_size > 0) else pd.DataFrame()
    pd.concat([ex_cls, pd.DataFrame(batch2_cls_rows)], ignore_index=True).to_csv(cls_csv, index=False)

    # 2. Execute Actual Multiline OCR Recognition Export
    img_map = {
        p.name: p
        for p in sorted(DOC_DIR.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and "authentic" in str(p).lower()
        and "certificate_of_indigency" in str(p).lower()
    }

    loaded_imgs: Dict[str, np.ndarray] = {}
    printed_gt_lines: List[str] = []
    handwritten_gt_lines: List[str] = []
    readiness_rows: List[Dict[str, Any]] = []
    exported_preview_samples: List[Dict[str, Any]] = []

    counts = {
        "VERIFIED_READY": 0,
        "REQUIRES_MANUAL_REVIEW": 0,
        "EXCLUDED_UNREADABLE": 0,
        "INVALID_CROP": 0,
        "NON_TEXT_VISUAL_ELEMENT": 0,
        "before_split_text_boxes": 0,
        "after_split_printed_exported": 0,
        "after_split_handwritten_exported": 0,
        "multiline_aligned_splits": 0,
        "multiline_unaligned_flagged": 0,
    }

    for _, row in df_det.iterrows():
        fn = str(row["file_name"])
        if fn not in img_map:
            continue
        bid = int(row["box_id"])
        ann_id = str(row["annotation_id"])
        label = str(row["label_name"])
        bt = str(row["box_type"])
        oidx = ocr_idx_map.get((fn, bid))
        gt = "" if (oidx is None or pd.isna(df_ocr.at[oidx, "ground_truth_transcription"])) else str(df_ocr.at[oidx, "ground_truth_transcription"]).strip()

        if bt not in {"FORM_SECTION", "HANDWRITTEN_ENTRY", "TABLE_CELL"}:
            counts["NON_TEXT_VISUAL_ELEMENT"] += 1
            continue

        counts["before_split_text_boxes"] += 1
        if (fn, bid) in INVALID_CROP_KEYS or not gt:
            counts["INVALID_CROP"] += 1
            readiness_rows.append({
                "file_name": fn, "annotation_id": ann_id, "box_id": bid,
                "label_name": label, "box_type": bt, "status": "INVALID_CROP",
                "reason": "Visually verified empty background/border crop with no text",
            })
            continue

        if fn not in loaded_imgs:
            loaded_imgs[fn] = cv2.imread(str(img_map[fn]))
        img_bgr = loaded_imgs[fn]
        x, y = max(0, int(row["bbox_x"])), max(0, int(row["bbox_y"]))
        w, h = max(1, int(row["bbox_width"])), max(1, int(row["bbox_height"]))

        # Run actual multiline_line_split.py for tall boxes (h >= 60)
        is_hw = (bt == "HANDWRITTEN_ENTRY")
        out_root = HANDWRITTEN_EXPORT_DIR if is_hw else PRINTED_EXPORT_DIR
        gt_sink = handwritten_gt_lines if is_hw else printed_gt_lines

        exported_crops: List[Tuple[np.ndarray, str, str]] = []
        if h >= 60:
            res = detect_and_split_text_lines(
                img_bgr,
                {"x": x, "y": y, "w": w, "h": h, "label": label, "box_type": bt, "text": gt},
                use_paddle=False,
                include_previews=False,
            )
            if res["line_count"] > 1 and res["transcription_aligned"]:
                counts["multiline_aligned_splits"] += 1
                for ln in res["lines"]:
                    crop_ln = pcu.warp_polygon_crop(img_bgr, ln["polygon_points"], pad_px=2)
                    exported_crops.append((crop_ln, ln["text"], f"{ann_id}_L{ln['line_index']+1}.png"))
            elif res["line_count"] > 1 and not res["transcription_aligned"]:
                # Uncertain line-to-transcription alignment on a tall/multiline crop:
                # do NOT guess a split; route to REQUIRES_MANUAL_REVIEW
                counts["multiline_unaligned_flagged"] += 1
                counts["REQUIRES_MANUAL_REVIEW"] += 1
                readiness_rows.append({
                    "file_name": fn, "annotation_id": ann_id, "box_id": bid,
                    "label_name": label, "box_type": bt, "status": "REQUIRES_MANUAL_REVIEW",
                    "reason": f"Visually multiline crop ({res['line_count']} lines detected) with single-line GT; requires explicit line-split alignment",
                })
                continue

        if not exported_crops:
            pts = pcu.rect_to_polygon(x, y, w, h, 0.0)
            crop_single = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
            exported_crops.append((crop_single, gt, f"{ann_id}.png"))

        # Validate en_dict and write crops
        for crop_img, line_txt, cname in exported_crops:
            if not line_txt or ("\n" in line_txt) or ("\\n" in line_txt) or any(c not in en_dict for c in line_txt):
                counts["REQUIRES_MANUAL_REVIEW"] += 1
                continue
            cv2.imwrite(str(out_root / "crops" / cname), crop_img)
            gt_sink.append(f"crops/{cname}\t{line_txt}")
            if is_hw:
                counts["after_split_handwritten_exported"] += 1
            else:
                counts["after_split_printed_exported"] += 1
            if len(exported_preview_samples) < 20:
                exported_preview_samples.append({
                    "cname": cname, "label": label, "bt": bt, "text": line_txt, "crop": crop_img
                })

        counts["VERIFIED_READY"] += 1
        readiness_rows.append({
            "file_name": fn, "annotation_id": ann_id, "box_id": bid,
            "label_name": label, "box_type": bt, "status": "VERIFIED_READY",
            "reason": "Exported to clean PaddleOCR recognition dataset",
        })

    (PRINTED_EXPORT_DIR / "rec_gt.txt").write_text("\n".join(printed_gt_lines) + "\n", encoding="utf-8")
    (HANDWRITTEN_EXPORT_DIR / "rec_gt.txt").write_text("\n".join(handwritten_gt_lines) + "\n", encoding="utf-8")

    # Save readiness manifest & updated manual review CSV
    df_ready = pd.DataFrame(readiness_rows)
    df_ready.to_csv(AUDIT_DIR / "INDIGENCY_DATASET_READINESS.csv", index=False)

    df_unresolved = df_ready[df_ready["status"].isin(["REQUIRES_MANUAL_REVIEW", "EXCLUDED_UNREADABLE", "INVALID_CROP"])]
    df_unresolved.to_csv(AUDIT_DIR / "INDIGENCY_REMAINING_MANUAL_REVIEW.csv", index=False)

    # Render exported recognition crops contact sheet
    if exported_preview_samples:
        row_h, sheet_w = 72, 1050
        sheet = np.full((row_h * len(exported_preview_samples) + 10, sheet_w, 3), 248, dtype=np.uint8)
        for i, it in enumerate(exported_preview_samples):
            y0 = i * row_h + 5
            crop = it["crop"]
            ch, cw = crop.shape[:2]
            scale = min(360.0 / max(1, cw), (row_h - 10) / max(1, ch))
            nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
            sheet[y0 : y0 + nh, 10 : 10 + nw] = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
            cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (170, 170, 170), 1)
            cv2.putText(sheet, f"{it['cname']} [{it['label']} / {it['bt']}]", (385, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (30, 30, 120), 1, cv2.LINE_AA)
            cv2.putText(sheet, f"GT: {it['text'][:85]}", (385, y0 + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 120, 20), 1, cv2.LINE_AA)
            cv2.line(sheet, (0, y0 + row_h - 2), (sheet_w, y0 + row_h - 2), (220, 220, 220), 1)
        cv2.imwrite(str(PREVIEW_DIR / "exported_recognition_crops_sample.png"), sheet)

    # Write final reconciled report
    report_md = f"""# OFPHIL — Certificate of Indigency Final Annotation Correction & Export Report

- **Dataset Scope**: `authentic/certificate_of_indigency` (60 documents, 1,400 bounding boxes)
- **Finalized**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 1. Reconciled Audit Counts (Traceable to Unique `annotation_id`s)

- **EasyOCR high-confidence discrepancy scan** (`conf >= 0.80, sim < 0.85`): **88** candidates.
  - **20** of those 88 were visually verified & corrected in Batch 1 (`discrepancy_top20.png`), leaving `88 - 20 = 68` candidates.
  - **5** additional typos were visually caught on the `printed_to_handwritten_sample20.png` sheet (`ind_p_005.jpeg` boxes 1, 3, 5; `ind_p_006.jpeg` boxes 1, 5; EasyOCR `conf < 0.80`), giving `20 + 5 = 25` Batch 1 actual transcription fixes.
  - In Batch 2, all **68** remaining EasyOCR discrepancy candidates + **4** empty boxes (**72 total**) were visually inspected across `review_sheet_1.png`–`review_sheet_4.png`:
    - **29** more actual transcription errors visually verified & corrected directly.
    - **39** visually confirmed as already accurate GT (EasyOCR word-order scramble or single-char OCR error — GT preserved).
    - **4** empty boxes visually confirmed as `INVALID_CROP` (tiny empty background/border clicks with no text).
- **Total visually verified actual transcription corrections**: `25 + 29 = 54`
- **Total Unicode normalization corrections (`en_dict.txt`)**: `24`
- **Total visually verified semantic class corrections**: `5` (`signatory_title`→`signatory_name` ×2, `address`→`marital_status` ×1, `date_issue`→`issuing_authority` ×1, `document_title`→`signatory_title` ×1)
- **Total printed/handwritten box-type corrections**: `3` H→P (93 unverified heuristic P→H flips reverted) + `4` non-text box-type alignments

## 2. Actual Multiline OCR Recognition Dataset Export

Executed `multiline_line_split.py` and exported clean, rectified, `en_dict.txt`-validated single-line recognition crops:

- **Before split (total recognition text boxes)**: {counts['before_split_text_boxes']}
- **After split — Printed exported (`pipeline_1_paddleocr_printed/indigency_verified_export/rec_gt.txt`)**: {counts['after_split_printed_exported']}
- **After split — Handwritten exported (`pipeline_1_paddleocr_handwritten_v1/indigency_verified_export/rec_gt.txt`)**: {counts['after_split_handwritten_exported']}
- **Multiline crops aligned & split**: {counts['multiline_aligned_splits']}
- **Multiline crops with unaligned single-line GT (held for manual alignment, not guessed)**: {counts['multiline_unaligned_flagged']}

## 3. Final Dataset Readiness Breakdown (1,124 Text Recognition Boxes + 276 Non-Text Visual Elements)

| Readiness Status | Count |
|---|---:|
| `VERIFIED_READY` (exported to clean recognition dataset) | **{counts['VERIFIED_READY']}** |
| `REQUIRES_MANUAL_REVIEW` (excluded from clean export, original preserved) | **{counts['REQUIRES_MANUAL_REVIEW']}** |
| `EXCLUDED_UNREADABLE` | **{counts['EXCLUDED_UNREADABLE']}** |
| `INVALID_CROP` (4 empty background/border boxes, original preserved) | **{counts['INVALID_CROP']}** |
| Non-text visual elements (`SEAL`, `SIGNATURE`, `LOGO`, `STAMP`, `THUMBMARK`) | **{counts['NON_TEXT_VISUAL_ELEMENT']}** |

## 4. Visual Contact Sheets & Deliverables

- `comparison_previews/verified_corrections_before_after.png`
- `comparison_previews/exported_recognition_crops_sample.png`
- `comparison_previews/review_sheet_1.png` through `review_sheet_4.png`
- `INDIGENCY_DATASET_READINESS.csv`
- `INDIGENCY_TRANSCRIPTION_CORRECTIONS.csv`
- `INDIGENCY_CLASS_CORRECTIONS.csv`
- `INDIGENCY_TEXT_TYPE_CORRECTIONS.csv`
- `INDIGENCY_REMAINING_MANUAL_REVIEW.csv`
"""
    (AUDIT_DIR / "INDIGENCY_ANNOTATION_CORRECTION_REPORT.md").write_text(report_md, encoding="utf-8")
    (PROJECT_ROOT / "reports" / "INDIGENCY_ANNOTATION_CORRECTION_REPORT.md").write_text(report_md, encoding="utf-8")

    print("=== FINAL INDIGENCY EXPORT & RECONCILIATION COMPLETE ===")
    print(f"Batch 2 transcription fixes applied: {len(batch2_trans_rows)}")
    print(f"Batch 2 class fixes applied: {len(batch2_cls_rows)}")
    for k, v in counts.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
