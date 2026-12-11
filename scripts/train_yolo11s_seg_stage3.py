"""
OFPHIL Pipeline 1 Stage 3 — Final Optimized YOLO11s-Seg Training Script (Manual Launch Only).

Supports `--config configs/yolo11s_seg_stage3_final.yaml` with:
  - Model: models/pretrained/yolo11s-seg.pt
  - Dataset: data/processed/yolo11s_seg_stage3_v2_final/dataset.yaml
  - Optimizer: AdamW (lr0=0.001, weight_decay=0.0005, warmup_epochs=3, cos_lr=True)
  - mask_ratio=2 (sharper small-object/thin-signature masks), imgsz=960, batch=2, nbs=16, AMP=True
  - Document-safe augmentations (no flips, no mosaic/mixup)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CFG = PROJECT_ROOT / "configs/yolo11s_seg_stage3_final.yaml"


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Stage 3 YOLO11s-Seg Final Training")
    parser.add_argument("--config", type=Path, default=DEFAULT_CFG)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--imgsz", type=int, default=None)
    parser.add_argument("--batch", type=int, default=None)
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    if args.epochs is not None:
        cfg["epochs"] = args.epochs
    if args.imgsz is not None:
        cfg["imgsz"] = args.imgsz
    if args.batch is not None:
        cfg["batch"] = args.batch

    model_path = str(PROJECT_ROOT / cfg.pop("model"))
    cfg["data"] = str(PROJECT_ROOT / cfg["data"])
    cfg["project"] = str(PROJECT_ROOT / cfg["project"])

    model = YOLO(model_path)
    model.train(**cfg)


if __name__ == "__main__":
    main()
