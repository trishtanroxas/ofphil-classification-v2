"""
Deep OCR-vs-GT Discrepancy Audit, Semantic Class Audit, and Visual Contact-Sheet Generator
for authentic/certificate_of_indigency.

Uses RapidOCR / PaddleOCR to compare every text crop against its current ground_truth_transcription,
identifies genuine transcription errors, semantic class mismatches, and printed-vs-handwritten
verification samples, and renders visual contact sheets for human/agent visual inspection.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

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

TEXT_BOX_TYPES = {"FORM_SECTION", "HANDWRITTEN_ENTRY", "TABLE_CELL"}


def get_fast_ocr():
    try:
        from rapidocr_onnxruntime import RapidOCR
        return "rapidocr", RapidOCR()
    except Exception:
        pass
    try:
        import easyocr
        return "easyocr", easyocr.Reader(["en"], gpu=False, verbose=False)
    except Exception:
        return None, None


def run_ocr(backend: str, engine: Any, crop_bgr: np.ndarray) -> tuple[str, float]:
    from app.services.ocr_reading_order import sort_ocr_detections_reading_order

    ch, cw = crop_bgr.shape[:2]
    work = crop_bgr
    if ch < 32:
        scale = 32.0 / max(1, ch)
        work = cv2.resize(work, (max(1, int(cw * scale)), 32), interpolation=cv2.INTER_CUBIC)
    if backend == "rapidocr":
        res, _ = engine(work)
        if not res:
            return "", 0.0
        combined, avg_conf, _, _ = sort_ocr_detections_reading_order(res)
        return combined, avg_conf
    elif backend == "easyocr":
        res = engine.readtext(work)
        combined, avg_conf, _, _ = sort_ocr_detections_reading_order(res)
        return combined, avg_conf
    return "", 0.0


def norm_for_cmp(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", s.lower())).strip()


def similarity(a: str, b: str) -> float:
    na, nb = norm_for_cmp(a), norm_for_cmp(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def make_contact_sheet(items: List[Dict[str, Any]], out_path: Path, max_items: int = 20) -> None:
    """Render a vertical contact sheet showing crop image + annotation metadata + GT vs OCR."""
    subset = items[:max_items]
    if not subset:
        return
    row_h = 84
    sheet_w = 1100
    sheet = np.full((row_h * len(subset) + 10, sheet_w, 3), 248, dtype=np.uint8)
    for i, it in enumerate(subset):
        y0 = i * row_h + 5
        crop = it["crop"]
        ch, cw = crop.shape[:2]
        scale = min(380.0 / max(1, cw), (row_h - 12) / max(1, ch))
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
        sheet[y0 : y0 + nh, 10 : 10 + nw] = resized
        cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (180, 180, 180), 1)

        meta = f"#{i+1} {it['file_name']} [box {it['box_id']}] {it['label']} ({it['box_type']}) sim={it['sim']:.2f} conf={it['conf']:.2f}"
        gt_line = f"GT : {it['gt'][:90]}"
        ocr_line = f"OCR: {it['ocr'][:90]}"
        cv2.putText(sheet, meta, (405, y0 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (30, 30, 120), 1, cv2.LINE_AA)
        cv2.putText(sheet, gt_line, (405, y0 + 44), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (180, 30, 30), 1, cv2.LINE_AA)
        cv2.putText(sheet, ocr_line, (405, y0 + 68), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 120, 20), 1, cv2.LINE_AA)
        cv2.line(sheet, (0, y0 + row_h - 3), (sheet_w, y0 + row_h - 3), (220, 220, 220), 1)
    cv2.imwrite(str(out_path), sheet)


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    backend, engine = get_fast_ocr()
    print(f"OCR backend: {backend}")
    if engine is None:
        print("ERROR: No OCR backend available.")
        return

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
    ocr_map = {}
    for _, r in df_ocr.iterrows():
        fn = str(r["file_name"])
        if fn in img_map:
            ocr_map[(fn, int(r["box_id"]))] = r

    loaded = {}
    discrepancies: List[Dict[str, Any]] = []
    class_suspects: List[Dict[str, Any]] = []
    p2h_samples: List[Dict[str, Any]] = []

    ttc_path = AUDIT_DIR / "INDIGENCY_TEXT_TYPE_CORRECTIONS.csv"
    p2h_ids = set()
    if ttc_path.exists() and ttc_path.stat().st_size > 0:
        df_ttc = pd.read_csv(ttc_path)
        p2h_ids = set(df_ttc[df_ttc["previous_box_type"] == "FORM_SECTION"]["annotation_id"].astype(str))

    total_text = 0
    for _, row in df_det.iterrows():
        fn = str(row["file_name"])
        if fn not in img_map:
            continue
        bt = str(row["box_type"]).strip()
        if bt not in TEXT_BOX_TYPES:
            continue
        total_text += 1
        box_id = int(row["box_id"])
        ann_id = str(row["annotation_id"])
        label = str(row["label_name"]).strip()
        orow = ocr_map.get((fn, box_id))
        gt = "" if (orow is None or pd.isna(orow["ground_truth_transcription"])) else str(orow["ground_truth_transcription"])

        if fn not in loaded:
            loaded[fn] = cv2.imread(str(img_map[fn]))
        img = loaded[fn]
        ih, iw = img.shape[:2]
        x, y = max(0, int(row["bbox_x"])), max(0, int(row["bbox_y"]))
        x2, y2 = min(iw, x + max(1, int(row["bbox_width"]))), min(ih, y + max(1, int(row["bbox_height"])))
        if x2 <= x or y2 <= y:
            continue
        crop = img[y:y2, x:x2]

        pred_text, conf = run_ocr(backend, engine, crop)
        sim = similarity(gt, pred_text)

        rec = {
            "file_name": fn,
            "annotation_id": ann_id,
            "box_id": box_id,
            "label": label,
            "box_type": bt,
            "gt": gt,
            "ocr": pred_text,
            "sim": round(sim, 3),
            "conf": round(conf, 3),
            "crop": crop,
        }

        if ann_id in p2h_ids and len(p2h_samples) < 20:
            p2h_samples.append(rec)

        # Flag high-confidence OCR discrepancy against GT
        if conf >= 0.80 and sim < 0.85 and pred_text.strip():
            discrepancies.append(rec)

        # Semantic class sanity checks
        gt_low = gt.lower()
        if label == "signatory_name" and any(k in gt_low for k in ("punong barangay", "barangay captain", "secretary", "kagawad", "officer")):
            class_suspects.append({**rec, "suspect_reason": "signatory_name contains title text -> signatory_title?"})
        elif label == "signatory_title" and any(k in gt_low for k in ("hon.", "mr.", "ms.", "mrs.")):
            class_suspects.append({**rec, "suspect_reason": "signatory_title contains honorific -> signatory_name?"})

    discrepancies.sort(key=lambda d: (d["sim"], -d["conf"]))
    print(f"Total text crops scanned with {backend}: {total_text}")
    print(f"High-confidence OCR-vs-GT discrepancies (conf>=0.80, sim<0.85): {len(discrepancies)}")
    print(f"Semantic class suspects: {len(class_suspects)}")

    # Save CSV without crop arrays
    pd.DataFrame([{k: v for k, v in d.items() if k != "crop"} for d in discrepancies]).to_csv(
        AUDIT_DIR / "indigency_ocr_discrepancy_candidates.csv", index=False
    )
    pd.DataFrame([{k: v for k, v in d.items() if k != "crop"} for d in class_suspects]).to_csv(
        AUDIT_DIR / "indigency_class_suspects.csv", index=False
    )

    make_contact_sheet(discrepancies, PREVIEW_DIR / "discrepancy_top20.png", max_items=20)
    make_contact_sheet(p2h_samples, PREVIEW_DIR / "printed_to_handwritten_sample20.png", max_items=20)
    make_contact_sheet(class_suspects, PREVIEW_DIR / "semantic_class_suspects.png", max_items=20)
    print("Contact sheets saved to:", PREVIEW_DIR)


if __name__ == "__main__":
    main()
