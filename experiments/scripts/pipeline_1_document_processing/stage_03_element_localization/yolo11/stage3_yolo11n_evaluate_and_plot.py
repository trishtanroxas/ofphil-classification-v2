"""
Stage 3 — YOLO11n Complete Evaluation, 22 Publication-Ready 300-DPI Figures, & Mask R-CNN Comparison Report.

Evaluates the validation-selected best checkpoint (`best.pt`) on Validation and Test splits,
computes confidence-ranked AP/mAP and operational TP/FP/FN/Precision/Recall/F1/Mean IoU,
benchmarks inference latency/GPU memory/model size/parameters, generates all 22 300-DPI figures,
and writes the final comparison report against historical 3-epoch Mask R-CNN.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
import seaborn as sns
import torch
from PIL import Image
from ultralytics import YOLO

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[4]
EXP_DIR = PROJECT_ROOT / "experiments" / "runs" / "stage3_yolo11n"
DATASET_DIR = EXP_DIR / "dataset"
DATASET_YAML = DATASET_DIR / "dataset.yaml"
BEST_PT = EXP_DIR / "checkpoints" / "train_30ep" / "weights" / "best.pt"
RESULTS_CSV = EXP_DIR / "checkpoints" / "train_30ep" / "results.csv"
EPOCH_LOG_CSV = EXP_DIR / "logs" / "epoch_metrics.csv"
TRAIN_SUMMARY_JSON = EXP_DIR / "logs" / "training_summary.json"
AUDIT_SUMMARY_JSON = EXP_DIR / "audit" / "leakage_audit_summary.json"
MASKRCNN_METRICS_JSON = PROJECT_ROOT / "experiments" / "reports" / "defense_final" / "stage3_maskrcnn_3class_metrics.json"

EVAL_DIR = EXP_DIR / "evaluation"
FIG_DIR = EXP_DIR / "figures"
REP_DIR = EXP_DIR / "reports"
for d in [EVAL_DIR, FIG_DIR, REP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
COLORS = {0: "#e63946", 1: "#2a9d8f", 2: "#1d3557"}
CONF_THRESH = 0.25
IOU_MATCH_THRESH = 0.50

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "figure.dpi": 300,
    "savefig.dpi": 300,
})


# ---------------------------------------------------------------------------
# Geometry & Matching Helpers
# ---------------------------------------------------------------------------
def bbox_iou(a: List[float], b: List[float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    area_a = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (area_a + area_b - inter)


def load_gt_boxes_xyxy(lbl_path: Path, w: int, h: int) -> List[Dict[str, Any]]:
    boxes = []
    if not lbl_path.exists():
        return boxes
    for line in lbl_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) != 5:
            continue
        cid = int(parts[0])
        cx, cy, bw, bh = map(float, parts[1:])
        x1 = (cx - bw / 2.0) * w
        y1 = (cy - bh / 2.0) * h
        x2 = (cx + bw / 2.0) * w
        y2 = (cy + bh / 2.0) * h
        boxes.append({"class_id": cid, "bbox": [x1, y1, x2, y2]})
    return boxes


def evaluate_predictions(
    records: List[Dict[str, Any]],
    conf_thresh: float = 0.25,
    iou_thresh: float = 0.50,
) -> Dict[str, Any]:
    """Confidence-sorted greedy 1-to-1 matching per class + 4x4 detection confusion matrix."""
    stats = {c: {"tp": 0, "fp": 0, "fn": 0, "ious": []} for c in range(3)}
    # Confusion matrix: rows = GT (0,1,2,3=BG), cols = Pred (0,1,2,3=BG/FN)
    cm = np.zeros((4, 4), dtype=int)

    for rec in records:
        gts = rec["gt"]
        preds = [p for p in rec["pred"] if p["conf"] >= conf_thresh]
        preds.sort(key=lambda x: x["conf"], reverse=True)

        # Per-class matching
        for c in range(3):
            c_gts = [g["bbox"] for g in gts if g["class_id"] == c]
            c_preds = [p["bbox"] for p in preds if p["class_id"] == c]
            matched = set()
            for pb in c_preds:
                best_iou, best_j = 0.0, -1
                for j, gb in enumerate(c_gts):
                    if j in matched:
                        continue
                    iou = bbox_iou(pb, gb)
                    if iou > best_iou:
                        best_iou, best_j = iou, j
                if best_j >= 0 and best_iou >= iou_thresh:
                    stats[c]["tp"] += 1
                    stats[c]["ious"].append(best_iou)
                    matched.add(best_j)
                else:
                    stats[c]["fp"] += 1
            stats[c]["fn"] += len(c_gts) - len(matched)

        # Class-agnostic confusion matrix matching
        gt_matched = set()
        for p in preds:
            best_iou, best_j = 0.0, -1
            for j, g in enumerate(gts):
                if j in gt_matched:
                    continue
                iou = bbox_iou(p["bbox"], g["bbox"])
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_j >= 0 and best_iou >= iou_thresh:
                gt_matched.add(best_j)
                cm[gts[best_j]["class_id"], p["class_id"]] += 1
            else:
                cm[3, p["class_id"]] += 1  # Background FP
        for j, g in enumerate(gts):
            if j not in gt_matched:
                cm[g["class_id"], 3] += 1  # Missed GT (FN)

    per_class = {}
    precs, recs, f1s, ious_all = [], [], [], []
    for c in range(3):
        tp, fp, fn = stats[c]["tp"], stats[c]["fp"], stats[c]["fn"]
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        miou = float(np.mean(stats[c]["ious"])) if stats[c]["ious"] else 0.0
        per_class[CLASS_NAMES[c]] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "mean_iou": round(miou, 4),
        }
        precs.append(p)
        recs.append(r)
        f1s.append(f1)
        ious_all.extend(stats[c]["ious"])

    return {
        "conf_thresh": conf_thresh,
        "iou_thresh": iou_thresh,
        "macro_precision": round(float(np.mean(precs)), 4),
        "macro_recall": round(float(np.mean(recs)), 4),
        "macro_f1": round(float(np.mean(f1s)), 4),
        "overall_mean_iou": round(float(np.mean(ious_all)) if ious_all else 0.0, 4),
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
    }


def compute_pr_curve_and_ap(records: List[Dict[str, Any]], class_id: int, iou_thresh: float = 0.50) -> Tuple[np.ndarray, np.ndarray, float]:
    """Compute confidence-ranked Precision-Recall curve and all-point interpolated AP."""
    all_preds = []
    gt_by_img = {}
    total_gt = 0
    for idx, rec in enumerate(records):
        c_gts = [g["bbox"] for g in rec["gt"] if g["class_id"] == class_id]
        gt_by_img[idx] = {"boxes": c_gts, "matched": [False] * len(c_gts)}
        total_gt += len(c_gts)
        for p in rec["pred"]:
            if p["class_id"] == class_id:
                all_preds.append((p["conf"], idx, p["bbox"]))

    if total_gt == 0 or not all_preds:
        return np.array([0.0, 1.0]), np.array([0.0, 0.0]), 0.0

    all_preds.sort(key=lambda x: x[0], reverse=True)
    tp = np.zeros(len(all_preds))
    fp = np.zeros(len(all_preds))

    for i, (conf, img_idx, pb) in enumerate(all_preds):
        entry = gt_by_img[img_idx]
        best_iou, best_j = 0.0, -1
        for j, gb in enumerate(entry["boxes"]):
            if entry["matched"][j]:
                continue
            iou = bbox_iou(pb, gb)
            if iou > best_iou:
                best_iou, best_j = iou, j
        if best_j >= 0 and best_iou >= iou_thresh:
            entry["matched"][best_j] = True
            tp[i] = 1.0
        else:
            fp[i] = 1.0

    cum_tp = np.cumsum(tp)
    cum_fp = np.cumsum(fp)
    rec = cum_tp / total_gt
    prec = cum_tp / np.maximum(cum_tp + cum_fp, 1e-9)

    # All-point interpolation (COCO/VOC2010+)
    mrec = np.concatenate(([0.0], rec, [1.0]))
    mpre = np.concatenate(([1.0], prec, [0.0]))
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    idx_chg = np.where(mrec[1:] != mrec[:-1])[0]
    ap = float(np.sum((mrec[idx_chg + 1] - mrec[idx_chg]) * mpre[idx_chg + 1]))
    return rec, prec, ap


def run_split_inference(model: YOLO, split: str) -> Tuple[List[Dict[str, Any]], float]:
    img_dir = DATASET_DIR / "images" / split
    lbl_dir = DATASET_DIR / "labels" / split
    img_paths = sorted(img_dir.glob("*.jpg"))

    # Warmup
    if img_paths:
        _ = model.predict(str(img_paths[0]), imgsz=640, conf=0.001, verbose=False, device=0)
        if torch.cuda.is_available():
            torch.cuda.synchronize()

    records = []
    latencies_ms = []
    for img_p in img_paths:
        with Image.open(img_p) as im:
            w, h = im.size
        gt = load_gt_boxes_xyxy(lbl_dir / f"{img_p.stem}.txt", w, h)

        t0 = time.perf_counter()
        res = model.predict(str(img_p), imgsz=640, conf=0.001, iou=0.6, verbose=False, device=0)[0]
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        preds = []
        if res.boxes is not None and len(res.boxes) > 0:
            xyxy = res.boxes.xyxy.cpu().numpy()
            confs = res.boxes.conf.cpu().numpy()
            clss = res.boxes.cls.cpu().numpy().astype(int)
            for b, cf, cl in zip(xyxy, confs, clss):
                preds.append({"class_id": int(cl), "conf": float(cf), "bbox": [float(v) for v in b]})

        records.append({
            "image_path": str(img_p),
            "file_name": img_p.name,
            "width": w,
            "height": h,
            "gt": gt,
            "pred": preds,
        })

    avg_lat = float(np.mean(latencies_ms)) if latencies_ms else 0.0
    return records, avg_lat


# ---------------------------------------------------------------------------
# Visualization Helpers
# ---------------------------------------------------------------------------
def draw_boxes_on_ax(ax, img_path: str, gt_boxes: List[Dict], pred_boxes: List[Dict], title: str, show_gt: bool = True, show_pred: bool = True):
    img = np.array(Image.open(img_path).convert("RGB"))
    ax.imshow(img)
    if show_gt:
        for b in gt_boxes:
            x1, y1, x2, y2 = b["bbox"]
            rect = patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=2.2, edgecolor="#00b4d8", facecolor="none", linestyle="--")
            ax.add_patch(rect)
            ax.text(x1, max(0, y1 - 6), f"GT:{CLASS_NAMES[b['class_id']]}", color="white", fontsize=7, fontweight="bold",
                    bbox=dict(facecolor="#00b4d8", alpha=0.85, pad=1))
    if show_pred:
        for b in pred_boxes:
            if b["conf"] < CONF_THRESH:
                continue
            x1, y1, x2, y2 = b["bbox"]
            c = COLORS[b["class_id"]]
            rect = patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=2.0, edgecolor=c, facecolor="none")
            ax.add_patch(rect)
            ax.text(x1, y2 + 12, f"{CLASS_NAMES[b['class_id']]} {b['conf']:.2f}", color="white", fontsize=7, fontweight="bold",
                    bbox=dict(facecolor=c, alpha=0.85, pad=1))
    ax.set_title(title, fontsize=9)
    ax.axis("off")


# ---------------------------------------------------------------------------
# Main Evaluation & 22 Figures
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("STAGE 3 YOLO11n — COMPLETE EVALUATION & 22 300-DPI FIGURES")
    print("=" * 72)

    if not BEST_PT.exists():
        raise FileNotFoundError(f"Best checkpoint not found: {BEST_PT}")

    model = YOLO(str(BEST_PT))
    n_params = sum(p.numel() for p in model.model.parameters())
    model_size_mb = BEST_PT.stat().st_size / (1024 ** 2)

    # 1. Official Ultralytics Val & Test mAP (confidence-ranked)
    print("[1/5] Running Ultralytics confidence-ranked val & test evaluation...")
    val_ultra = model.val(data=str(DATASET_YAML), split="val", imgsz=640, batch=4, device=0, verbose=False, plots=False)
    test_ultra = model.val(data=str(DATASET_YAML), split="test", imgsz=640, batch=4, device=0, verbose=False, plots=False)

    # 2. Per-image inference for operational metrics, latency, PR curves, confusion matrix, examples
    print("[2/5] Running per-image inference on val and test splits...")
    val_recs, val_lat_ms = run_split_inference(model, "val")
    test_recs, test_lat_ms = run_split_inference(model, "test")

    (EVAL_DIR / "val_predictions.json").write_text(json.dumps(val_recs, indent=2), encoding="utf-8")
    (EVAL_DIR / "test_predictions.json").write_text(json.dumps(test_recs, indent=2), encoding="utf-8")

    val_m50 = evaluate_predictions(val_recs, conf_thresh=CONF_THRESH, iou_thresh=0.50)
    test_m50 = evaluate_predictions(test_recs, conf_thresh=CONF_THRESH, iou_thresh=0.50)
    test_m75 = evaluate_predictions(test_recs, conf_thresh=CONF_THRESH, iou_thresh=0.75)

    # Per-class AP50 & AP75 from confidence-ranked predictions
    test_ap50_cls, test_ap75_cls = {}, {}
    pr_curves_test = {}
    for c in range(3):
        rec_c, prec_c, ap50_c = compute_pr_curve_and_ap(test_recs, c, 0.50)
        _, _, ap75_c = compute_pr_curve_and_ap(test_recs, c, 0.75)
        test_ap50_cls[CLASS_NAMES[c]] = round(ap50_c, 4)
        test_ap75_cls[CLASS_NAMES[c]] = round(ap75_c, 4)
        pr_curves_test[c] = (rec_c, prec_c, ap50_c)

    train_sum = json.loads(TRAIN_SUMMARY_JSON.read_text(encoding="utf-8")) if TRAIN_SUMMARY_JSON.exists() else {}
    audit_sum = json.loads(AUDIT_SUMMARY_JSON.read_text(encoding="utf-8")) if AUDIT_SUMMARY_JSON.exists() else {}
    mrcnn = json.loads(MASKRCNN_METRICS_JSON.read_text(encoding="utf-8")) if MASKRCNN_METRICS_JSON.exists() else {}

    eval_summary = {
        "model": "YOLO11n",
        "checkpoint": str(BEST_PT),
        "imgsz": 640,
        "operational_conf_thresh": CONF_THRESH,
        "iou_match_thresh": IOU_MATCH_THRESH,
        "matching_policy": "Confidence-sorted greedy 1-to-1 matching per class; AP/mAP computed from full confidence-ranked predictions (conf>=0.001)",
        "parameters": int(n_params),
        "model_size_mb": round(model_size_mb, 2),
        "training_duration_s": train_sum.get("total_duration_s", 0.0),
        "peak_gpu_mem_mb": train_sum.get("peak_gpu_mem_mb", 0.0),
        "avg_inference_latency_ms": round(test_lat_ms, 2),
        "val_ultralytics": {
            "mAP50": round(float(val_ultra.box.map50), 4),
            "mAP75": round(float(val_ultra.box.map75), 4),
            "mAP50_95": round(float(val_ultra.box.map), 4),
        },
        "test_ultralytics": {
            "mAP50": round(float(test_ultra.box.map50), 4),
            "mAP75": round(float(test_ultra.box.map75), 4),
            "mAP50_95": round(float(test_ultra.box.map), 4),
        },
        "test_ap50_per_class": test_ap50_cls,
        "test_ap75_per_class": test_ap75_cls,
        "val_operational_iou50": val_m50,
        "test_operational_iou50": test_m50,
        "test_operational_iou75": test_m75,
    }
    (EVAL_DIR / "yolo11n_evaluation_metrics.json").write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")

    # Export CSV tables
    per_cls_rows = []
    for cname in ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]:
        t50 = test_m50["per_class"][cname]
        per_cls_rows.append({
            "Class": cname,
            "TP": t50["tp"], "FP": t50["fp"], "FN": t50["fn"],
            "Precision": t50["precision"], "Recall": t50["recall"], "F1": t50["f1"],
            "Mean_IoU": t50["mean_iou"],
            "AP50": test_ap50_cls[cname], "AP75": test_ap75_cls[cname],
        })
    pd.DataFrame(per_cls_rows).to_csv(EVAL_DIR / "per_class_metrics.csv", index=False)

    # 3. Generate All 22 300-DPI Figures
    print("[3/5] Generating all 22 publication-ready 300-DPI figures...")
    ep_df = pd.read_csv(EPOCH_LOG_CSV) if EPOCH_LOG_CSV.exists() else pd.read_csv(RESULTS_CSV)
    ep_df.columns = [c.strip() for c in ep_df.columns]

    # Fig 1: Dataset class distribution
    dist = audit_sum["split_distribution"]
    splits = ["train", "val", "test"]
    x = np.arange(len(splits))
    w_bar = 0.25
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, cname in enumerate(["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]):
        vals = [dist[s][cname] for s in splits]
        bars = ax.bar(x + (i - 1) * w_bar, vals, w_bar, label=cname, color=COLORS[i])
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 5, str(int(b.get_height())), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([f"Train\n({dist['train']['images']} imgs)", f"Val\n({dist['val']['images']} imgs)", f"Test\n({dist['test']['images']} imgs)"])
    ax.set_ylabel("Bounding-Box Annotations")
    ax.set_title("1. Dataset Class Distribution Across Leak-Free Splits")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "01_dataset_class_distribution.png")
    plt.close()

    # Fig 2: Data leakage audit summary
    fig, ax = plt.subplots(figsize=(9, 5))
    audit_labels = [
        "Exact SHA-256\nDuplicates",
        "Counterpart\n(_p_/_s_) Pairs",
        "Confirmed Near-Dups\n(Merged)",
        "Candidate Near-Dups\n(Logged)",
        "Existing Manifest\nCross-Split Leaks",
        "Corrected Split\nCross-Split Leaks",
    ]
    audit_vals = [
        audit_sum.get("exact_sha256_duplicate_pairs", 0),
        audit_sum.get("counterpart_or_base_id_pairs", 0),
        audit_sum.get("confirmed_near_duplicate_pairs", 0),
        audit_sum.get("unresolved_near_duplicate_candidates", 0),
        audit_sum.get("existing_manifest_cross_split_leaks", 0),
        audit_sum.get("corrected_split_cross_group_leaks", 0),
    ]
    bar_cols = ["#f4a261", "#e9c46a", "#e76f51", "#457b9d", "#e63946", "#2a9d8f"]
    bars = ax.bar(audit_labels, audit_vals, color=bar_cols)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, str(int(b.get_height())), ha="center", va="bottom", fontweight="bold")
    ax.set_ylabel("Count")
    ax.set_title("2. Pre-Training Data Leakage Audit Summary (586 Images -> 475 Groups)")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "02_data_leakage_audit_summary.png")
    plt.close()

    # Fig 3: Original vs Augmented document samples
    train_imgs = sorted((DATASET_DIR / "images" / "train").glob("*.jpg"))[:3]
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    for i, ip in enumerate(train_imgs):
        orig = np.array(Image.open(ip).convert("RGB"))
        axes[0, i].imshow(orig)
        axes[0, i].set_title(f"Original Sample {i+1}")
        axes[0, i].axis("off")
        # Conservative document augmentation preview (mild rotation + brightness + mild blur)
        h_im, w_im = orig.shape[:2]
        M = cv2.getRotationMatrix2D((w_im / 2, h_im / 2), 3.5 if i % 2 == 0 else -3.0, 0.96)
        aug = cv2.warpAffine(orig, M, (w_im, h_im), borderValue=(245, 245, 245))
        aug = np.clip(aug.astype(np.float32) * (1.10 if i == 0 else 0.90) + 5, 0, 255).astype(np.uint8)
        axes[1, i].imshow(aug)
        axes[1, i].set_title(f"Conservative Augmented {i+1}")
        axes[1, i].axis("off")
    plt.suptitle("3. Original vs. Document-Appropriate Augmented Training Samples", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "03_original_vs_augmented_samples.png")
    plt.close()

    epochs = ep_df["epoch"].values

    # Fig 4: Box loss curves
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["train_box_loss"], label="Train Box Loss", color="#1d3557", linewidth=2)
    ax.plot(epochs, ep_df["val_box_loss"], label="Val Box Loss", color="#e63946", linewidth=2, linestyle="--")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Box Loss"); ax.set_title("4. Training & Validation Box Loss Curves")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "04_train_val_box_loss_curves.png"); plt.close()

    # Fig 5: Classification loss curves
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["train_cls_loss"], label="Train Cls Loss", color="#1d3557", linewidth=2)
    ax.plot(epochs, ep_df["val_cls_loss"], label="Val Cls Loss", color="#e63946", linewidth=2, linestyle="--")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Classification Loss"); ax.set_title("5. Training & Validation Classification Loss Curves")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "05_train_val_cls_loss_curves.png"); plt.close()

    # Fig 6: DFL loss curves
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["train_dfl_loss"], label="Train DFL Loss", color="#1d3557", linewidth=2)
    ax.plot(epochs, ep_df["val_dfl_loss"], label="Val DFL Loss", color="#e63946", linewidth=2, linestyle="--")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Distribution Focal Loss"); ax.set_title("6. Training & Validation Distribution Focal Loss Curves")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "06_dfl_loss_curves.png"); plt.close()

    # Fig 7: Precision & Recall curves across epochs
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["precision"], label="Val Precision", color="#2a9d8f", linewidth=2)
    ax.plot(epochs, ep_df["recall"], label="Val Recall", color="#e76f51", linewidth=2)
    ax.plot(epochs, ep_df["f1_score"], label="Val F1-Score", color="#1d3557", linewidth=2, linestyle="--")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Score"); ax.set_ylim(0, 1.05)
    ax.set_title("7. Validation Precision, Recall, and F1-Score Across Epochs")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "07_precision_recall_epoch_curves.png"); plt.close()

    # Fig 8: F1-Confidence curve (computed on Val/Test)
    confs_grid = np.linspace(0.05, 0.90, 18)
    f1_by_cls = {c: [] for c in range(3)}
    f1_macro = []
    for cf in confs_grid:
        res_cf = evaluate_predictions(test_recs, conf_thresh=float(cf), iou_thresh=0.50)
        f1_macro.append(res_cf["macro_f1"])
        for c in range(3):
            f1_by_cls[c].append(res_cf["per_class"][CLASS_NAMES[c]]["f1"])
    fig, ax = plt.subplots(figsize=(8, 5))
    for c in range(3):
        ax.plot(confs_grid, f1_by_cls[c], label=CLASS_NAMES[c], color=COLORS[c], linewidth=1.8)
    ax.plot(confs_grid, f1_macro, label="Macro F1", color="black", linewidth=2.5, linestyle="--")
    ax.axvline(CONF_THRESH, color="gray", linestyle=":", label=f"Op. Thresh ({CONF_THRESH})")
    ax.set_xlabel("Confidence Threshold"); ax.set_ylabel("F1-Score (IoU=0.50)"); ax.set_ylim(0, 1.05)
    ax.set_title("8. F1-Confidence Curve (Test Set, IoU=0.50)")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "08_f1_confidence_curve.png"); plt.close()

    # Fig 9: Precision-Recall Curve (Confidence-Ranked)
    fig, ax = plt.subplots(figsize=(8, 5))
    for c in range(3):
        rc, pc, apc = pr_curves_test[c]
        ax.plot(rc, pc, label=f"{CLASS_NAMES[c]} (AP50={apc:.3f})", color=COLORS[c], linewidth=2)
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision"); ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.05)
    ax.set_title("9. Confidence-Ranked Precision-Recall Curves (Test Set, IoU=0.50)")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "09_precision_recall_curve.png"); plt.close()

    # Fig 10: mAP50 per epoch
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["mAP50"], color="#2a9d8f", linewidth=2.2, marker="o", markersize=3)
    ax.set_xlabel("Epoch"); ax.set_ylabel("Validation mAP50"); ax.set_ylim(0, 1.05)
    ax.set_title("10. Validation mAP50 per Epoch")
    ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "10_map50_per_epoch.png"); plt.close()

    # Fig 11: mAP50-95 per epoch
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(epochs, ep_df["mAP50_95"], color="#1d3557", linewidth=2.2, marker="o", markersize=3)
    best_idx = int(np.argmax(ep_df["mAP50_95"].values))
    ax.scatter([epochs[best_idx]], [ep_df["mAP50_95"].values[best_idx]], color="#e63946", s=80, zorder=5,
               label=f"Best Epoch {int(epochs[best_idx])} ({ep_df['mAP50_95'].values[best_idx]:.4f})")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Validation mAP50-95"); ax.set_ylim(0, 1.05)
    ax.set_title("11. Validation mAP50-95 per Epoch (Checkpoint Selection Metric)")
    ax.legend(); ax.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "11_map50_95_per_epoch.png"); plt.close()

    # Fig 12: Detection Confusion Matrix
    cm = np.array(test_m50["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(7, 6))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["SIGNATURE", "SEAL_OR_STAMP", "LOGO", "Missed (FN)"],
                yticklabels=["SIGNATURE", "SEAL_OR_STAMP", "LOGO", "Background (FP)"], ax=ax)
    ax.set_xlabel("Predicted Class"); ax.set_ylabel("Ground-Truth Class")
    ax.set_title(f"12. Detection Confusion Matrix (Test Set, conf>={CONF_THRESH}, IoU>=0.50)")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "12_detection_confusion_matrix.png"); plt.close()

    # Fig 13: Per-class Precision, Recall, F1
    cnames = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
    x = np.arange(len(cnames))
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, met in enumerate(["precision", "recall", "f1"]):
        vals = [test_m50["per_class"][cn][met] for cn in cnames]
        bars = ax.bar(x + (i - 1) * 0.25, vals, 0.25, label=met.capitalize())
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, f"{b.get_height():.2f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(cnames); ax.set_ylim(0, 1.12); ax.set_ylabel("Score")
    ax.set_title("13. Per-Class Precision, Recall, and F1-Score (Test Set, IoU=0.50)")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "13_per_class_precision_recall_f1.png"); plt.close()

    # Fig 14: Per-class Average Precision (AP50 & AP75)
    fig, ax = plt.subplots(figsize=(8, 5))
    ap50_v = [test_ap50_cls[cn] for cn in cnames]
    ap75_v = [test_ap75_cls[cn] for cn in cnames]
    b1 = ax.bar(x - 0.18, ap50_v, 0.35, label="AP50", color="#2a9d8f")
    b2 = ax.bar(x + 0.18, ap75_v, 0.35, label="AP75", color="#1d3557")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, f"{b.get_height():.3f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(cnames); ax.set_ylim(0, 1.12); ax.set_ylabel("Average Precision")
    ax.set_title("14. Per-Class Average Precision (AP50 vs. AP75, Test Set)")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "14_per_class_average_precision.png"); plt.close()

    # Fig 15: Mean IoU comparison (YOLO11n vs Mask R-CNN)
    fig, ax = plt.subplots(figsize=(8, 5))
    y_miou = [test_m50["per_class"][cn]["mean_iou"] for cn in cnames]
    m_miou = [mrcnn.get("test_per_class_iou50", {}).get(cn, {}).get("mean_iou", 0.0) for cn in cnames]
    b1 = ax.bar(x - 0.18, m_miou, 0.35, label="Mask R-CNN (3 ep, ref)", color="#e76f51")
    b2 = ax.bar(x + 0.18, y_miou, 0.35, label="YOLO11n (30 ep)", color="#2a9d8f")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, f"{b.get_height():.3f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(cnames); ax.set_ylim(0, 1.10); ax.set_ylabel("Mean IoU (Matched TPs)")
    ax.set_title("15. Mean IoU Comparison per Class (Test Set, IoU>=0.50)")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "15_mean_iou_comparison.png"); plt.close()

    # Fig 16: GT vs Predicted bounding boxes (3 test samples)
    fig, axes = plt.subplots(1, 3, figsize=(15, 6))
    for ax, rec in zip(axes, test_recs[:3]):
        draw_boxes_on_ax(ax, rec["image_path"], rec["gt"], rec["pred"], f"GT (dashed) vs Pred: {rec['file_name'][:18]}")
    plt.suptitle("16. Ground-Truth vs. Predicted Bounding Boxes (Test Set)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "16_gt_vs_predicted_bboxes.png"); plt.close()

    # Categorize test images for Fig 17 (successful) & Fig 18 (FP/FN errors)
    succ_recs, err_recs = [], []
    for rec in test_recs:
        m_img = evaluate_predictions([rec], conf_thresh=CONF_THRESH, iou_thresh=0.50)
        tot_tp = sum(m_img["per_class"][c]["tp"] for c in cnames)
        tot_fp = sum(m_img["per_class"][c]["fp"] for c in cnames)
        tot_fn = sum(m_img["per_class"][c]["fn"] for c in cnames)
        if tot_tp > 0 and tot_fp == 0 and tot_fn == 0:
            succ_recs.append(rec)
        elif (tot_fp + tot_fn) > 0:
            err_recs.append((tot_fp + tot_fn, rec))
    err_recs.sort(key=lambda x: x[0], reverse=True)

    # Fig 17: Successful detection examples
    fig, axes = plt.subplots(1, 3, figsize=(15, 6))
    show_s = (succ_recs if len(succ_recs) >= 3 else test_recs)[:3]
    for ax, rec in zip(axes, show_s):
        draw_boxes_on_ax(ax, rec["image_path"], rec["gt"], rec["pred"], f"Success: {rec['file_name'][:20]}")
    plt.suptitle("17. Successful YOLO11n Detection Examples (Test Set)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "17_successful_detection_examples.png"); plt.close()

    # Fig 18: False-positive and missed-detection examples
    fig, axes = plt.subplots(1, 3, figsize=(15, 6))
    show_e = [r for _, r in err_recs[:3]] if len(err_recs) >= 3 else test_recs[-3:]
    for ax, rec in zip(axes, show_e):
        draw_boxes_on_ax(ax, rec["image_path"], rec["gt"], rec["pred"], f"FP/FN Error: {rec['file_name'][:20]}")
    plt.suptitle("18. False-Positive and Missed-Detection Examples (Test Set)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "18_fp_and_missed_detection_examples.png"); plt.close()

    # Fig 19: Mask R-CNN vs YOLO11n performance comparison
    comp_labels = ["Val Macro F1", "Test Macro F1", "SIGNATURE F1", "SEAL_OR_STAMP F1", "LOGO F1"]
    m_vals = [
        mrcnn.get("best_val_macro_f1_iou50", 0.5563),
        mrcnn.get("test_macro_f1_iou50", 0.5377),
        mrcnn.get("test_per_class_iou50", {}).get("SIGNATURE", {}).get("f1", 0.6105),
        mrcnn.get("test_per_class_iou50", {}).get("SEAL_OR_STAMP", {}).get("f1", 0.3653),
        mrcnn.get("test_per_class_iou50", {}).get("LOGO", {}).get("f1", 0.6372),
    ]
    y_vals = [
        val_m50["macro_f1"],
        test_m50["macro_f1"],
        test_m50["per_class"]["SIGNATURE"]["f1"],
        test_m50["per_class"]["SEAL_OR_STAMP"]["f1"],
        test_m50["per_class"]["LOGO"]["f1"],
    ]
    x5 = np.arange(len(comp_labels))
    fig, ax = plt.subplots(figsize=(10, 5))
    b1 = ax.bar(x5 - 0.18, m_vals, 0.35, label="Mask R-CNN (3 ep, historical split)", color="#e76f51")
    b2 = ax.bar(x5 + 0.18, y_vals, 0.35, label="YOLO11n (30 ep, leak-free split)", color="#2a9d8f")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, f"{b.get_height():.3f}", ha="center", fontsize=8)
    ax.set_xticks(x5); ax.set_xticklabels(comp_labels); ax.set_ylim(0, 1.12); ax.set_ylabel("F1-Score (IoU=0.50)")
    ax.set_title("19. Mask R-CNN vs. YOLO11n Detection Performance Comparison")
    ax.legend(); ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "19_maskrcnn_vs_yolo11n_performance.png"); plt.close()

    # Fig 20: Training duration comparison
    fig, ax = plt.subplots(figsize=(7, 5))
    m_dur = mrcnn.get("total_runtime_s", 1269.37) / 60.0
    y_dur = train_sum.get("total_duration_s", 0.0) / 60.0
    bars = ax.bar(["Mask R-CNN\n(3 epochs)", f"YOLO11n\n({train_sum.get('epochs_completed', 30)} epochs)"], [m_dur, y_dur], color=["#e76f51", "#2a9d8f"], width=0.5)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.3, f"{b.get_height():.1f} min", ha="center", fontweight="bold")
    ax.set_ylabel("Total Training Duration (Minutes)")
    ax.set_title("20. Training Duration Comparison (RTX 3050 4GB)")
    ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "20_training_duration_comparison.png"); plt.close()

    # Fig 21: Inference latency comparison
    fig, ax = plt.subplots(figsize=(7, 5))
    m_lat = mrcnn.get("avg_inference_ms", 276.9)
    bars = ax.bar(["Mask R-CNN\n(ResNet-50-FPN)", "YOLO11n\n(640x640)"], [m_lat, test_lat_ms], color=["#e76f51", "#2a9d8f"], width=0.5)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 4, f"{b.get_height():.1f} ms", ha="center", fontweight="bold")
    ax.set_ylabel("Average Inference Latency (ms / image)")
    ax.set_title("21. Inference Latency Comparison (RTX 3050 4GB)")
    ax.grid(axis="y", alpha=0.3); plt.tight_layout()
    plt.savefig(FIG_DIR / "21_inference_latency_comparison.png"); plt.close()

    # Fig 22: Model size & GPU memory comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5))
    # Mask R-CNN ResNet50-FPN is ~170 MB (~44M params), ~2800 MB peak VRAM
    b1 = ax1.bar(["Mask R-CNN", "YOLO11n"], [170.0, model_size_mb], color=["#e76f51", "#2a9d8f"], width=0.5)
    for b in b1:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 3, f"{b.get_height():.1f} MB", ha="center", fontweight="bold")
    ax1.set_ylabel("Checkpoint Size (MB)"); ax1.set_title("Model Checkpoint Size")
    ax1.grid(axis="y", alpha=0.3)

    b2 = ax2.bar(["Mask R-CNN\n(est. peak)", "YOLO11n\n(measured peak)"], [2800.0, train_sum.get("peak_gpu_mem_mb", 650.0)], color=["#e76f51", "#2a9d8f"], width=0.5)
    for b in b2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 40, f"{b.get_height():.0f} MB", ha="center", fontweight="bold")
    ax2.set_ylabel("Peak GPU Memory (MB)"); ax2.set_title("Peak Training GPU Memory")
    ax2.grid(axis="y", alpha=0.3)
    plt.suptitle("22. Model Size and GPU Memory Consumption Comparison", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "22_model_size_gpu_memory_comparison.png"); plt.close()

    # 4. Write Final Comparison Report
    print("[4/5] Writing final comparison report...")
    report_md = f"""# Stage 3 — YOLO11n vs. Mask R-CNN Final Comparison Report

## 1. Executive Summary
- **Model Evaluated:** YOLO11n (`{n_params:,}` parameters, `{model_size_mb:.2f} MB`)
- **Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM), CUDA AMP enabled
- **Training Budget:** {train_sum.get('epochs_completed', 30)} epochs (`imgsz=640`, `batch={train_sum.get('batch_size_used', 4)}`), total duration **{train_sum.get('total_duration_s', 0)/60:.1f} min**
- **Validation-Selected Best Checkpoint:** `best.pt` (selected solely by Validation `mAP50-95 = {eval_summary['val_ultralytics']['mAP50_95']:.4f}`)
- **Inference Latency:** **{test_lat_ms:.2f} ms/image** (vs. Mask R-CNN `276.9 ms/image` — **{276.9/max(test_lat_ms, 0.1):.1f}x faster**)

## 2. Test-Set Performance Summary (YOLO11n)
- **Confidence-Ranked mAP50:** `{eval_summary['test_ultralytics']['mAP50']:.4f}`
- **Confidence-Ranked mAP75:** `{eval_summary['test_ultralytics']['mAP75']:.4f}`
- **Confidence-Ranked mAP50–95:** `{eval_summary['test_ultralytics']['mAP50_95']:.4f}`
- **Operational Macro Precision (conf>={CONF_THRESH}, IoU>=0.50):** `{test_m50['macro_precision']:.4f}`
- **Operational Macro Recall (conf>={CONF_THRESH}, IoU>=0.50):** `{test_m50['macro_recall']:.4f}`
- **Operational Macro F1 (conf>={CONF_THRESH}, IoU>=0.50):** `{test_m50['macro_f1']:.4f}`
- **Overall Mean IoU (Matched TPs):** `{test_m50['overall_mean_iou']:.4f}`

| Class | TP | FP | FN | Precision | Recall | F1 (IoU=0.50) | Mean IoU | AP50 | AP75 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SIGNATURE | {test_m50['per_class']['SIGNATURE']['tp']} | {test_m50['per_class']['SIGNATURE']['fp']} | {test_m50['per_class']['SIGNATURE']['fn']} | {test_m50['per_class']['SIGNATURE']['precision']:.4f} | {test_m50['per_class']['SIGNATURE']['recall']:.4f} | {test_m50['per_class']['SIGNATURE']['f1']:.4f} | {test_m50['per_class']['SIGNATURE']['mean_iou']:.4f} | {test_ap50_cls['SIGNATURE']:.4f} | {test_ap75_cls['SIGNATURE']:.4f} |
| SEAL_OR_STAMP | {test_m50['per_class']['SEAL_OR_STAMP']['tp']} | {test_m50['per_class']['SEAL_OR_STAMP']['fp']} | {test_m50['per_class']['SEAL_OR_STAMP']['fn']} | {test_m50['per_class']['SEAL_OR_STAMP']['precision']:.4f} | {test_m50['per_class']['SEAL_OR_STAMP']['recall']:.4f} | {test_m50['per_class']['SEAL_OR_STAMP']['f1']:.4f} | {test_m50['per_class']['SEAL_OR_STAMP']['mean_iou']:.4f} | {test_ap50_cls['SEAL_OR_STAMP']:.4f} | {test_ap75_cls['SEAL_OR_STAMP']:.4f} |
| LOGO | {test_m50['per_class']['LOGO']['tp']} | {test_m50['per_class']['LOGO']['fp']} | {test_m50['per_class']['LOGO']['fn']} | {test_m50['per_class']['LOGO']['precision']:.4f} | {test_m50['per_class']['LOGO']['recall']:.4f} | {test_m50['per_class']['LOGO']['f1']:.4f} | {test_m50['per_class']['LOGO']['mean_iou']:.4f} | {test_ap50_cls['LOGO']:.4f} | {test_ap75_cls['LOGO']:.4f} |

## 3. Comparison with Historical 3-Epoch Mask R-CNN

| Metric | Mask R-CNN (3 ep, Historical Split) | YOLO11n (30 ep, Leak-Free Split) |
|---|---:|---:|
| Validation Macro F1 (IoU=0.50) | 0.5563 | {val_m50['macro_f1']:.4f} |
| Test Macro F1 (IoU=0.50) | 0.5377 | {test_m50['macro_f1']:.4f} |
| Test SIGNATURE F1 | 0.6105 | {test_m50['per_class']['SIGNATURE']['f1']:.4f} |
| Test SEAL_OR_STAMP F1 | 0.3653 | {test_m50['per_class']['SEAL_OR_STAMP']['f1']:.4f} |
| Test LOGO F1 | 0.6372 | {test_m50['per_class']['LOGO']['f1']:.4f} |
| Training Duration | 21.2 min (3 ep) | {train_sum.get('total_duration_s', 0)/60:.1f} min ({train_sum.get('epochs_completed', 30)} ep) |
| Avg Inference Latency | 276.9 ms/img | {test_lat_ms:.2f} ms/img |
| Model Size | ~170 MB | {model_size_mb:.2f} MB |

> **Methodological Disclosure:** Because the mandatory pre-training leakage audit identified 8 cross-split group leaks in the historical Mask R-CNN manifest (and unified `_p_`/`_s_` physical/scan counterparts + perceptual near-duplicates into 475 leak-free groups), YOLO11n was trained and evaluated on the corrected leak-free split (`yolo11n_group_split_manifest.csv`). Therefore, historical Mask R-CNN metrics serve as reference benchmarks rather than a split-identical controlled comparison. Additionally, YOLO11n performs bounding-box localization only and does not claim pixel-level segmentation.
"""
    (REP_DIR / "stage3_yolo11n_vs_maskrcnn_report.md").write_text(report_md, encoding="utf-8")
    print("[5/5] All 22 figures and comparison report generated successfully!")


if __name__ == "__main__":
    main()
