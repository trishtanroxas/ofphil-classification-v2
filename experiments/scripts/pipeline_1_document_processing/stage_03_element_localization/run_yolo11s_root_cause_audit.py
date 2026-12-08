"""OFPHIL — Deep YOLO11s Detection Failure & Annotation Root-Cause Audit (CPU-only, max 2 threads).

Audits train (472) + val (113) splits ONLY. Never accesses locked test split.
Never uses GPU (preserves ongoing ResNet-50 GPU training).
"""

from __future__ import annotations

import csv
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Strictly enforce CPU-only and max 2 threads BEFORE importing torch/cv2
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
os.environ["OPENBLAS_NUM_THREADS"] = "2"
os.environ["NUMEXPR_NUM_THREADS"] = "2"

import cv2
import numpy as np
import pandas as pd
import torch
import yaml
from PIL import ExifTags, Image
from ultralytics import YOLO

cv2.setNumThreads(2)
torch.set_num_threads(2)

ROOT = Path(".")
DATASET_DIR = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
DATA_YAML = DATASET_DIR / "dataset.yaml"
RUN_DIR = ROOT / "models/pipeline_1/stage_03_element_localization/yolo11s_v1"
BEST_PT = RUN_DIR / "weights/best.pt"
OUT_DIR = ROOT / "reports/pipeline_1/yolo11s_root_cause_audit"
SHEETS_DIR = OUT_DIR / "contact_sheets"
OUT_DIR.mkdir(parents=True, exist_ok=True)
SHEETS_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
CLASS_COLORS = {0: (255, 165, 0), 1: (0, 200, 255), 2: (0, 220, 100)}  # BGR


def box_iou_xyxy(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(1e-9, area_a + area_b - inter)


def yolo_to_xyxy(cx: float, cy: float, w: float, h: float, img_w: int, img_h: int) -> Tuple[float, float, float, float]:
    x1 = (cx - w / 2.0) * img_w
    y1 = (cy - h / 2.0) * img_h
    x2 = (cx + w / 2.0) * img_w
    y2 = (cy + h / 2.0) * img_h
    return x1, y1, x2, y2


def get_exif_orientation(img_path: Path) -> int:
    try:
        with Image.open(img_path) as im:
            exif = im.getexif()
            if exif:
                return int(exif.get(274, 1))
    except Exception:
        pass
    return 1


def letterbox_640(img_bgr: np.ndarray, new_shape: int = 640) -> Tuple[np.ndarray, float, float, float]:
    h, w = img_bgr.shape[:2]
    r = min(new_shape / h, new_shape / w)
    nw, nh = int(round(w * r)), int(round(h * r))
    dw, dh = (new_shape - nw) / 2.0, (new_shape - nh) / 2.0
    resized = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    out = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    return out, r, dw, dh


def compute_roi_contrast(img_bgr: np.ndarray, xyxy: Tuple[float, float, float, float]) -> float:
    h, w = img_bgr.shape[:2]
    x1 = max(0, min(w - 1, int(round(xyxy[0]))))
    y1 = max(0, min(h - 1, int(round(xyxy[1]))))
    x2 = max(x1 + 1, min(w, int(round(xyxy[2]))))
    y2 = max(y1 + 1, min(h, int(round(xyxy[3]))))
    roi = img_bgr[y1:y2, x1:x2]
    if roi.size == 0:
        return 0.0
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    return float(np.std(gray))


def size_bucket(min_dim_px: float) -> str:
    if min_dim_px < 16:
        return "<16px"
    if min_dim_px < 32:
        return "16-32px"
    if min_dim_px < 64:
        return "32-64px"
    if min_dim_px < 128:
        return "64-128px"
    return ">=128px"


def make_contact_sheet(tiles: List[np.ndarray], out_path: Path, cols: int = 3, tile_w: int = 440, tile_h: int = 440) -> None:
    if not tiles:
        return
    rows = math.ceil(len(tiles) / cols)
    sheet = np.full((rows * tile_h, cols * tile_w, 3), 24, dtype=np.uint8)
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, cols)
        resized = cv2.resize(tile, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        sheet[r * tile_h : (r + 1) * tile_h, c * tile_w : (c + 1) * tile_w] = resized
    cv2.imwrite(str(out_path), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])


def main() -> None:
    print("=== 1. Comprehensive Annotation Inspection (train + val ONLY) ===")
    cache_files = list((DATASET_DIR / "labels").glob("*.cache"))
    cache_info = [{"file": p.name, "size_bytes": p.stat().st_size, "mtime": p.stat().st_mtime} for p in cache_files]

    annotation_issues: List[Dict[str, Any]] = []
    split_stats: Dict[str, Dict[str, Any]] = {}
    val_records: List[Dict[str, Any]] = []
    letterbox_tiles: List[np.ndarray] = []

    for split in ("train", "val"):
        img_dir = DATASET_DIR / "images" / split
        lbl_dir = DATASET_DIR / "labels" / split
        imgs = sorted([p for p in img_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        n_boxes = 0
        cls_counts = Counter()
        exif_non1 = 0
        format_errs = 0
        dup_pairs = 0
        overlap_diff_cls = 0

        for img_path in imgs:
            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            exif_ori = get_exif_orientation(img_path)
            if exif_ori != 1:
                exif_non1 += 1
                annotation_issues.append({
                    "split": split,
                    "filename": img_path.name,
                    "class": "ALL",
                    "bbox_norm": "",
                    "problem": f"EXIF orientation={exif_ori} (non-1)",
                    "suggested_correction": "Verify visual alignment after EXIF transpose",
                    "priority": "HIGH",
                })

            im = cv2.imread(str(img_path))
            if im is None:
                continue
            ih, iw = im.shape[:2]
            gt_boxes: List[Dict[str, Any]] = []

            if not lbl_path.exists():
                annotation_issues.append({
                    "split": split,
                    "filename": img_path.name,
                    "class": "NONE",
                    "bbox_norm": "",
                    "problem": "Missing label file",
                    "suggested_correction": "Verify whether image is background or missing annotations",
                    "priority": "HIGH",
                })
            else:
                lines = [ln.strip() for ln in lbl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                for li, ln in enumerate(lines):
                    parts = ln.split()
                    if len(parts) != 5:
                        format_errs += 1
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": "INVALID",
                            "bbox_norm": ln,
                            "problem": f"Malformed YOLO line {li+1} ({len(parts)} tokens)",
                            "suggested_correction": "Fix to 5-token YOLO format",
                            "priority": "HIGH",
                        })
                        continue
                    cid = int(float(parts[0]))
                    cx, cy, bw, bh = map(float, parts[1:5])
                    if cid not in CLASS_NAMES:
                        format_errs += 1
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": str(cid),
                            "bbox_norm": ln,
                            "problem": f"Invalid class_id {cid}",
                            "suggested_correction": "Map to 0/1/2",
                            "priority": "HIGH",
                        })
                        continue
                    if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
                        format_errs += 1
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": CLASS_NAMES[cid],
                            "bbox_norm": ln,
                            "problem": "Out-of-bounds normalized coordinates",
                            "suggested_correction": "Clamp to [0, 1]",
                            "priority": "HIGH",
                        })
                    xyxy = yolo_to_xyxy(cx, cy, bw, bh, iw, ih)
                    area_frac = bw * bh
                    if area_frac > 0.45:
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": CLASS_NAMES[cid],
                            "bbox_norm": ln,
                            "problem": f"Excessively large box ({area_frac:.2%} of image)",
                            "suggested_correction": "Tighten bounding box around element",
                            "priority": "MEDIUM",
                        })
                    gt_boxes.append({
                        "line_idx": li,
                        "cid": cid,
                        "cname": CLASS_NAMES[cid],
                        "norm": (cx, cy, bw, bh),
                        "xyxy": xyxy,
                        "orig_w": bw * iw,
                        "orig_h": bh * ih,
                        "contrast": compute_roi_contrast(im, xyxy),
                    })
                    n_boxes += 1
                    cls_counts[CLASS_NAMES[cid]] += 1

            # Check duplicates & cross-class overlaps
            for i in range(len(gt_boxes)):
                for j in range(i + 1, len(gt_boxes)):
                    iou = box_iou_xyxy(gt_boxes[i]["xyxy"], gt_boxes[j]["xyxy"])
                    if iou >= 0.80 and gt_boxes[i]["cid"] == gt_boxes[j]["cid"]:
                        dup_pairs += 1
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": gt_boxes[i]["cname"],
                            "bbox_norm": f"{gt_boxes[i]['cid']} {' '.join(f'{v:.5f}' for v in gt_boxes[i]['norm'])}",
                            "problem": f"Duplicate same-class box (IoU={iou:.2f})",
                            "suggested_correction": "Remove duplicate annotation",
                            "priority": "HIGH",
                        })
                    elif iou >= 0.50 and gt_boxes[i]["cid"] != gt_boxes[j]["cid"]:
                        overlap_diff_cls += 1
                        annotation_issues.append({
                            "split": split,
                            "filename": img_path.name,
                            "class": f"{gt_boxes[i]['cname']}+{gt_boxes[j]['cname']}",
                            "bbox_norm": f"{gt_boxes[i]['cid']} {' '.join(f'{v:.5f}' for v in gt_boxes[i]['norm'])}",
                            "problem": f"High cross-class overlap (IoU={iou:.2f})",
                            "suggested_correction": "Verify whether two separate objects or class conflict",
                            "priority": "MEDIUM",
                        })

            if split == "val":
                val_records.append({
                    "img_path": img_path,
                    "filename": img_path.name,
                    "iw": iw,
                    "ih": ih,
                    "gt_boxes": gt_boxes,
                })
                if len(letterbox_tiles) < 9 and gt_boxes:
                    lb, r, dw, dh = letterbox_640(im, 640)
                    for gb in gt_boxes:
                        x1, y1, x2, y2 = gb["xyxy"]
                        lx1, ly1 = int(x1 * r + dw), int(y1 * r + dh)
                        lx2, ly2 = int(x2 * r + dw), int(y2 * r + dh)
                        cv2.rectangle(lb, (lx1, ly1), (lx2, ly2), CLASS_COLORS[gb["cid"]], 2)
                        cv2.putText(lb, gb["cname"][:4], (lx1, max(12, ly1 - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, CLASS_COLORS[gb["cid"]], 1)
                    cv2.putText(lb, f"{img_path.name} (640 letterbox)", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    letterbox_tiles.append(lb)

        split_stats[split] = {
            "images": len(imgs),
            "boxes": n_boxes,
            "class_counts": dict(cls_counts),
            "exif_non1": exif_non1,
            "format_errors": format_errs,
            "duplicate_pairs": dup_pairs,
            "high_cross_class_overlaps": overlap_diff_cls,
        }

    make_contact_sheet(letterbox_tiles, SHEETS_DIR / "01_letterbox_640_preprocessing_overlays.jpg", cols=3)

    print("=== 2. Frozen Checkpoint Multi-Res Validation (CPU-only, val split ONLY) ===")
    model = YOLO(str(BEST_PT))
    multi_res_metrics: Dict[int, Dict[str, Any]] = {}
    per_class_640_rows: List[Dict[str, Any]] = []

    for res_sz in (640, 800, 960):
        print(f"  Evaluating best.pt on val at imgsz={res_sz} (CPU)...")
        m = model.val(data=str(DATA_YAML), split="val", imgsz=res_sz, batch=2, device="cpu", workers=0, verbose=False, plots=False)
        cls_res = {}
        for cid, cname in CLASS_NAMES.items():
            p, r, ap50, ap = m.box.class_result(cid)
            ap75 = float(m.box.all_ap[cid, 5]) if hasattr(m.box, "all_ap") and m.box.all_ap.shape[1] > 5 else 0.0
            f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
            cls_res[cname] = {
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f1), 4),
                "ap50": round(float(ap50), 4),
                "ap75": round(float(ap75), 4),
                "map50_95": round(float(ap), 4),
            }
        multi_res_metrics[res_sz] = {
            "overall": {
                "precision": round(float(m.box.mp), 4),
                "recall": round(float(m.box.mr), 4),
                "f1": round(float(2 * m.box.mp * m.box.mr / max(1e-9, m.box.mp + m.box.mr)), 4),
                "map50": round(float(m.box.map50), 4),
                "map75": round(float(m.box.map75), 4) if hasattr(m.box, "map75") else 0.0,
                "map50_95": round(float(m.box.map), 4),
            },
            "per_class": cls_res,
        }

    print("=== 3. Detailed Prediction vs GT Error & Size Categorization (val, imgsz=640, CPU) ===")
    # Run low-conf (0.01) predictions so we can distinguish completely missed vs low-conf vs wrong-class vs poor-loc
    tp_by_cls = Counter()
    fp_by_cls = Counter()
    fn_by_cls = Counter()
    confusion = defaultdict(Counter)
    fn_rows: List[Dict[str, Any]] = []
    size_perf = {sz: defaultdict(lambda: {"gt": 0, "tp": 0, "fn": 0}) for sz in (640, 800, 960)}
    gt_vs_pred_tiles: List[np.ndarray] = []

    for rec in val_records:
        im = cv2.imread(str(rec["img_path"]))
        iw, ih = rec["iw"], rec["ih"]
        # Predict at conf=0.05 to inspect low-conf candidates as well
        pred_res = model.predict(im, imgsz=640, conf=0.05, iou=0.6, device="cpu", verbose=False)[0]
        preds_all = []
        if pred_res.boxes is not None and len(pred_res.boxes) > 0:
            xyxys = pred_res.boxes.xyxy.cpu().numpy()
            confs = pred_res.boxes.conf.cpu().numpy()
            cids = pred_res.boxes.cls.cpu().numpy().astype(int)
            for b, c, k in zip(xyxys, confs, cids):
                preds_all.append({"xyxy": tuple(map(float, b)), "conf": float(c), "cid": int(k)})

        preds_std = [p for p in preds_all if p["conf"] >= 0.25]
        matched_pred_ids = set()
        img_has_error = False

        # Check overlap between GT SIGNATURE and GT SEAL_OR_STAMP
        gt_boxes = rec["gt_boxes"]
        for gi, gb in enumerate(gt_boxes):
            cid = gb["cid"]
            cname = gb["cname"]
            # Best same-class match at conf >= 0.25
            best_iou = 0.0
            best_pi = -1
            for pi, p in enumerate(preds_std):
                if pi in matched_pred_ids or p["cid"] != cid:
                    continue
                iou = box_iou_xyxy(gb["xyxy"], p["xyxy"])
                if iou > best_iou:
                    best_iou = iou
                    best_pi = pi

            # Size buckets across 640, 800, 960
            min_orig = min(gb["orig_w"], gb["orig_h"])
            max_img = max(iw, ih)
            for sz in (640, 800, 960):
                scale = sz / max_img
                bkt = size_bucket(min_orig * scale)
                size_perf[sz][bkt]["gt"] += 1

            if best_iou >= 0.50 and best_pi >= 0:
                matched_pred_ids.add(best_pi)
                tp_by_cls[cname] += 1
                confusion[cname][cname] += 1
                for sz in (640, 800, 960):
                    bkt = size_bucket(min_orig * (sz / max_img))
                    size_perf[sz][bkt]["tp"] += 1
            else:
                img_has_error = True
                fn_by_cls[cname] += 1
                for sz in (640, 800, 960):
                    bkt = size_bucket(min_orig * (sz / max_img))
                    size_perf[sz][bkt]["fn"] += 1

                # Diagnose failure category
                best_any_cls_iou = 0.0
                best_any_cls = None
                for p in preds_std:
                    if p["cid"] != cid:
                        iou = box_iou_xyxy(gb["xyxy"], p["xyxy"])
                        if iou > best_any_cls_iou:
                            best_any_cls_iou = iou
                            best_any_cls = CLASS_NAMES[p["cid"]]

                best_lowconf_iou = 0.0
                best_lowconf_val = 0.0
                for p in preds_all:
                    if p["cid"] == cid and p["conf"] < 0.25:
                        iou = box_iou_xyxy(gb["xyxy"], p["xyxy"])
                        if iou > best_lowconf_iou:
                            best_lowconf_iou = iou
                            best_lowconf_val = p["conf"]

                min_640 = min_orig * (640.0 / max_img)
                if best_iou >= 0.10:
                    category = "poor_localization"
                    confusion[cname]["POOR_LOC"] += 1
                elif best_any_cls_iou >= 0.30 and best_any_cls is not None:
                    category = f"wrong_class ({best_any_cls})"
                    confusion[cname][best_any_cls] += 1
                elif best_lowconf_iou >= 0.30:
                    category = "low_confidence"
                    confusion[cname]["LOW_CONF"] += 1
                elif min_640 < 16.0:
                    category = "small_object (<16px@640)"
                    confusion[cname]["MISSED"] += 1
                elif gb["contrast"] < 18.0:
                    category = "faint_low_contrast"
                    confusion[cname]["MISSED"] += 1
                else:
                    category = "completely_missed"
                    confusion[cname]["MISSED"] += 1

                fn_rows.append({
                    "filename": rec["filename"],
                    "class": cname,
                    "orig_w_px": round(gb["orig_w"], 1),
                    "orig_h_px": round(gb["orig_h"], 1),
                    "min_dim_640_px": round(min_640, 1),
                    "contrast_std": round(gb["contrast"], 1),
                    "best_same_cls_iou": round(best_iou, 3),
                    "best_lowconf": round(best_lowconf_val, 3),
                    "failure_category": category,
                })

        for pi, p in enumerate(preds_std):
            if pi not in matched_pred_ids:
                fp_by_cls[CLASS_NAMES[p["cid"]]] += 1

        if img_has_error and len(gt_vs_pred_tiles) < 12:
            vis = im.copy()
            for gb in gt_boxes:
                x1, y1, x2, y2 = map(int, gb["xyxy"])
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 220, 0), 3)  # Green = GT
                cv2.putText(vis, f"GT:{gb['cname'][:4]}", (x1, max(16, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 0), 2)
            for p in preds_std:
                x1, y1, x2, y2 = map(int, p["xyxy"])
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red = Pred
                cv2.putText(vis, f"P:{CLASS_NAMES[p['cid']][:4]} {p['conf']:.2f}", (x1, min(ih - 4, y2 + 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
            cv2.putText(vis, rec["filename"], (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            gt_vs_pred_tiles.append(vis)

    make_contact_sheet(gt_vs_pred_tiles[:6], SHEETS_DIR / "02_gt_vs_pred_failures_sheet1.jpg", cols=3)
    make_contact_sheet(gt_vs_pred_tiles[6:12], SHEETS_DIR / "03_gt_vs_pred_failures_sheet2.jpg", cols=3)

    # Save PER_CLASS_DETECTION_METRICS.csv
    for cid, cname in CLASS_NAMES.items():
        m640 = multi_res_metrics[640]["per_class"][cname]
        per_class_640_rows.append({
            "class_id": cid,
            "class_name": cname,
            "precision": m640["precision"],
            "recall": m640["recall"],
            "f1_score": m640["f1"],
            "ap50": m640["ap50"],
            "ap75": m640["ap75"],
            "map50_95": m640["map50_95"],
            "tp_conf025_iou050": tp_by_cls[cname],
            "fp_conf025_iou050": fp_by_cls[cname],
            "fn_conf025_iou050": fn_by_cls[cname],
        })
    pd.DataFrame(per_class_640_rows).to_csv(OUT_DIR / "PER_CLASS_DETECTION_METRICS.csv", index=False)
    pd.DataFrame(fn_rows).to_csv(OUT_DIR / "FALSE_NEGATIVE_ANALYSIS.csv", index=False)
    pd.DataFrame(annotation_issues).to_csv(OUT_DIR / "ANNOTATIONS_REQUIRING_CORRECTION.csv", index=False)

    # Save OBJECT_SIZE_PERFORMANCE_ANALYSIS.csv
    size_rows = []
    for sz in (640, 800, 960):
        for bkt in ("<16px", "16-32px", "32-64px", "64-128px", ">=128px"):
            d = size_perf[sz][bkt]
            rec_rate = round(d["tp"] / d["gt"], 4) if d["gt"] > 0 else 0.0
            size_rows.append({
                "eval_resolution_for_bucket": sz,
                "size_bucket_min_dim": bkt,
                "gt_instances": d["gt"],
                "tp_at_640_model": d["tp"],
                "fn_at_640_model": d["fn"],
                "recall_at_640_model": rec_rate,
            })
    pd.DataFrame(size_rows).to_csv(OUT_DIR / "OBJECT_SIZE_PERFORMANCE_ANALYSIS.csv", index=False)

    # Read training args.yaml & results.csv
    args_cfg = yaml.safe_load((RUN_DIR / "args.yaml").read_text(encoding="utf-8")) if (RUN_DIR / "args.yaml").exists() else {}
    res_df = pd.read_csv(RUN_DIR / "results.csv") if (RUN_DIR / "results.csv").exists() else pd.DataFrame()
    res_df.columns = [c.strip() for c in res_df.columns]
    best_ep = int(res_df.loc[res_df["metrics/mAP50(B)"].idxmax(), "epoch"]) if not res_df.empty else -1
    last_ep = int(res_df["epoch"].max()) if not res_df.empty else -1

    summary = {
        "split_stats": split_stats,
        "cache_info": cache_info,
        "multi_res_frozen_val": multi_res_metrics,
        "per_class_640": per_class_640_rows,
        "fn_category_counts": dict(Counter(r["failure_category"] for r in fn_rows)),
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "training_audit": {
            "optimizer": args_cfg.get("optimizer"),
            "lr0": args_cfg.get("lr0"),
            "batch": args_cfg.get("batch"),
            "imgsz": args_cfg.get("imgsz"),
            "mosaic": args_cfg.get("mosaic"),
            "scale": args_cfg.get("scale"),
            "erasing": args_cfg.get("erasing"),
            "weight_decay": args_cfg.get("weight_decay"),
            "best_epoch_map50": best_ep,
            "last_epoch": last_ep,
        },
        "annotation_issues_count": len(annotation_issues),
    }
    (OUT_DIR / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("AUDIT_COMPLETE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
