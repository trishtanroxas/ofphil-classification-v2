"""
OFPHIL Pipeline 1 Stage 3 — YOLO11s-Seg V7 Boosted Training & Validation Script.

Manual launch only. Reuses:
  - configs/yolo11s-seg-p2.yaml (P2/4, P3/8, P4/16, P5/32 small-object head)
  - models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt
  - data/processed/yolo11s_seg_stage3_v6_institutional/dataset_local.yaml

Features:
  1. Compatible weight transfer from actual V5 Colab checkpoint (59.0% params).
  2. Consistent LAB-space CLAHE preprocessing on train, val, and inference.
  3. Train-only class-balanced WeightedRandomSampler targeting SIGNATURE & SEAL_OR_STAMP.
  4. RTX 3050 4 GB VRAM safe defaults (imgsz=960, batch=1, nbs=16, AMP=True) + --colab mode.
  5. Validation-only confidence threshold optimization (--optimize-val-conf).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import torch
import yaml
from torch.utils.data import DataLoader, WeightedRandomSampler
from ultralytics import YOLO
from ultralytics.models.yolo.segment import SegmentationTrainer

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from clahe_stage3_utils import CLAHELoadImageWrapper, apply_stage3_clahe  # noqa: E402

DEFAULT_CONFIG = PROJECT_ROOT / "configs/yolo11s_seg_v7_boosted.yaml"


def verify_sha256(path: Path, expected: str | None) -> str:
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected and actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: got {actual}, expected {expected}")
    return actual


def compute_image_sample_weights(dataset: Any, class_weights: Dict[int, float]) -> List[float]:
    """Compute per-image sampling weights from train labels (max class weight per image)."""
    weights: List[float] = []
    for lbl in dataset.labels:
        cls_arr = lbl.get("cls", [])
        if len(cls_arr) == 0:
            weights.append(1.0)
        else:
            w = max(class_weights.get(int(c), 1.0) for c in cls_arr.flatten())
            weights.append(float(w))
    return weights


def build_v7_trainer_class(
    v5_ckpt: Path,
    clahe_cfg: Dict[str, Any],
    sampler_cfg: Dict[str, Any],
):
    """Create a SegmentationTrainer subclass with V5 transfer, LAB-CLAHE, and train sampler."""

    class BoostedV7SegmentationTrainer(SegmentationTrainer):
        def get_model(self, cfg=None, weights=None, verbose=True):
            model = super().get_model(cfg=cfg, weights=None, verbose=verbose)
            v5_model = YOLO(str(v5_ckpt)).model
            v5_sd = v5_model.state_dict()
            cur_sd = model.state_dict()
            transferred = {
                k: v for k, v in v5_sd.items()
                if k in cur_sd and cur_sd[k].shape == v.shape
            }
            cur_sd.update(transferred)
            model.load_state_dict(cur_sd)
            if verbose:
                matched_params = sum(v.numel() for v in transferred.values())
                total_params = sum(v.numel() for v in cur_sd.values())
                print(
                    f"[V7-Boosted] Transferred {len(transferred)}/{len(cur_sd)} tensors "
                    f"({matched_params:,}/{total_params:,} params, "
                    f"{100.0 * matched_params / total_params:.1f}%) from {v5_ckpt.name}"
                )
            return model

        def build_dataset(self, img_path, mode="train", batch=None):
            ds = super().build_dataset(img_path, mode=mode, batch=batch)
            if clahe_cfg.get("enabled", True):
                clip_limit = float(clahe_cfg.get("clip_limit", 2.0))
                tile_grid = tuple(clahe_cfg.get("tile_grid_size", [8, 8]))
                ds.load_image = CLAHELoadImageWrapper(
                    ds.load_image,
                    clip_limit=clip_limit,
                    tile_grid_size=tile_grid,
                )
            return ds

        def get_dataloader(self, dataset_path, batch_size=16, rank=0, mode="train"):
            loader = super().get_dataloader(dataset_path, batch_size=batch_size, rank=rank, mode=mode)
            if mode == "train" and sampler_cfg.get("enabled", True):
                cw = {int(k): float(v) for k, v in sampler_cfg.get("class_weights", {}).items()}
                weights = compute_image_sample_weights(loader.dataset, cw)
                sampler = WeightedRandomSampler(
                    weights=torch.as_tensor(weights, dtype=torch.double),
                    num_samples=len(weights),
                    replacement=True,
                )
                return DataLoader(
                    dataset=loader.dataset,
                    batch_size=batch_size,
                    sampler=sampler,
                    num_workers=loader.num_workers,
                    pin_memory=loader.pin_memory,
                    collate_fn=loader.collate_fn,
                    persistent_workers=False,
                )
            return loader

    return BoostedV7SegmentationTrainer


def run_val_conf_sweep(weights_path: Path, data_yaml: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Validation-only confidence threshold sweep (never touches test split)."""
    val_cfg = cfg.get("validation_threshold_optimization", {})
    conf_grid = val_cfg.get("conf_grid", [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50])
    iou = float(val_cfg.get("iou", 0.70))
    imgsz = int(cfg["training"]["imgsz"])
    model = YOLO(str(weights_path))

    results = []
    best = None
    for conf in conf_grid:
        metrics = model.val(
            data=str(data_yaml),
            split="val",
            imgsz=imgsz,
            conf=float(conf),
            iou=iou,
            verbose=False,
        )
        p = float(metrics.box.mp)
        r = float(metrics.box.mr)
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        entry = {
            "conf": float(conf),
            "box_precision": round(p, 4),
            "box_recall": round(r, 4),
            "box_f1": round(f1, 4),
            "box_map50": round(float(metrics.box.map50), 4),
            "box_map50_95": round(float(metrics.box.map), 4),
            "mask_map50": round(float(metrics.seg.map50), 4),
            "mask_map50_95": round(float(metrics.seg.map), 4),
        }
        results.append(entry)
        if best is None or entry["box_f1"] > best["box_f1"]:
            best = entry

    summary = {"split": "val", "iou": iou, "best_by_box_f1": best, "sweep": results}
    out_json = weights_path.parent.parent / "val_conf_threshold_sweep.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[V7-Boosted] Saved validation-only conf sweep to {out_json}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Stage 3 YOLO11s-Seg V7 Boosted")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--colab", action="store_true", help="Use Colab dataset.yaml and batch=8")
    parser.add_argument("--imgsz", type=int, default=None)
    parser.add_argument("--batch", type=int, default=None)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Verify setup without launching training")
    parser.add_argument("--optimize-val-conf", type=Path, default=None, help="Run val-only conf sweep on checkpoint")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    arch = cfg["architecture"]
    model_yaml = PROJECT_ROOT / arch["model_yaml"]
    v5_ckpt = PROJECT_ROOT / arch["pretrained_checkpoint"]
    data_yaml = PROJECT_ROOT / (cfg["dataset"]["colab_yaml"] if args.colab else cfg["dataset"]["local_yaml"])

    sha = verify_sha256(v5_ckpt, arch.get("pretrained_sha256"))

    if args.optimize_val_conf is not None:
        run_val_conf_sweep(args.optimize_val_conf, data_yaml, cfg)
        return

    train_args = dict(cfg["training"])
    if args.colab:
        train_args.update(cfg.get("colab_override", {}))
    if args.imgsz is not None:
        train_args["imgsz"] = args.imgsz
    if args.batch is not None:
        train_args["batch"] = args.batch
    if args.epochs is not None:
        train_args["epochs"] = args.epochs

    train_args["model"] = str(model_yaml)
    train_args["data"] = str(data_yaml)
    train_args["project"] = str(PROJECT_ROOT / train_args["project"])

    if args.dry_run:
        print("[DRY-RUN] Verified V5 checkpoint SHA-256:", sha)
        print("[DRY-RUN] P2 model YAML:", model_yaml, "| exists:", model_yaml.exists())
        print("[DRY-RUN] Dataset YAML:", data_yaml, "| exists:", data_yaml.exists())
        print("[DRY-RUN] Output dir:", Path(train_args["project"]) / train_args["name"])
        print("[DRY-RUN] Effective train args:", json.dumps(
            {k: train_args[k] for k in ["imgsz", "batch", "nbs", "epochs", "patience", "optimizer", "lr0", "amp", "mask_ratio"]},
            indent=2,
        ))
        print("[DRY-RUN] PASS — Ready for manual execution (no training launched).")
        return

    trainer_cls = build_v7_trainer_class(
        v5_ckpt=v5_ckpt,
        clahe_cfg=cfg.get("preprocessing", {}).get("clahe", {}),
        sampler_cfg=cfg.get("class_balanced_sampling", {}),
    )
    trainer = trainer_cls(overrides=train_args)
    trainer.train()

    best_pt = Path(trainer.save_dir) / "weights" / "best.pt"
    if best_pt.exists() and cfg.get("validation_threshold_optimization", {}).get("enabled", True):
        run_val_conf_sweep(best_pt, data_yaml, cfg)


if __name__ == "__main__":
    main()
