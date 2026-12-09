"""
OFPHIL — Stage 3 Document Element Localization: YOLO11s Training & Locked Test Evaluation
Trains pretrained yolo11s.pt on data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml:
  - imgsz=640, batch=2, epochs=100, patience=15, amp=True, optimizer=AdamW
  - fliplr=0.0, flipud=0.0, mosaic=0.0, mixup=0.0, copy_paste=0.0 (document-appropriate aug only)
  - Evaluates best.pt on independent locked test split
  - Generates 300-DPI performance curves, sample test overlays, evaluation_results.json, and notebook
  - Does NOT activate YOLO11s in production or modify existing YOLO11n checkpoints.
"""
import csv
import json
import shutil
import time
from pathlib import Path

import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[2]
DATA_YAML = ROOT / "data" / "processed" / "pipeline1_final_v2" / "stage3_yolo11s_v1" / "dataset.yaml"
PROJECT_DIR = ROOT / "models" / "pipeline_1" / "stage_03_element_localization"
RUN_NAME = "yolo11s_v1"
REPORT_DIR = ROOT / "reports" / "pipeline_1" / "yolo11s_v1"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def save_300dpi_curves(results_csv: Path, out_png: Path):
    rows = list(csv.DictReader(results_csv.open(encoding="utf-8")))
    if not rows:
        return
    def col(name):
        for k in rows[0].keys():
            if k.strip() == name:
                return [float(r[k]) for r in rows]
        return []

    epochs = col("epoch")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    axes[0].plot(epochs, col("train/box_loss"), label="Train Box")
    axes[0].plot(epochs, col("val/box_loss"), label="Val Box")
    axes[0].plot(epochs, col("train/cls_loss"), label="Train Cls", linestyle="--")
    axes[0].plot(epochs, col("val/cls_loss"), label="Val Cls", linestyle="--")
    axes[0].set_title("YOLO11s Training & Validation Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    p_vals = col("metrics/precision(B)")
    r_vals = col("metrics/recall(B)")
    f1_vals = [2 * p * r / (p + r + 1e-8) for p, r in zip(p_vals, r_vals)]
    axes[1].plot(epochs, p_vals, label="Precision")
    axes[1].plot(epochs, r_vals, label="Recall")
    axes[1].plot(epochs, f1_vals, label="F1-Score", lw=2)
    axes[1].set_title("Validation Precision, Recall & F1")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    axes[2].plot(epochs, col("metrics/mAP50(B)"), label="mAP50", lw=2)
    axes[2].plot(epochs, col("metrics/mAP50-95(B)"), label="mAP50-95", lw=2)
    axes[2].set_title("Validation mAP50 & mAP50-95")
    axes[2].set_xlabel("Epoch")
    axes[2].legend()
    axes[2].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_png, dpi=300)
    plt.close()


def save_notebook(report_dir: Path):
    nb = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# OFPHIL — Stage 3 YOLO11s Document Element Localization Evaluation\n",
                    "Evaluates `yolo11s_v1/weights/best.pt` on the independent locked test set (`stage3_yolo11s_v1`)."
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import json\n",
                    "from pathlib import Path\n",
                    "res = json.loads(Path('evaluation_results.json').read_text(encoding='utf-8'))\n",
                    "print('Model:', res['model'])\n",
                    "print('Locked Test Overall:', res['test_overall'])\n",
                    "print('Per-Class:', res['test_per_class'])\n",
                ],
            },
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (report_dir / "YOLO11s_Stage3_Evaluation.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def main():
    device = 0 if torch.cuda.is_available() else "cpu"
    print(f"[YOLO11s] Starting training on device={device} ({torch.cuda.get_device_name(0) if device == 0 else 'CPU'})", flush=True)
    if device == 0:
        torch.cuda.reset_peak_memory_stats()

    t0 = time.time()
    model = YOLO("yolo11s.pt")
    train_res = model.train(
        data=str(DATA_YAML),
        epochs=100,
        patience=15,
        imgsz=640,
        batch=2,
        device=device,
        workers=0,
        amp=True,
        optimizer="AdamW",
        lr0=5e-4,
        weight_decay=5e-4,
        fliplr=0.0,
        flipud=0.0,
        mosaic=0.0,
        mixup=0.0,
        copy_paste=0.0,
        degrees=3.0,
        translate=0.05,
        scale=0.15,
        hsv_h=0.01,
        hsv_s=0.25,
        hsv_v=0.20,
        project=str(PROJECT_DIR),
        name=RUN_NAME,
        exist_ok=True,
        seed=42,
        plots=True,
        verbose=True,
    )
    train_dur = round(time.time() - t0, 1)
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device == 0 else 0.0

    run_dir = Path(train_res.save_dir)
    best_pt = run_dir / "weights" / "best.pt"
    results_csv = run_dir / "results.csv"

    # Generate 300-DPI training curves
    if results_csv.exists():
        save_300dpi_curves(results_csv, REPORT_DIR / "yolo11s_training_curves_300dpi.png")
        shutil.copy2(results_csv, REPORT_DIR / "results.csv")

    # Copy Ultralytics validation plots
    for plot_name in [
        "confusion_matrix.png", "confusion_matrix_normalized.png",
        "PR_curve.png", "F1_curve.png", "P_curve.png", "R_curve.png", "results.png",
        "BoxPR_curve.png", "BoxF1_curve.png", "BoxP_curve.png", "BoxR_curve.png",
    ]:
        p = run_dir / plot_name
        if p.exists():
            shutil.copy2(p, REPORT_DIR / plot_name)

    # Independent locked test-set evaluation
    best_model = YOLO(str(best_pt))
    test_metrics = best_model.val(
        data=str(DATA_YAML),
        split="test",
        imgsz=640,
        batch=2,
        device=device,
        workers=0,
        plots=True,
        project=str(REPORT_DIR),
        name="locked_test_eval",
        exist_ok=True,
    )

    p = float(test_metrics.box.mp)
    r = float(test_metrics.box.mr)
    f1 = 2 * p * r / (p + r + 1e-8)
    map50 = float(test_metrics.box.map50)
    map50_95 = float(test_metrics.box.map)
    names = test_metrics.names

    per_class = {}
    for idx, cname in names.items():
        cp = float(test_metrics.box.p[idx]) if idx < len(test_metrics.box.p) else 0.0
        cr = float(test_metrics.box.r[idx]) if idx < len(test_metrics.box.r) else 0.0
        cf1 = 2 * cp * cr / (cp + cr + 1e-8)
        cmap50 = float(test_metrics.box.ap50[idx]) if idx < len(test_metrics.box.ap50) else 0.0
        cmap = float(test_metrics.box.ap[idx]) if idx < len(test_metrics.box.ap) else 0.0
        per_class[cname] = {
            "precision": round(cp, 4),
            "recall": round(cr, 4),
            "f1": round(cf1, 4),
            "mAP50": round(cmap50, 4),
            "mAP50_95": round(cmap, 4),
        }

    # Generate 8 sample test detection overlays
    test_imgs = sorted((ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1/images/test").glob("*.jpg"))[:8]
    if test_imgs:
        best_model.predict(
            source=[str(x) for x in test_imgs],
            imgsz=640,
            conf=0.25,
            device=device,
            save=True,
            project=str(REPORT_DIR),
            name="test_overlays",
            exist_ok=True,
            verbose=False,
        )

    save_notebook(REPORT_DIR)

    eval_out = {
        "model": "YOLO11s",
        "activated_in_production": False,
        "dataset_yaml": str(DATA_YAML.relative_to(ROOT)),
        "best_checkpoint": str(best_pt.relative_to(ROOT)),
        "training_duration_s": train_dur,
        "peak_vram_mb": peak_vram_mb,
        "inference_speed_ms": {k: round(float(v), 2) for k, v in test_metrics.speed.items()},
        "test_overall": {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "mAP50": round(map50, 4),
            "mAP50_95": round(map50_95, 4),
        },
        "test_per_class": per_class,
    }
    (REPORT_DIR / "evaluation_results.json").write_text(json.dumps(eval_out, indent=2), encoding="utf-8")
    print("[YOLO11s] COMPLETE! Test Overall:", eval_out["test_overall"], "Per-Class:", per_class, flush=True)


if __name__ == "__main__":
    main()
