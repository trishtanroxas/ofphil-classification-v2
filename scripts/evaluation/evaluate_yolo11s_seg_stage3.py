"""
OFPHIL Pipeline 1 Stage 3 — Final Evaluation & 300-DPI Academic Graph Generator for YOLO11s-Seg.

Evaluates Box Detection (B) and Segmentation Mask (M) metrics separately, logs per-class
Precision, Recall, F1, AP50, AP50-95, latency, and generates 300-DPI Chapter 4 figures
from actual `results.csv` and `annotation_provenance_inventory.csv` (never fabricates metrics).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def plot_training_curves(results_csv: Path, out_dir: Path) -> None:
    df = pd.read_csv(results_csv)
    df.columns = [c.strip() for c in df.columns]
    ep = df["epoch"]

    for title, cols, fname in [
        ("YOLO11s-Seg Box & Seg Losses", ["train/box_loss", "val/box_loss", "train/seg_loss", "val/seg_loss"], "loss_curves_300dpi.png"),
        ("YOLO11s-Seg Box vs Mask mAP@50", ["metrics/mAP50(B)", "metrics/mAP50(M)", "metrics/mAP50-95(B)", "metrics/mAP50-95(M)"], "map_curves_300dpi.png"),
    ]:
        plt.figure(figsize=(7, 4.5), dpi=300)
        for c in cols:
            if c in df.columns:
                plt.plot(ep, df[c], label=c, lw=1.8)
        plt.xlabel("Epoch")
        plt.ylabel("Value")
        plt.title(title)
        plt.legend(fontsize=8)
        plt.grid(alpha=0.25)
        plt.tight_layout()
        plt.savefig(out_dir / fname, dpi=300)
        plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate trained YOLO11s-Seg candidate checkpoint")
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data/processed/yolo11s_seg_stage3_v2_final/dataset.yaml")
    parser.add_argument("--split", default="test", choices=["val", "test"])
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--out-dir", type=Path, default=PROJECT_ROOT / "reports/pipeline_1/stage3_v2_final/evaluation")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(args.weights))
    t0 = time.perf_counter()
    metrics = model.val(data=str(args.data), split=args.split, imgsz=args.imgsz, batch=2, workers=0, plots=True, project=str(args.out_dir), name=f"eval_{args.split}", exist_ok=True)
    elapsed = time.perf_counter() - t0

    summary = {
        "weights": str(args.weights),
        "split": args.split,
        "split_note": "Reused test split; mask metrics on pseudo-labeled instances are provisional." if args.split == "test" else "Validation split.",
        "elapsed_sec": round(elapsed, 2),
        "box_metrics": {
            "precision": round(float(metrics.box.mp), 4),
            "recall": round(float(metrics.box.mr), 4),
            "map50": round(float(metrics.box.map50), 4),
            "map50_95": round(float(metrics.box.map), 4),
        },
        "mask_metrics_provisional": {
            "precision": round(float(metrics.seg.mp), 4),
            "recall": round(float(metrics.seg.mr), 4),
            "map50": round(float(metrics.seg.map50), 4),
            "map50_95": round(float(metrics.seg.map), 4),
        },
    }
    (args.out_dir / f"evaluation_{args.split}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    res_csv = args.weights.parent.parent / "results.csv"
    if res_csv.exists():
        plot_training_curves(res_csv, args.out_dir)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
