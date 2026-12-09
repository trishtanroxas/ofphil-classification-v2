"""OFPHIL — Targeted Validation-Only SEAL_OR_STAMP Recall & V2-960 Diagnostic (Val Split ONLY).

Never accesses locked test split. No retraining, no dataset modification.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from ultralytics import YOLO

torch.set_num_threads(2)

ROOT = Path(".")
DATASET_DIR = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
DATA_YAML = DATASET_DIR / "dataset.yaml"
V2_960_PT = ROOT / "models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt"
OUT_DIR = ROOT / "reports/pipeline_1/yolo11s_v3_seal_investigation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}


def box_iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    ab = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(1e-9, aa + ab - inter)


def classify_seal_subtype(roi_bgr: np.ndarray) -> Tuple[str, float, float]:
    """Diagnostic-only heuristic: dry/embossed seal (low saturation & low contrast) vs ink stamp."""
    if roi_bgr.size == 0:
        return "dry_or_embossed_seal", 0.0, 0.0
    hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    p90_sat = float(np.percentile(hsv[:, :, 1], 90))
    std_gray = float(np.std(gray))
    # Dry/embossed seals have very low saturation (no colored ink) and low luminance contrast
    if p90_sat < 30.0 and std_gray < 28.0:
        return "dry_or_embossed_seal", round(p90_sat, 1), round(std_gray, 1)
    return "ink_stamp", round(p90_sat, 1), round(std_gray, 1)


def main() -> None:
    # 1. Class imbalance across train & val
    split_cls = {}
    for sp in ("train", "val"):
        c = Counter()
        for lp in (DATASET_DIR / "labels" / sp).glob("*.txt"):
            for ln in lp.read_text(encoding="utf-8").splitlines():
                p = ln.strip().split()
                if len(p) == 5:
                    c[CLASS_NAMES[int(float(p[0]))]] += 1
        split_cls[sp] = dict(c)

    # 2. Evaluate V2 960 on val at imgsz=960 (and check val at 1280 for comparison)
    model = YOLO(str(V2_960_PT))
    m960 = model.val(data=str(DATA_YAML), split="val", imgsz=960, batch=2, device="cpu", workers=0, verbose=False, plots=False)
    v2_per_cls = {}
    for cid, cname in CLASS_NAMES.items():
        p, r, ap50, ap = m960.box.class_result(cid)
        v2_per_cls[cname] = {"P": round(float(p), 4), "R": round(float(r), 4), "mAP50": round(float(ap50), 4), "mAP50_95": round(float(ap), 4)}
    v2_overall = {"P": round(float(m960.box.mp), 4), "R": round(float(m960.box.mr), 4), "mAP50": round(float(m960.box.map50), 4), "mAP50_95": round(float(m960.box.map), 4)}

    # 3. Detailed SEAL_OR_STAMP diagnostic on val (conf >= 0.05 to build conf-recall curve)
    val_imgs = sorted((DATASET_DIR / "images/val").glob("*.*"))
    seal_gt_records = []
    missed_tiles = []

    for img_p in val_imgs:
        if img_p.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        lbl_p = DATASET_DIR / "labels/val" / f"{img_p.stem}.txt"
        if not lbl_p.exists():
            continue
        im = cv2.imread(str(img_p))
        if im is None:
            continue
        ih, iw = im.shape[:2]
        res = model.predict(im, imgsz=960, conf=0.05, iou=0.6, device="cpu", verbose=False)[0]
        preds = []
        if res.boxes is not None and len(res.boxes) > 0:
            for b, cf, cl in zip(res.boxes.xyxy.cpu().numpy(), res.boxes.conf.cpu().numpy(), res.boxes.cls.cpu().numpy().astype(int)):
                preds.append({"xyxy": tuple(map(float, b)), "conf": float(cf), "cid": int(cl)})

        for ln in lbl_p.read_text(encoding="utf-8").splitlines():
            parts = ln.strip().split()
            if len(parts) != 5 or int(float(parts[0])) != 1:
                continue
            cx, cy, bw, bh = map(float, parts[1:5])
            gt_xyxy = ((cx - bw/2)*iw, (cy - bh/2)*ih, (cx + bw/2)*iw, (cy + bh/2)*ih)
            x1, y1, x2, y2 = max(0, int(gt_xyxy[0])), max(0, int(gt_xyxy[1])), min(iw, int(gt_xyxy[2])), min(ih, int(gt_xyxy[3]))
            subtype, p90_sat, std_g = classify_seal_subtype(im[y1:y2, x1:x2])

            best_same_conf = 0.0
            best_same_iou = 0.0
            best_other_cls = None
            best_other_iou = 0.0
            for pr in preds:
                iou = box_iou(gt_xyxy, pr["xyxy"])
                if pr["cid"] == 1:
                    if iou >= 0.50 and pr["conf"] > best_same_conf:
                        best_same_conf = pr["conf"]
                    if pr["conf"] >= 0.25 and iou > best_same_iou:
                        best_same_iou = iou
                elif pr["conf"] >= 0.25 and iou > best_other_iou:
                    best_other_iou = iou
                    best_other_cls = CLASS_NAMES[pr["cid"]]

            detected_025 = best_same_conf >= 0.25
            if detected_025:
                err_type = "TP"
            elif best_same_iou >= 0.10:
                err_type = "poor_localization"
            elif best_other_iou >= 0.30 and best_other_cls:
                err_type = f"wrong_class ({best_other_cls})"
            elif best_same_conf >= 0.05:
                err_type = "low_confidence"
            else:
                err_type = "completely_missed"

            seal_gt_records.append({
                "file": img_p.name,
                "subtype": subtype,
                "p90_sat": p90_sat,
                "std_gray": std_g,
                "min_dim_960": round(min(bw*iw, bh*ih) * (960.0 / max(iw, ih)), 1),
                "best_same_conf_iou050": round(best_same_conf, 3),
                "err_type": err_type,
            })

            if not detected_025 and len(missed_tiles) < 9:
                pad = 40
                cx1, cy1 = max(0, x1 - pad), max(0, y1 - pad)
                cx2, cy2 = min(iw, x2 + pad), min(ih, y2 + pad)
                crop = im[cy1:cy2, cx1:cx2].copy()
                cv2.rectangle(crop, (x1 - cx1, y1 - cy1), (x2 - cx1, y2 - cy1), (0, 220, 0), 2)
                tile = cv2.resize(crop, (360, 280), interpolation=cv2.INTER_AREA)
                cv2.putText(tile, f"{img_p.name} | {subtype[:3]} | {err_type}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
                missed_tiles.append(tile)

    # Save missed-seal contact sheet
    if missed_tiles:
        cols = 3
        rows = math.ceil(len(missed_tiles) / cols)
        sheet = np.full((rows * 280, cols * 360, 3), 24, dtype=np.uint8)
        for idx, t in enumerate(missed_tiles):
            r, c = divmod(idx, cols)
            sheet[r*280:(r+1)*280, c*360:(c+1)*360] = t
        cv2.imwrite(str(OUT_DIR / "missed_seal_or_stamp_val_sheet.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])

    # Confidence-Recall curve for SEAL_OR_STAMP (overall, ink_stamp, dry_or_embossed_seal)
    confs = [0.05, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50]
    cr_curve = {}
    for grp in ("all", "ink_stamp", "dry_or_embossed_seal"):
        sub = seal_gt_records if grp == "all" else [r for r in seal_gt_records if r["subtype"] == grp]
        cr_curve[grp] = {
            "n": len(sub),
            "recall_by_conf": {str(c): round(sum(1 for r in sub if r["best_same_conf_iou050"] >= c) / max(1, len(sub)), 4) for c in confs},
        }

    # Plot 300 DPI Confidence-Recall curve
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for grp, lbl in [("all", "All SEAL_OR_STAMP"), ("ink_stamp", "Ink Stamps"), ("dry_or_embossed_seal", "Dry / Embossed Seals")]:
        ys = [cr_curve[grp]["recall_by_conf"][str(c)] for c in confs]
        ax.plot(confs, ys, marker="o", label=f"{lbl} (n={cr_curve[grp]['n']})")
    ax.axvline(0.25, color="red", linestyle="--", alpha=0.5, label="Default conf=0.25")
    ax.set_xlabel("Confidence Threshold"); ax.set_ylabel("Validation Recall (IoU >= 0.50)")
    ax.set_title("SEAL_OR_STAMP Validation Confidence-Recall Curve (V2 960)")
    ax.set_ylim(0, 1.05); ax.legend(); ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "seal_stamp_conf_recall_curve_300dpi.png", dpi=300)
    plt.close(fig)

    summary = {
        "class_imbalance_counts": split_cls,
        "v2_960_val_overall": v2_overall,
        "v2_960_val_per_class": v2_per_cls,
        "seal_error_breakdown_at_025": dict(Counter(r["err_type"] for r in seal_gt_records)),
        "seal_subtype_conf_recall": cr_curve,
    }
    (OUT_DIR / "seal_investigation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SEAL_INVESTIGATION_COMPLETE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
