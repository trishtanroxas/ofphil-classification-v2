"""
OFPHIL Pipeline 1 Stage 3 — YOLO11s-Seg Corrected Per-Instance IoU-Matched Dataset Preparation.

- Preserves ALL 1,811 ground-truth instances from `stage3_yolo11s_v1` (472 train / 113 val / 104 test):
    train: 1,216 | val: 319 | test: 276
- Performs per-instance, class-aware, one-to-one IoU matching (IoU >= 0.45) against
  recovered verified polygons in `stage3_yolov8s_seg` (never replaces whole-image files).
- For unmatched instances, generates non-rectangular box-guided OpenCV pseudo-label polygons.
- For failed auto-segmentation cases, flags them explicitly as `UNRESOLVED_BOX_FALLBACK_REVIEW`
  in the inventory CSV and preserves the object via a fallback boundary polygon so no
  annotated element silently becomes unlabeled background.
- Checks both SHA-256 and perceptual dHash cross-split overlap.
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

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DET = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
SRC_SEG = PROJECT_ROOT / "data/processed/pipeline1_final_v2/stage3_yolov8s_seg"
OUT_DIR = PROJECT_ROOT / "data/processed/yolo11s_seg_stage3"
PREV_DIR = PROJECT_ROOT / "reports/pipeline_1/stage3_segmentation_previews"
INV_CSV = PROJECT_ROOT / "reports/pipeline_1/stage3_segmentation_dataset_inventory.csv"

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}


def poly_to_xyxy(poly_coords: List[float]) -> Tuple[float, float, float, float]:
    xs = poly_coords[0::2]
    ys = poly_coords[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def box_xywh_to_xyxy(xc: float, yc: float, bw: float, bh: float) -> Tuple[float, float, float, float]:
    return xc - bw / 2.0, yc - bh / 2.0, xc + bw / 2.0, yc + bh / 2.0


def compute_iou(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(1e-9, area_a + area_b - inter)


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


def box_guided_polygon(
    img_bgr: np.ndarray, cls_id: int, xc: float, yc: float, bw: float, bh: float
) -> Tuple[Optional[List[float]], str, float]:
    H, W = img_bgr.shape[:2]
    x1 = max(0, int(round((xc - bw / 2.0) * W)))
    y1 = max(0, int(round((yc - bh / 2.0) * H)))
    x2 = min(W, int(round((xc + bw / 2.0) * W)))
    y2 = min(H, int(round((yc + bh / 2.0) * H)))
    if (x2 - x1) < 6 or (y2 - y1) < 6:
        return None, "TOO_SMALL_FOR_POLYGON", 0.0

    roi = img_bgr[y1:y2, x1:x2]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    if cls_id == 0:
        mask = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 15, 10)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    elif cls_id == 1:
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        sat_mask = (hsv[:, :, 1] >= 45).astype(np.uint8) * 255
        dark_mask = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 8)
        mask = cv2.bitwise_or(sat_mask, dark_mask)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    else:
        _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        sat_mask = (hsv[:, :, 1] >= 40).astype(np.uint8) * 255
        mask = cv2.bitwise_or(otsu, sat_mask)

    ink_ratio = float((mask > 0).mean())
    if ink_ratio < 0.015 or ink_ratio > 0.92:
        return None, "LOW_CONTRAST_OR_SOLID_REVIEW", ink_ratio

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_cnts = [c for c in cnts if cv2.contourArea(c) >= 9.0]
    if not valid_cnts:
        return None, "TINY_CONTOURS_REVIEW", ink_ratio

    largest = max(valid_cnts, key=cv2.contourArea)
    if len(valid_cnts) > 1 and cls_id == 0:
        hull = cv2.convexHull(np.vstack(valid_cnts))
        approx = cv2.approxPolyDP(hull, 0.015 * cv2.arcLength(hull, True), True)
    else:
        approx = cv2.approxPolyDP(largest, 0.012 * cv2.arcLength(largest, True), True)

    if len(approx) < 3:
        return None, "DEGENERATE_POLYGON", ink_ratio

    poly_norm: List[float] = []
    for pt in approx.reshape(-1, 2):
        nx = float(np.clip((x1 + pt[0]) / float(W), 0.0, 1.0))
        ny = float(np.clip((y1 + pt[1]) / float(H), 0.0, 1.0))
        poly_norm.extend([round(nx, 6), round(ny, 6)])

    quality = "AUTO_PSEUDO_OK" if 0.03 <= ink_ratio <= 0.80 else "AUTO_PSEUDO_REVIEW"
    return poly_norm, quality, ink_ratio


def dhash_bgr(img_bgr: np.ndarray) -> str:
    g = cv2.cvtColor(cv2.resize(img_bgr, (9, 8), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return f"{val:016x}"


def main() -> None:
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    seg_map = load_existing_seg_map()

    inv_rows = []
    dhashes: Dict[str, set] = {"train": set(), "val": set(), "test": set()}
    shas: Dict[str, set] = {"train": set(), "val": set(), "test": set()}
    totals = {"EXISTING_VERIFIED_SEG": 0, "AUTO_BOX_GUIDED_PSEUDO": 0, "UNRESOLVED_BOX_FALLBACK_REVIEW": 0}
    split_totals = {}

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

            shas[sp].add(hashlib.sha256(img_p.read_bytes()).hexdigest())
            img_bgr = cv2.imread(str(img_p))
            if img_bgr is not None:
                dhashes[sp].add(dhash_bgr(img_bgr))

            lbl_p = SRC_DET / "labels" / sp / f"{img_p.stem}.txt"
            det_boxes: List[Tuple[int, float, float, float, float]] = []
            if lbl_p.exists():
                for ln in lbl_p.read_text(encoding="utf-8").splitlines():
                    parts = ln.strip().split()
                    if len(parts) >= 5:
                        det_boxes.append((int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])))

            # Per-instance, class-aware, one-to-one IoU matching against recovered polygons
            cand_polys = seg_map.get(img_p.stem, [])
            used_poly_idx = set()
            out_lines: List[str] = []

            for c, xc, yc, bw, bh in det_boxes:
                b_xyxy = box_xywh_to_xyxy(xc, yc, bw, bh)
                best_j, best_iou = -1, 0.0
                for j, (pc, pcoords, p_xyxy) in enumerate(cand_polys):
                    if j in used_poly_idx or pc != c:
                        continue
                    iou = compute_iou(b_xyxy, p_xyxy)
                    if iou > best_iou:
                        best_iou, best_j = iou, j

                if best_j >= 0 and best_iou >= 0.45:
                    used_poly_idx.add(best_j)
                    _, pcoords, _ = cand_polys[best_j]
                    out_lines.append(f"{c} " + " ".join(f"{v:.6f}" for v in pcoords))
                    totals["EXISTING_VERIFIED_SEG"] += 1
                    inv_rows.append({"split": sp, "image": img_p.name, "class": CLASS_NAMES[c], "source": "EXISTING_VERIFIED_SEG", "quality": "VERIFIED", "iou_match": round(best_iou, 3)})
                else:
                    poly, qual, _ = box_guided_polygon(img_bgr, c, xc, yc, bw, bh) if img_bgr is not None else (None, "READ_ERROR", 0.0)
                    if poly is not None:
                        out_lines.append(f"{c} " + " ".join(str(v) for v in poly))
                        totals["AUTO_BOX_GUIDED_PSEUDO"] += 1
                        inv_rows.append({"split": sp, "image": img_p.name, "class": CLASS_NAMES[c], "source": "AUTO_BOX_GUIDED_PSEUDO", "quality": qual, "iou_match": 0.0})
                    else:
                        # Preserve object as flagged fallback boundary (never silently drop to background)
                        x1, y1, x2, y2 = [float(np.clip(v, 0.0, 1.0)) for v in b_xyxy]
                        fb = [x1, y1, x2, y1, x2, y2, x1, y2]
                        out_lines.append(f"{c} " + " ".join(f"{v:.6f}" for v in fb))
                        totals["UNRESOLVED_BOX_FALLBACK_REVIEW"] += 1
                        inv_rows.append({"split": sp, "image": img_p.name, "class": CLASS_NAMES[c], "source": "UNRESOLVED_BOX_FALLBACK_REVIEW", "quality": qual, "iou_match": 0.0})

                sp_inst += 1
                sp_cls[c] += 1

            (lbl_out / f"{img_p.stem}.txt").write_text("\n".join(out_lines) + ("\n" if out_lines else ""), encoding="utf-8")

        split_totals[sp] = {"images": len(sp_imgs), "instances": sp_inst, "classes": sp_cls}

    yaml_text = (
        f"path: {OUT_DIR.resolve().as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: SIGNATURE\n"
        "  1: SEAL_OR_STAMP\n"
        "  2: LOGO\n"
    )
    (OUT_DIR / "dataset.yaml").write_text(yaml_text, encoding="utf-8")
    inv_df = pd.DataFrame(inv_rows)
    inv_df.to_csv(INV_CSV, index=False)

    summary = {
        "total_instances": int(len(inv_df)),
        "provenance_totals": totals,
        "split_totals": split_totals,
        "sha256_overlap": {
            "train_val": len(shas["train"] & shas["val"]),
            "train_test": len(shas["train"] & shas["test"]),
            "val_test": len(shas["val"] & shas["test"]),
        },
        "dhash_near_dup_overlap": {
            "train_val": len(dhashes["train"] & dhashes["val"]),
            "train_test": len(dhashes["train"] & dhashes["test"]),
            "val_test": len(dhashes["val"] & dhashes["test"]),
        },
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
