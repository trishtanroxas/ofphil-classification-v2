"""
OFPHIL Pipeline 1 Stage 3 — Final Versioned YOLO11s-Seg Dataset Builder (v2_final).

- Outputs to a SEPARATE versioned directory (`data/processed/yolo11s_seg_stage3_v2_final/`)
  so any actively running training on `yolo11s_seg_stage3/` is never disturbed.
- Uses class-aware, one-to-one IoU + containment matching (IoU >= 0.25 OR containment >= 0.55)
  to maximize recovery of verified `stage3_yolov8s_seg` polygons without omitting any of the
  1,811 original `stage3_yolo11s_v1` instances.
- Enhances box-guided OpenCV segmentation with CLAHE contrast normalization for faint seals
  and thin signatures, explicitly flagging any remaining unresolved cases in `manual_review_queue.csv`.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DET = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
SRC_SEG = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage3_yolov8s_seg"
OUT_DIR = PROJECT_ROOT / "data/processed/yolo11s_seg_stage3_v2_final"
REP_DIR = PROJECT_ROOT / "reports/pipeline_1/stage3_v2_final"
PREV_DIR = REP_DIR / "visual_review_previews"

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}


def poly_to_xyxy(poly_coords: List[float]) -> Tuple[float, float, float, float]:
    xs, ys = poly_coords[0::2], poly_coords[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def box_xywh_to_xyxy(xc: float, yc: float, bw: float, bh: float) -> Tuple[float, float, float, float]:
    return xc - bw / 2.0, yc - bh / 2.0, xc + bw / 2.0, yc + bh / 2.0


def match_score(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> Tuple[float, float]:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0, 0.0
    area_a = max(1e-9, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1e-9, (b[2] - b[0]) * (b[3] - b[1]))
    iou = inter / (area_a + area_b - inter)
    cont = inter / min(area_a, area_b)
    return iou, cont


def load_existing_seg_map() -> Dict[str, List[Tuple[int, List[float], Tuple[float, float, float, float]]]]:
    seg_map: Dict[str, List[Tuple[int, List[float], Tuple[float, float, float, float]]]] = {}
    for sp in ("train", "val", "test"):
        lbl_dir = SRC_SEG / "labels" / sp
        if not lbl_dir.exists():
            continue
        for lf in lbl_dir.glob("*.txt"):
            items = []
            for ln in lf.read_text(encoding="utf-8").splitlines():
                parts = ln.strip().split()
                if len(parts) > 5:
                    c = int(parts[0])
                    coords = [float(v) for v in parts[1:]]
                    items.append((c, coords, poly_to_xyxy(coords)))
            if items:
                seg_map[lf.stem] = items
    return seg_map


def box_guided_polygon_v2(
    img_bgr: np.ndarray, cls_id: int, xc: float, yc: float, bw: float, bh: float
) -> Tuple[Optional[List[float]], str, float]:
    H, W = img_bgr.shape[:2]
    x1 = max(0, int(round((xc - bw / 2.0) * W)))
    y1 = max(0, int(round((yc - bh / 2.0) * H)))
    x2 = min(W, int(round((xc + bw / 2.0) * W)))
    y2 = min(H, int(round((yc + bh / 2.0) * H)))
    if (x2 - x1) < 5 or (y2 - y1) < 5:
        return None, "TOO_SMALL_FOR_POLYGON", 0.0

    roi = img_bgr[y1:y2, x1:x2]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(4, 4)).apply(gray)

    if cls_id == 0:  # SIGNATURE
        mask = cv2.adaptiveThreshold(clahe, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 9)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=1)
    elif cls_id == 1:  # SEAL_OR_STAMP (handles faint/dry seals via CLAHE + saturation + Canny)
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        sat_mask = (hsv[:, :, 1] >= 35).astype(np.uint8) * 255
        dark_mask = cv2.adaptiveThreshold(clahe, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 7)
        edges = cv2.Canny(clahe, 40, 120)
        mask = cv2.bitwise_or(cv2.bitwise_or(sat_mask, dark_mask), edges)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=2)
    else:  # LOGO
        _, otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        sat_mask = (hsv[:, :, 1] >= 35).astype(np.uint8) * 255
        mask = cv2.bitwise_or(otsu, sat_mask)

    ink_ratio = float((mask > 0).mean())
    if ink_ratio < 0.01 or ink_ratio > 0.94:
        return None, "LOW_CONTRAST_OR_SOLID_REVIEW", ink_ratio

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_cnts = [c for c in cnts if cv2.contourArea(c) >= 6.0]
    if not valid_cnts:
        return None, "TINY_CONTOURS_REVIEW", ink_ratio

    largest = max(valid_cnts, key=cv2.contourArea)
    if len(valid_cnts) > 1 and cls_id == 0:
        hull = cv2.convexHull(np.vstack(valid_cnts))
        approx = cv2.approxPolyDP(hull, 0.012 * cv2.arcLength(hull, True), True)
    else:
        approx = cv2.approxPolyDP(largest, 0.010 * cv2.arcLength(largest, True), True)

    if len(approx) < 3:
        return None, "DEGENERATE_POLYGON", ink_ratio

    poly_norm: List[float] = []
    for pt in approx.reshape(-1, 2):
        poly_norm.extend([
            round(float(np.clip((x1 + pt[0]) / float(W), 0.0, 1.0)), 6),
            round(float(np.clip((y1 + pt[1]) / float(H), 0.0, 1.0)), 6),
        ])
    quality = "AUTO_PSEUDO_OK" if 0.025 <= ink_ratio <= 0.85 else "AUTO_PSEUDO_REVIEW"
    return poly_norm, quality, ink_ratio


def main() -> None:
    REP_DIR.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    seg_map = load_existing_seg_map()

    inv_rows, chg_rows, manifest_rows = [], [], []
    totals = {"PREVIOUSLY_VERIFIED_RECOVERED": 0, "AI_OPENCV_PSEUDO_LABEL": 0, "UNRESOLVED_FALLBACK_REVIEW": 0}
    split_totals = {}
    preview_cnt = 0

    for sp in ("train", "val", "test"):
        img_out = OUT_DIR / "images" / sp
        lbl_out = OUT_DIR / "labels" / sp
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        sp_imgs = sorted((SRC_DET / "images" / sp).glob("*"))
        sp_inst = 0
        sp_cls = {0: 0, 1: 0, 2: 0}

        for img_p in sp_imgs:
            if img_p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            dst_img = img_out / img_p.name
            if not dst_img.exists():
                shutil.copy2(img_p, dst_img)

            sha = hashlib.sha256(img_p.read_bytes()).hexdigest()
            img_bgr = cv2.imread(str(img_p))
            H, W = img_bgr.shape[:2] if img_bgr is not None else (0, 0)
            manifest_rows.append({"split": sp, "image": img_p.name, "sha256": sha, "width": W, "height": H})

            lbl_p = SRC_DET / "labels" / sp / f"{img_p.stem}.txt"
            det_boxes = []
            if lbl_p.exists():
                for ln in lbl_p.read_text(encoding="utf-8").splitlines():
                    parts = ln.strip().split()
                    if len(parts) >= 5:
                        det_boxes.append((int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])))

            cand_polys = seg_map.get(img_p.stem, [])
            used = set()
            out_lines = []

            for bi, (c, xc, yc, bw, bh) in enumerate(det_boxes):
                b_xyxy = box_xywh_to_xyxy(xc, yc, bw, bh)
                best_j, best_iou, best_cont = -1, 0.0, 0.0
                for j, (pc, pcoords, p_xyxy) in enumerate(cand_polys):
                    if j in used or pc != c:
                        continue
                    iou, cont = match_score(b_xyxy, p_xyxy)
                    if (iou >= 0.25 or cont >= 0.55) and (iou + 0.5 * cont > best_iou + 0.5 * best_cont):
                        best_j, best_iou, best_cont = j, iou, cont

                if best_j >= 0:
                    used.add(best_j)
                    _, pcoords, _ = cand_polys[best_j]
                    out_lines.append(f"{c} " + " ".join(f"{v:.6f}" for v in pcoords))
                    prov, qual = "PREVIOUSLY_VERIFIED_RECOVERED", "VERIFIED"
                    totals[prov] += 1
                else:
                    poly, qual, _ = box_guided_polygon_v2(img_bgr, c, xc, yc, bw, bh) if img_bgr is not None else (None, "READ_ERROR", 0.0)
                    if poly is not None:
                        out_lines.append(f"{c} " + " ".join(str(v) for v in poly))
                        prov = "AI_OPENCV_PSEUDO_LABEL"
                        totals[prov] += 1
                    else:
                        x1, y1, x2, y2 = [float(np.clip(v, 0.0, 1.0)) for v in b_xyxy]
                        fb = [x1, y1, x2, y1, x2, y2, x1, y2]
                        out_lines.append(f"{c} " + " ".join(f"{v:.6f}" for v in fb))
                        prov = "UNRESOLVED_FALLBACK_REVIEW"
                        totals[prov] += 1
                        chg_rows.append({"split": sp, "image": img_p.name, "box_idx": bi, "class": CLASS_NAMES[c], "action": "FALLBACK_FLAGGED", "reason": qual})
                        if img_bgr is not None and preview_cnt < 12:
                            vis = img_bgr.copy()
                            cv2.rectangle(vis, (int(x1 * W), int(y1 * H)), (int(x2 * W), int(y2 * H)), (0, 0, 255), 2)
                            cv2.imwrite(str(PREV_DIR / f"unresolved_{sp}_{img_p.stem}_b{bi}.jpg"), vis)
                            preview_cnt += 1

                inv_rows.append({
                    "split": sp, "image": img_p.name, "box_idx": bi, "class": CLASS_NAMES[c],
                    "provenance": prov, "quality": qual, "iou_match": round(best_iou, 3),
                    "box_area_ratio": round(bw * bh, 5),
                })
                sp_inst += 1
                sp_cls[c] += 1

            (lbl_out / f"{img_p.stem}.txt").write_text("\n".join(out_lines) + ("\n" if out_lines else ""), encoding="utf-8")

        split_totals[sp] = {"images": len(sp_imgs), "instances": sp_inst, "classes": sp_cls}

    (OUT_DIR / "dataset.yaml").write_text(
        f"path: {OUT_DIR.resolve().as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: SIGNATURE\n  1: SEAL_OR_STAMP\n  2: LOGO\n",
        encoding="utf-8",
    )
    pd.DataFrame(manifest_rows).to_csv(OUT_DIR / "frozen_manifest.csv", index=False)
    inv_df = pd.DataFrame(inv_rows)
    inv_df.to_csv(REP_DIR / "annotation_provenance_inventory.csv", index=False)
    pd.DataFrame(chg_rows).to_csv(REP_DIR / "annotation_change_log.csv", index=False)
    review_df = inv_df[(inv_df["provenance"] == "UNRESOLVED_FALLBACK_REVIEW") | (inv_df["quality"] == "AUTO_PSEUDO_REVIEW")]
    review_df.to_csv(REP_DIR / "manual_review_queue.csv", index=False)

    print(json.dumps({
        "total_instances": len(inv_df),
        "provenance_totals": totals,
        "manual_review_queue_count": len(review_df),
        "split_totals": split_totals,
    }, indent=2))


if __name__ == "__main__":
    main()
