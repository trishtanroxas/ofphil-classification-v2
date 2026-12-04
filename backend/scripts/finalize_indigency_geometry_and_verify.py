"""
Apply targeted bounding-box geometry fixes (#41, #46) and clean-export exclusions
for occluded/faded/clipped crops (#11, #13, #18, #32, #51), refresh recognition
exports, and generate post-correction + unflagged independent verification sheet.
"""
from __future__ import annotations

import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
from app.services import polygon_crop_utils as pcu

DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
GT_DIR = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
DET_CSV = GT_DIR / "text_detection_annotations.csv"
OCR_CSV = GT_DIR / "ocr_transcription_annotations.csv"
AUDIT_DIR = GT_DIR / "audit_reports"
SHEET_DIR = AUDIT_DIR / "full_alignment_sheets"
READY_CSV = AUDIT_DIR / "INDIGENCY_DATASET_READINESS.csv"
MANIFEST_CSV = AUDIT_DIR / "INDIGENCY_FINAL_DATASET_MANIFEST.csv"

PRINTED_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_printed" / "indigency_verified_export"
HANDWRITTEN_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_handwritten_v1" / "indigency_verified_export"

# Targeted geometry trim (dy_frac, dh_frac) to remove top-edge unrelated text bleed
GEOMETRY_FIXES: Dict[Tuple[str, int], Tuple[float, float, str]] = {
    ("ind_p_050.jpg", 5): (0.18, -0.18, "Trimmed top 18% to remove unrelated 'ALDWIN N. MONTEMAR' bleed above address"),
    ("ind_p_052.jpg", 5): (0.10, -0.10, "Trimmed top 10% to remove top-edge line bleed above 'Barangay Batasan Hills,'"),
}

# Occluded / heavily overlapped / severely faded crops excluded from clean OCR training (original boxes preserved)
EXCLUDED_UNREADABLE_KEYS: Dict[Tuple[str, int], str] = {
    ("ind_p_014.jpeg", 53): "Clipped handwritten remark with overlapping lines above and below",
    ("ind_p_017.jpeg", 20): "Severely clipped/unreadable handwritten remark",
    ("ind_p_024.jpeg", 15): "Heavy dark official seal stamp occluding middle of 'Punong Barangay'",
    ("ind_p_044.jpg", 19): "Heavy ink signature + 'Punong Barangay' overlap on 'RIZZA R. PASCUAL'",
    ("ind_p_058.jpg", 5): "Severely faded/washed-out print ('11th day of August 2026')",
}


def atomic_write_csv(df: pd.DataFrame, target: Path) -> None:
    tmp = target.parent / f".{target.name}.tmp.{os.getpid()}.{int(time.time() * 1000)}"
    df.to_csv(tmp, index=False)
    os.replace(tmp, target)


def main() -> None:
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)
    df_ready = pd.read_csv(READY_CSV)

    img_map = {
        p.name: p
        for p in sorted(DOC_DIR.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and "authentic" in str(p).lower()
        and "certificate_of_indigency" in str(p).lower()
    }

    det_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_det.iterrows()}
    ocr_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_ocr.iterrows()}
    ready_idx_map = {(str(r["file_name"]), int(r["box_id"])): idx for idx, r in df_ready.iterrows()}

    # 1. Apply geometry fixes & re-crop exported PNGs
    bbox_corr_rows: List[Dict[str, Any]] = []
    for (fn, bid), (dy_f, dh_f, reason) in GEOMETRY_FIXES.items():
        didx = det_idx_map.get((fn, bid))
        if didx is None:
            continue
        ox, oy = int(df_det.at[didx, "bbox_x"]), int(df_det.at[didx, "bbox_y"])
        ow, oh = int(df_det.at[didx, "bbox_width"]), int(df_det.at[didx, "bbox_height"])
        dy = int(round(oh * dy_f))
        nh = max(12, oh + int(round(oh * dh_f)))
        ny = oy + dy
        df_det.at[didx, "bbox_y"] = ny
        df_det.at[didx, "bbox_height"] = nh

        ann_id = str(df_det.at[didx, "annotation_id"])
        bbox_corr_rows.append({
            "file_name": fn, "annotation_id": ann_id, "box_id": bid,
            "old_x": ox, "old_y": oy, "old_w": ow, "old_h": oh,
            "new_x": ox, "new_y": ny, "new_w": ow, "new_h": nh,
            "reason": reason,
        })
        # Re-export tightened crop PNG
        if fn in img_map:
            img = cv2.imread(str(img_map[fn]))
            crop = pcu.warp_polygon_crop(img, pcu.rect_to_polygon(ox, ny, ow, nh, 0.0), pad_px=2)
            crop_p = PRINTED_EXPORT_DIR / "crops" / f"{ann_id}.png"
            if crop_p.exists():
                cv2.imwrite(str(crop_p), crop)

    atomic_write_csv(df_det, DET_CSV)
    pd.DataFrame(bbox_corr_rows).to_csv(AUDIT_DIR / "INDIGENCY_BOUNDING_BOX_CORRECTIONS.csv", index=False)

    # 2. Mark occluded/faded/clipped crops as EXCLUDED_UNREADABLE in readiness manifest & remove from clean rec_gt.txt
    excluded_ann_ids = set()
    for (fn, bid), reason in EXCLUDED_UNREADABLE_KEYS.items():
        didx = det_idx_map.get((fn, bid))
        ridx = ready_idx_map.get((fn, bid))
        if didx is not None:
            excluded_ann_ids.add(str(df_det.at[didx, "annotation_id"]))
        if ridx is not None:
            df_ready.at[ridx, "status"] = "EXCLUDED_UNREADABLE"
            df_ready.at[ridx, "reason"] = reason

    df_ready.to_csv(READY_CSV, index=False)
    df_ready.to_csv(MANIFEST_CSV, index=False)
    df_ready[df_ready["status"] != "VERIFIED_READY"].to_csv(AUDIT_DIR / "INDIGENCY_UNRESOLVED_ANNOTATIONS.csv", index=False)

    final_counts = {}
    for name, export_dir in (("printed", PRINTED_EXPORT_DIR), ("handwritten", HANDWRITTEN_EXPORT_DIR)):
        gt_file = export_dir / "rec_gt.txt"
        kept = []
        for ln in gt_file.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rel = ln.split("\t", 1)[0]
            stem = Path(rel).stem
            base_id = stem.rsplit("_L", 1)[0] if "_L" in stem else stem
            if base_id in excluded_ann_ids:
                continue
            kept.append(ln)
        gt_file.write_text("\n".join(kept) + "\n", encoding="utf-8")
        final_counts[name] = len(kept)

    # 3. Render Post-Correction + Unflagged Independent Verification Sheet (20 items)
    key_samples = [
        ("ind_p_050.jpg", 5, "GEOM+TRANS FIXED"),
        ("ind_p_052.jpg", 5, "GEOM FIXED"),
        ("ind_p_044.jpg", 11, "CROSS-DOC FIXED"),
        ("ind_p_044.jpg", 13, "CROSS-DOC FIXED"),
        ("ind_p_045.jpg", 10, "CROSS-DOC FIXED"),
        ("ind_p_054.jpg", 1, "CLASS+TRANS FIXED"),
        ("ind_p_054.jpg", 2, "CLASS+TRANS FIXED"),
        ("ind_p_018.jpeg", 40, "CLASS+TRANS FIXED"),
    ]
    # Add 12 random unflagged VERIFIED_READY records across different documents
    rng = random.Random(42)
    ready_ok = df_ready[df_ready["status"] == "VERIFIED_READY"]
    seen_docs = {k[0] for k in key_samples}
    unflagged_pool = []
    for _, r in ready_ok.iterrows():
        fn = str(r["file_name"])
        if fn not in seen_docs:
            unflagged_pool.append((fn, int(r["box_id"]), "UNFLAGGED RANDOM CHECK"))
            seen_docs.add(fn)
    rng.shuffle(unflagged_pool)
    sheet_keys = key_samples + unflagged_pool[:12]

    loaded: Dict[str, np.ndarray] = {}
    row_h, sheet_w = 78, 1180
    sheet = np.full((row_h * len(sheet_keys) + 10, sheet_w, 3), 248, dtype=np.uint8)
    for i, (fn, bid, tag) in enumerate(sheet_keys):
        didx = det_idx_map.get((fn, bid))
        oidx = ocr_idx_map.get((fn, bid))
        if didx is None or oidx is None or fn not in img_map:
            continue
        if fn not in loaded:
            loaded[fn] = cv2.imread(str(img_map[fn]))
        img = loaded[fn]
        ih, iw = img.shape[:2]
        x, y = max(0, int(df_det.at[didx, "bbox_x"])), max(0, int(df_det.at[didx, "bbox_y"]))
        x2, y2 = min(iw, x + max(1, int(df_det.at[didx, "bbox_width"]))), min(ih, y + max(1, int(df_det.at[didx, "bbox_height"])))
        crop = img[y:y2, x:x2]
        y0 = i * row_h + 5
        ch, cw = crop.shape[:2]
        scale = min(380.0 / max(1, cw), (row_h - 10) / max(1, ch))
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        sheet[y0 : y0 + nh, 10 : 10 + nw] = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
        cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (160, 160, 160), 1)
        lbl = str(df_det.at[didx, "label_name"])
        bt = str(df_det.at[didx, "box_type"])
        gt = "" if pd.isna(df_ocr.at[oidx, "ground_truth_transcription"]) else str(df_ocr.at[oidx, "ground_truth_transcription"])
        cv2.putText(sheet, f"#{i+1} {fn} [b{bid}] {lbl} ({bt}) | {tag}", (400, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (30, 30, 120), 1, cv2.LINE_AA)
        cv2.putText(sheet, f"GT: {gt[:92]}", (400, y0 + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 125, 20), 1, cv2.LINE_AA)
        cv2.line(sheet, (0, y0 + row_h - 2), (sheet_w, y0 + row_h - 2), (220, 220, 220), 1)

    out_sheet = SHEET_DIR / "post_correction_verification_sheet.png"
    cv2.imwrite(str(out_sheet), sheet)
    print(f"Geometry fixes: {len(bbox_corr_rows)}, Excluded occluded/faded: {len(excluded_ann_ids)}")
    print(f"Final clean exports: printed={final_counts['printed']}, handwritten={final_counts['handwritten']}, total={final_counts['printed'] + final_counts['handwritten']}")
    print(f"Verification sheet saved: {out_sheet}")


if __name__ == "__main__":
    main()
