"""
OFPHIL — Final Multiline Recognition Crop Recovery for authentic/certificate_of_indigency.

Processes the 187 REQUIRES_MANUAL_REVIEW annotations from INDIGENCY_DATASET_READINESS.csv:
1. Preserves all 933 already-verified recognition crops untouched.
2. Uses EasyOCR / PaddleOCR text detection to determine true text-line boundaries
   (distinguishing false-positive tall single-line boxes from true multiline crops).
3. For true multiline crops, uses per-line OCR strictly as a monotonic word-boundary
   alignment guide against the existing verified full ground-truth transcription (GT),
   preserving verbatim GT words (never blindly substituting OCR predictions).
4. Exports only high-confidence aligned child crops (en_dict.txt compliant, zero \\n),
   leaves genuinely ambiguous cases excluded in REQUIRES_MANUAL_REVIEW, and renders
   a visual contact sheet for verification.
"""
from __future__ import annotations

import difflib
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
PREVIEW_DIR = AUDIT_DIR / "comparison_previews"
READY_CSV = AUDIT_DIR / "INDIGENCY_DATASET_READINESS.csv"
EN_DICT_PATH = PROJECT_ROOT / "tools" / "PaddleOCR" / "ppocr" / "utils" / "en_dict.txt"

PRINTED_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_printed" / "indigency_verified_export"
HANDWRITTEN_EXPORT_DIR = PROJECT_ROOT / "data" / "processed" / "pipeline_1_paddleocr_handwritten_v1" / "indigency_verified_export"


def norm_cmp(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", s.lower())).strip()


def sim_ratio(a: str, b: str) -> float:
    na, nb = norm_cmp(a), norm_cmp(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def group_ocr_detections_into_lines(detections: List[Tuple[Any, str, float]]) -> List[Dict[str, Any]]:
    """Group word/segment boxes from EasyOCR into reading-order text lines."""
    items = []
    for bbox, text, conf in detections:
        t = str(text).strip()
        if not t:
            continue
        pts = np.asarray(bbox, dtype=np.float32).reshape(4, 2)
        y_min, y_max = float(pts[:, 1].min()), float(pts[:, 1].max())
        x_min, x_max = float(pts[:, 0].min()), float(pts[:, 0].max())
        items.append({
            "pts": pts,
            "text": t,
            "conf": float(conf),
            "y_min": y_min,
            "y_max": y_max,
            "y_mid": 0.5 * (y_min + y_max),
            "h": max(1.0, y_max - y_min),
            "x_min": x_min,
            "x_max": x_max,
        })
    if not items:
        return []

    items.sort(key=lambda it: (it["y_mid"], it["x_min"]))
    groups: List[List[Dict[str, Any]]] = []
    for it in items:
        placed = False
        for grp in groups:
            g_ymin = min(g["y_min"] for g in grp)
            g_ymax = max(g["y_max"] for g in grp)
            overlap = min(it["y_max"], g_ymax) - max(it["y_min"], g_ymin)
            min_h = min(it["h"], max(1.0, g_ymax - g_ymin))
            if overlap >= 0.45 * min_h:
                grp.append(it)
                placed = True
                break
        if not placed:
            groups.append([it])

    lines: List[Dict[str, Any]] = []
    for grp in groups:
        grp.sort(key=lambda g: g["x_min"])
        all_pts = np.vstack([g["pts"] for g in grp]).astype(np.float32)
        x1, y1 = float(all_pts[:, 0].min()), float(all_pts[:, 1].min())
        x2, y2 = float(all_pts[:, 0].max()), float(all_pts[:, 1].max())
        quad = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype=np.float32)
        lines.append({
            "quad": quad,
            "pred_text": " ".join(g["text"] for g in grp),
            "conf": float(sum(g["conf"] for g in grp) / len(grp)),
            "y_mid": 0.5 * (y1 + y2),
        })
    lines.sort(key=lambda ln: ln["y_mid"])
    return lines


def align_gt_words_to_lines(gt: str, pred_lines: List[str]) -> Optional[Tuple[List[str], float]]:
    """
    Monotonically partition verbatim GT words across `len(pred_lines)` lines
    to maximize average similarity with OCR line predictions.
    Returns (aligned_gt_lines, min_line_similarity) or None if alignment fails.
    """
    words = gt.strip().split()
    k = len(pred_lines)
    n = len(words)
    if k == 0 or n < k:
        return None
    if k == 1:
        return [gt.strip()], sim_ratio(gt.strip(), pred_lines[0])

    # DP: dp[i][j] = best sum of similarities partitioning words[:j] into i lines
    NEG = -1e9
    dp = [[NEG] * (n + 1) for _ in range(k + 1)]
    parent = [[-1] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0

    for i in range(1, k + 1):
        for j in range(i, n - (k - i) + 1):
            for prev in range(i - 1, j):
                if dp[i - 1][prev] <= NEG / 2:
                    continue
                seg = " ".join(words[prev:j])
                sc = dp[i - 1][prev] + sim_ratio(seg, pred_lines[i - 1])
                if sc > dp[i][j]:
                    dp[i][j] = sc
                    parent[i][j] = prev

    if dp[k][n] <= NEG / 2:
        return None

    # Backtrack
    segments: List[str] = []
    cur = n
    for i in range(k, 0, -1):
        prev = parent[i][cur]
        segments.append(" ".join(words[prev:cur]))
        cur = prev
    segments.reverse()

    sims = [sim_ratio(segments[i], pred_lines[i]) for i in range(k)]
    return segments, min(sims)


def main() -> None:
    import easyocr

    reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    en_dict = set(EN_DICT_PATH.read_text(encoding="utf-8").splitlines())
    en_dict.add(" ")

    df_ready = pd.read_csv(READY_CSV)
    df_det = pd.read_csv(DET_CSV)
    df_ocr = pd.read_csv(OCR_CSV)
    det_map = {(str(r["file_name"]), int(r["box_id"])): r for _, r in df_det.iterrows()}
    ocr_map = {(str(r["file_name"]), int(r["box_id"])): r for _, r in df_ocr.iterrows()}

    img_map = {
        p.name: p
        for p in sorted(DOC_DIR.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        and "authentic" in str(p).lower()
        and "certificate_of_indigency" in str(p).lower()
    }

    target_mask = df_ready["status"] == "REQUIRES_MANUAL_REVIEW"
    target_indices = df_ready[target_mask].index.tolist()
    print(f"Processing {len(target_indices)} REQUIRES_MANUAL_REVIEW annotations...")

    loaded_imgs: Dict[str, np.ndarray] = {}
    new_printed_lines: List[str] = []
    new_handwritten_lines: List[str] = []
    recovered_previews: List[Dict[str, Any]] = []

    stats = {
        "total_processed": len(target_indices),
        "recovered_annotations": 0,
        "recovered_as_single_line": 0,
        "recovered_as_multiline_split": 0,
        "new_printed_crops": 0,
        "new_handwritten_crops": 0,
        "remaining_ambiguous": 0,
    }

    for ridx in target_indices:
        row = df_ready.loc[ridx]
        fn = str(row["file_name"])
        bid = int(row["box_id"])
        ann_id = str(row["annotation_id"])
        label = str(row["label_name"])
        bt = str(row["box_type"])

        drow = det_map.get((fn, bid))
        orow = ocr_map.get((fn, bid))
        if drow is None or orow is None or fn not in img_map:
            stats["remaining_ambiguous"] += 1
            continue

        gt = "" if pd.isna(orow["ground_truth_transcription"]) else str(orow["ground_truth_transcription"]).strip()
        if not gt or ("\n" in gt) or ("\\n" in gt) or any(c not in en_dict for c in gt):
            stats["remaining_ambiguous"] += 1
            continue

        if fn not in loaded_imgs:
            loaded_imgs[fn] = cv2.imread(str(img_map[fn]))
        img_bgr = loaded_imgs[fn]
        ih, iw = img_bgr.shape[:2]
        x, y = max(0, int(drow["bbox_x"])), max(0, int(drow["bbox_y"]))
        w, h = max(1, int(drow["bbox_width"])), max(1, int(drow["bbox_height"]))
        x2, y2 = min(iw, x + w), min(ih, y + h)
        if x2 <= x or y2 <= y:
            stats["remaining_ambiguous"] += 1
            continue

        crop_parent = img_bgr[y:y2, x:x2]
        dets = reader.readtext(crop_parent)
        lines = group_ocr_detections_into_lines(dets)

        is_hw = (bt == "HANDWRITTEN_ENTRY")
        out_root = HANDWRITTEN_EXPORT_DIR if is_hw else PRINTED_EXPORT_DIR
        gt_sink = new_handwritten_lines if is_hw else new_printed_lines

        recovered = False
        if len(lines) == 1:
            # Confirmed single-line crop (OpenCV projection had false-split a tall single line)
            s = sim_ratio(gt, lines[0]["pred_text"])
            if s >= 0.72:
                pts = pcu.rect_to_polygon(x, y, w, h, 0.0)
                crop_rect = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
                cname = f"{ann_id}.png"
                cv2.imwrite(str(out_root / "crops" / cname), crop_rect)
                gt_sink.append(f"crops/{cname}\t{gt}")
                if is_hw:
                    stats["new_handwritten_crops"] += 1
                else:
                    stats["new_printed_crops"] += 1
                stats["recovered_annotations"] += 1
                stats["recovered_as_single_line"] += 1
                df_ready.at[ridx, "status"] = "VERIFIED_READY"
                df_ready.at[ridx, "reason"] = f"Recovered single-line crop (OCR confirmed 1 line, sim={s:.2f})"
                recovered = True
                if len(recovered_previews) < 20:
                    recovered_previews.append({"cname": cname, "label": label, "mode": "1-LINE", "gt": gt, "crop": crop_rect})

        elif len(lines) >= 2:
            aligned = align_gt_words_to_lines(gt, [ln["pred_text"] for ln in lines])
            if aligned is not None:
                gt_segs, min_sim = aligned
                if min_sim >= 0.72:
                    # High-confidence verbatim GT word alignment across all detected lines!
                    for l_idx, (ln, seg_txt) in enumerate(zip(lines, gt_segs), start=1):
                        q = ln["quad"].copy()
                        q[:, 0] += x
                        q[:, 1] += y
                        crop_ln = pcu.warp_polygon_crop(img_bgr, q.tolist(), pad_px=2)
                        cname = f"{ann_id}_L{l_idx}.png"
                        cv2.imwrite(str(out_root / "crops" / cname), crop_ln)
                        gt_sink.append(f"crops/{cname}\t{seg_txt}")
                        if is_hw:
                            stats["new_handwritten_crops"] += 1
                        else:
                            stats["new_printed_crops"] += 1
                        if len(recovered_previews) < 20:
                            recovered_previews.append({"cname": cname, "label": label, "mode": f"SPLIT-{l_idx}/{len(lines)}", "gt": seg_txt, "crop": crop_ln})
                    stats["recovered_annotations"] += 1
                    stats["recovered_as_multiline_split"] += 1
                    df_ready.at[ridx, "status"] = "VERIFIED_READY"
                    df_ready.at[ridx, "reason"] = f"Recovered {len(lines)} aligned child lines (min_sim={min_sim:.2f})"
                    recovered = True

        if not recovered:
            stats["remaining_ambiguous"] += 1

    # Append newly recovered lines to existing rec_gt.txt files (preserving the 933 verified crops!)
    for export_dir, new_lines in ((PRINTED_EXPORT_DIR, new_printed_lines), (HANDWRITTEN_EXPORT_DIR, new_handwritten_lines)):
        gt_file = export_dir / "rec_gt.txt"
        existing = [ln for ln in gt_file.read_text(encoding="utf-8").splitlines() if ln.strip()] if gt_file.exists() else []
        existing_set = set(existing)
        merged = existing + [ln for ln in new_lines if ln not in existing_set]
        gt_file.write_text("\n".join(merged) + "\n", encoding="utf-8")

    # Save updated readiness manifest & remaining manual review CSV
    df_ready.to_csv(READY_CSV, index=False)
    df_unresolved = df_ready[df_ready["status"].isin(["REQUIRES_MANUAL_REVIEW", "EXCLUDED_UNREADABLE", "INVALID_CROP"])]
    df_unresolved.to_csv(AUDIT_DIR / "INDIGENCY_REMAINING_MANUAL_REVIEW.csv", index=False)

    # Render visual contact sheet of recovered crops
    if recovered_previews:
        row_h, sheet_w = 74, 1100
        sheet = np.full((row_h * len(recovered_previews) + 10, sheet_w, 3), 248, dtype=np.uint8)
        for i, it in enumerate(recovered_previews):
            y0 = i * row_h + 5
            crop = it["crop"]
            ch, cw = crop.shape[:2]
            scale = min(370.0 / max(1, cw), (row_h - 10) / max(1, ch))
            nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
            sheet[y0 : y0 + nh, 10 : 10 + nw] = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
            cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (170, 170, 170), 1)
            cv2.putText(sheet, f"{it['cname']} [{it['label']}] ({it['mode']})", (395, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (30, 30, 120), 1, cv2.LINE_AA)
            cv2.putText(sheet, f"GT: {it['gt'][:88]}", (395, y0 + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 125, 20), 1, cv2.LINE_AA)
            cv2.line(sheet, (0, y0 + row_h - 2), (sheet_w, y0 + row_h - 2), (220, 220, 220), 1)
        cv2.imwrite(str(PREVIEW_DIR / "recovered_multiline_crops_sample.png"), sheet)

    final_printed = len([ln for ln in (PRINTED_EXPORT_DIR / "rec_gt.txt").read_text(encoding="utf-8").splitlines() if ln.strip()])
    final_hw = len([ln for ln in (HANDWRITTEN_EXPORT_DIR / "rec_gt.txt").read_text(encoding="utf-8").splitlines() if ln.strip()])

    print("=== MULTILINE RECOVERY COMPLETE ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"  final_printed_dataset_samples: {final_printed}")
    print(f"  final_handwritten_dataset_samples: {final_hw}")
    print(f"  final_total_recognition_samples: {final_printed + final_hw}")


if __name__ == "__main__":
    main()
