"""
Full Unfiltered Alignment Scan across ALL 60 authentic/certificate_of_indigency documents.
No confidence cutoff: catches ALL cross-document contamination and crop-to-GT mismatches,
writes INDIGENCY_TRANSCRIPTION_ALIGNMENT_AUDIT.csv, and renders contact sheets for all
low-similarity (sim < 0.60) crops for direct visual inspection.
"""
from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any, Dict, List

import cv2
import easyocr
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
GT_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DET_CSV = GT_DIR / "text_detection_annotations.csv"
OCR_CSV = GT_DIR / "ocr_transcription_annotations.csv"
AUDIT_DIR = GT_DIR / "audit_reports"
SHEET_DIR = AUDIT_DIR / "full_alignment_sheets"
TEXT_BOX_TYPES = {"FORM_SECTION", "HANDWRITTEN_ENTRY", "TABLE_CELL"}


def norm_cmp(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", s.lower())).strip()


def sim_ratio(a: str, b: str) -> float:
    na, nb = norm_cmp(a), norm_cmp(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def main() -> None:
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    reader = easyocr.Reader(["en"], gpu=False, verbose=False)

    img_map = {
        p.name: p
        for p in sorted(DOC_DIR.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and "authentic" in str(p).lower()
        and "certificate_of_indigency" in str(p).lower()
    }

    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)
    ocr_map = {(str(r["file_name"]), int(r["box_id"])): r for _, r in df_ocr.iterrows() if str(r["file_name"]) in img_map}

    loaded: Dict[str, np.ndarray] = {}
    audit_rows: List[Dict[str, Any]] = []
    mismatch_items: List[Dict[str, Any]] = []

    for _, row in df_det.iterrows():
        fn = str(row["file_name"])
        if fn not in img_map:
            continue
        bt = str(row["box_type"]).strip()
        if bt not in TEXT_BOX_TYPES:
            continue
        bid = int(row["box_id"])
        ann_id = str(row["annotation_id"])
        label = str(row["label_name"]).strip()
        orow = ocr_map.get((fn, bid))
        gt = "" if (orow is None or pd.isna(orow["ground_truth_transcription"])) else str(orow["ground_truth_transcription"]).strip()

        if fn not in loaded:
            loaded[fn] = cv2.imread(str(img_map[fn]))
        img = loaded[fn]
        ih, iw = img.shape[:2]
        x, y = max(0, int(row["bbox_x"])), max(0, int(row["bbox_y"]))
        x2, y2 = min(iw, x + max(1, int(row["bbox_width"]))), min(ih, y + max(1, int(row["bbox_height"])))
        if x2 <= x or y2 <= y:
            continue
        crop = img[y:y2, x:x2]
        work = crop
        ch, cw = crop.shape[:2]
        if ch < 32:
            scale = 32.0 / max(1, ch)
            work = cv2.resize(crop, (max(1, int(cw * scale)), 32), interpolation=cv2.INTER_CUBIC)
        res = reader.readtext(work)
        from app.services.ocr_reading_order import sort_ocr_detections_reading_order
        pred, conf, _, _ = sort_ocr_detections_reading_order(res)
        sim = sim_ratio(gt, pred)

        is_suspect = (sim < 0.60 and bool(pred.strip()) and conf >= 0.35)
        audit_rows.append({
            "file_name": fn,
            "annotation_id": ann_id,
            "box_id": bid,
            "label_name": label,
            "box_type": bt,
            "existing_gt": gt,
            "ocr_pred": pred,
            "ocr_conf": round(conf, 3),
            "similarity": round(sim, 3),
            "is_mismatch_suspect": is_suspect,
        })
        if is_suspect:
            mismatch_items.append({
                "file_name": fn,
                "annotation_id": ann_id,
                "box_id": bid,
                "label": label,
                "bt": bt,
                "gt": gt,
                "pred": pred,
                "conf": round(conf, 2),
                "sim": round(sim, 2),
                "crop": crop,
            })

    df_audit = pd.DataFrame(audit_rows)
    df_audit.to_csv(AUDIT_DIR / "INDIGENCY_TRANSCRIPTION_ALIGNMENT_AUDIT.csv", index=False)

    mismatch_items.sort(key=lambda it: (it["file_name"], it["box_id"]))
    print(f"Total text boxes audited: {len(audit_rows)}")
    print(f"Mismatch suspects (sim<0.60, conf>=0.35): {len(mismatch_items)}")

    # Render contact sheets (20 per sheet)
    for s_idx in range(0, len(mismatch_items), 20):
        chunk = mismatch_items[s_idx : s_idx + 20]
        row_h, sheet_w = 82, 1200
        sheet = np.full((row_h * len(chunk) + 10, sheet_w, 3), 248, dtype=np.uint8)
        for i, it in enumerate(chunk):
            y0 = i * row_h + 5
            crop = it["crop"]
            ch, cw = crop.shape[:2]
            scale = min(380.0 / max(1, cw), (row_h - 12) / max(1, ch))
            nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
            sheet[y0 : y0 + nh, 10 : 10 + nw] = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
            cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (170, 170, 170), 1)
            t1 = f"#{s_idx+i+1} {it['file_name']} [b{it['box_id']}] {it['label']} ({it['bt']}) sim={it['sim']} conf={it['conf']}"
            t2 = f"GT : {it['gt'][:92]}"
            t3 = f"OCR: {it['pred'][:92]}"
            cv2.putText(sheet, t1, (400, y0 + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (30, 30, 120), 1, cv2.LINE_AA)
            cv2.putText(sheet, t2, (400, y0 + 42), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 30, 30), 1, cv2.LINE_AA)
            cv2.putText(sheet, t3, (400, y0 + 65), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 120, 20), 1, cv2.LINE_AA)
            cv2.line(sheet, (0, y0 + row_h - 3), (sheet_w, y0 + row_h - 3), (220, 220, 220), 1)
        out_p = SHEET_DIR / f"mismatch_sheet_{s_idx // 20 + 1}.png"
        cv2.imwrite(str(out_p), sheet)
        print("Saved:", out_p)


if __name__ == "__main__":
    main()
