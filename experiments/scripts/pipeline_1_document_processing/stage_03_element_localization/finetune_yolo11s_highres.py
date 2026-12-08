"""Stage 3 — Targeted High-Resolution YOLO11s Fine-Tuning Script (imgsz=960 / 800 fallback).

Starts from `models/pipeline_1/stage_03_element_localization/yolo11s_v1/weights/best.pt`.
Configuration: imgsz=960 (fallback 800), batch=2 (fallback 1), epochs=30, patience=10,
lr0=0.0001, FP16 AMP, same validated 3-class dataset (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`).
Use `--smoke-test` (1 epoch) after the current YOLO11s run finishes to verify RTX 3050 4 GB VRAM.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DEFAULT_WEIGHTS = ROOT / "models/pipeline_1/stage_03_element_localization/yolo11s_v1/weights/best.pt"
DEFAULT_DATA_YAML = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml"
DEFAULT_PROJECT = ROOT / "models/pipeline_1/stage_03_element_localization"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_YAML)
    parser.add_argument("--imgsz", type=int, default=960, choices=[800, 960])
    parser.add_argument("--batch", type=int, default=2, choices=[1, 2])
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--lr0", type=float, default=1e-4)
    parser.add_argument("--scale", type=float, default=0.35)
    parser.add_argument("--name", type=str, default="yolo11s_v2_highres960")
    parser.add_argument("--smoke-test", action="store_true", help="Run 1-epoch VRAM smoke test only.")
    args = parser.parse_args()

    from ultralytics import YOLO
    import json

    run_name = f"{args.name}_smoke" if args.smoke_test else args.name
    per_class_log = DEFAULT_PROJECT / run_name / "per_class_every_5_epochs.jsonl"

    model = YOLO(str(args.weights))

    def _log_per_class_every_5(trainer) -> None:
        ep = int(trainer.epoch) + 1
        total_ep = int(trainer.epochs)
        if ep % 5 != 0 and ep != total_ep:
            return
        v = getattr(trainer, "validator", None)
        if v is None or not hasattr(v, "metrics") or v.metrics is None:
            return
        box = v.metrics.box
        names = getattr(v, "names", {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"})
        per_cls = {}
        for cid, cname in names.items():
            try:
                p, r, ap50, ap = box.class_result(cid)
                per_cls[cname] = {
                    "P": round(float(p), 4),
                    "R": round(float(r), 4),
                    "mAP50": round(float(ap50), 4),
                    "mAP50_95": round(float(ap), 4),
                }
            except Exception:
                pass
        rec = {
            "epoch": ep,
            "overall": {
                "P": round(float(box.mp), 4),
                "R": round(float(box.mr), 4),
                "mAP50": round(float(box.map50), 4),
                "mAP50_95": round(float(box.map), 4),
            },
            "per_class": per_cls,
        }
        per_class_log.parent.mkdir(parents=True, exist_ok=True)
        with per_class_log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[EPOCH {ep}/{total_ep} PER-CLASS VAL] {json.dumps(rec)}", flush=True)

    model.add_callback("on_fit_epoch_end", _log_per_class_every_5)

    model.train(
        data=str(args.data),
        imgsz=args.imgsz,
        batch=args.batch,
        epochs=1 if args.smoke_test else args.epochs,
        patience=args.patience,
        optimizer="AdamW",
        lr0=args.lr0,
        lrf=0.01,
        scale=args.scale,
        amp=True,
        mosaic=0.0,
        fliplr=0.0,
        flipud=0.0,
        project=str(DEFAULT_PROJECT),
        name=run_name,
        exist_ok=True,
        workers=0,
    )


if __name__ == "__main__":
    main()
