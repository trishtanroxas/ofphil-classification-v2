"""
Stage 3 — YOLO11n Training Script (Document-Appropriate Augmentation + Live Epoch Monitoring).

Usage:
  Smoke test (1 epoch):
    python stage3_yolo11n_train.py --smoke-test
  Full 30-epoch training:
    python stage3_yolo11n_train.py --epochs 30 --batch 4 --imgsz 640
  Resume from last.pt:
    python stage3_yolo11n_train.py --resume
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import torch
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[4]
EXP_DIR = PROJECT_ROOT / "experiments" / "runs" / "stage3_yolo11n"
DATASET_YAML = EXP_DIR / "dataset" / "dataset.yaml"
LOG_DIR = EXP_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_aug_config() -> Dict[str, Any]:
    """Conservative document-appropriate augmentation settings (training only)."""
    return {
        "degrees": 5.0,          # Mild rotation (+/- 5 deg)
        "translate": 0.05,       # Small translation (5%)
        "scale": 0.15,           # Mild scaling (+/- 15%)
        "shear": 0.0,            # No shear
        "perspective": 0.0005,   # Very mild perspective distortion
        "hsv_h": 0.01,           # Minimal hue shift
        "hsv_s": 0.20,           # Mild saturation variation
        "hsv_v": 0.25,           # Mild brightness/contrast variation
        "fliplr": 0.0,           # Horizontal flip DISABLED for documents
        "flipud": 0.0,           # Vertical flip DISABLED for documents
        "mosaic": 0.0,           # Mosaic DISABLED (prevents cropping/splitting objects)
        "mixup": 0.0,            # MixUp DISABLED
        "copy_paste": 0.0,       # Copy-paste DISABLED
        "erasing": 0.0,          # Random erasing DISABLED
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 3 YOLO11n Training")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--smoke-test", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    if not DATASET_YAML.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {DATASET_YAML}")

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is not available! Aborting.")

    gpu_name = torch.cuda.get_device_name(0)
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
    print(f"[GPU] {gpu_name} ({vram_gb:.2f} GB VRAM) | PyTorch {torch.__version__}")

    aug_cfg = get_aug_config()
    (EXP_DIR / "augmentation_config.json").write_text(json.dumps(aug_cfg, indent=2), encoding="utf-8")

    epochs = 1 if args.smoke_test else args.epochs
    run_name = "smoke_test" if args.smoke_test else "train_30ep"
    project_dir = str(EXP_DIR / "checkpoints")

    if args.resume:
        last_pt = EXP_DIR / "checkpoints" / "train_30ep" / "weights" / "last.pt"
        if not last_pt.exists():
            raise FileNotFoundError(f"Cannot resume; {last_pt} not found.")
        model = YOLO(str(last_pt))
    else:
        model = YOLO("yolo11n.pt")

    # Live epoch monitoring state
    epoch_records: List[Dict[str, Any]] = []
    epoch_start_time = [time.time()]
    train_start_time = time.time()
    best_map50_95 = [-1.0]

    csv_path = LOG_DIR / ("smoke_epoch_metrics.csv" if args.smoke_test else "epoch_metrics.csv")

    def on_train_epoch_start(trainer) -> None:
        epoch_start_time[0] = time.time()

    def on_fit_epoch_end(trainer) -> None:
        ep = trainer.epoch + 1
        tot = trainer.epochs
        dur = time.time() - epoch_start_time[0]
        elapsed = time.time() - train_start_time
        eta = (elapsed / ep) * (tot - ep) if ep > 0 else 0.0

        # Losses (Ultralytics 8.4+ uses dict or tensor for trainer.tloss)
        tloss = trainer.tloss
        if isinstance(tloss, dict):
            vals = list(tloss.values())
            t_box = float(tloss.get("box_loss", vals[0] if len(vals) > 0 else 0.0))
            t_cls = float(tloss.get("cls_loss", vals[1] if len(vals) > 1 else 0.0))
            t_dfl = float(tloss.get("dfl_loss", vals[2] if len(vals) > 2 else 0.0))
        elif tloss is not None and len(tloss) >= 3:
            t_box, t_cls, t_dfl = float(tloss[0]), float(tloss[1]), float(tloss[2])
        else:
            t_box = t_cls = t_dfl = 0.0

        m = trainer.metrics or {}
        v_box = float(m.get("val/box_loss", 0.0))
        v_cls = float(m.get("val/cls_loss", 0.0))
        v_dfl = float(m.get("val/dfl_loss", 0.0))
        prec = float(m.get("metrics/precision(B)", 0.0))
        rec = float(m.get("metrics/recall(B)", 0.0))
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        map50 = float(m.get("metrics/mAP50(B)", 0.0))
        map50_95 = float(m.get("metrics/mAP50-95(B)", 0.0))

        lr = float(trainer.optimizer.param_groups[0]["lr"]) if trainer.optimizer else 0.0
        gpu_mem_mb = torch.cuda.max_memory_allocated() / (1024 ** 2) if torch.cuda.is_available() else 0.0
        is_best = map50_95 > best_map50_95[0]
        if is_best:
            best_map50_95[0] = map50_95

        row = {
            "epoch": ep,
            "total_epochs": tot,
            "train_box_loss": round(t_box, 5),
            "train_cls_loss": round(t_cls, 5),
            "train_dfl_loss": round(t_dfl, 5),
            "val_box_loss": round(v_box, 5),
            "val_cls_loss": round(v_cls, 5),
            "val_dfl_loss": round(v_dfl, 5),
            "precision": round(prec, 5),
            "recall": round(rec, 5),
            "f1_score": round(f1, 5),
            "mAP50": round(map50, 5),
            "mAP50_95": round(map50_95, 5),
            "lr": round(lr, 7),
            "gpu_mem_mb": round(gpu_mem_mb, 1),
            "epoch_duration_s": round(dur, 2),
            "eta_s": round(eta, 1),
            "is_best": is_best,
        }
        epoch_records.append(row)

        # Write incrementally to CSV
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row.keys()))
            w.writeheader()
            w.writerows(epoch_records)

        best_tag = " *BEST*" if is_best else ""
        print(
            f"[EPOCH {ep:02d}/{tot:02d}] "
            f"t_box={t_box:.4f} t_cls={t_cls:.4f} t_dfl={t_dfl:.4f} | "
            f"v_box={v_box:.4f} v_cls={v_cls:.4f} | "
            f"P={prec:.4f} R={rec:.4f} F1={f1:.4f} mAP50={map50:.4f} mAP50-95={map50_95:.4f} | "
            f"lr={lr:.6f} GPU={gpu_mem_mb:.0f}MB {dur:.1f}s ETA={eta:.0f}s{best_tag}",
            flush=True,
        )

    model.add_callback("on_train_epoch_start", on_train_epoch_start)
    model.add_callback("on_fit_epoch_end", on_fit_epoch_end)

    batch = args.batch
    while batch >= 1:
        try:
            torch.cuda.empty_cache()
            results = model.train(
                data=str(DATASET_YAML),
                epochs=epochs,
                imgsz=args.imgsz,
                batch=batch,
                device=0,
                amp=True,
                patience=args.patience,
                optimizer="auto",
                cos_lr=True,
                seed=args.seed,
                deterministic=True,
                save=True,
                save_period=1,
                workers=args.workers,
                project=project_dir,
                name=run_name,
                exist_ok=True,
                resume=args.resume,
                verbose=False,
                **aug_cfg,
            )
            break
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower() and batch > 1:
                print(f"[WARN] CUDA OOM at batch={batch}. Reducing batch size to {batch // 2}...", flush=True)
                batch //= 2
                torch.cuda.empty_cache()
            else:
                raise

    total_time = time.time() - train_start_time
    summary = {
        "mode": "smoke_test" if args.smoke_test else "full_training",
        "epochs_requested": epochs,
        "epochs_completed": len(epoch_records),
        "batch_size_used": batch,
        "imgsz": args.imgsz,
        "gpu_name": gpu_name,
        "total_duration_s": round(total_time, 2),
        "best_val_mAP50_95": round(best_map50_95[0], 5),
        "peak_gpu_mem_mb": round(max((r["gpu_mem_mb"] for r in epoch_records), default=0.0), 1),
        "weights_dir": str(EXP_DIR / "checkpoints" / run_name / "weights"),
    }
    sum_path = LOG_DIR / ("smoke_summary.json" if args.smoke_test else "training_summary.json")
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] {summary['mode']} completed in {total_time:.1f}s | Best Val mAP50-95: {best_map50_95[0]:.4f}")


if __name__ == "__main__":
    main()
