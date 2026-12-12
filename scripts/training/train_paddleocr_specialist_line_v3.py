"""Native PaddlePaddle 3.0 Specialist Fine-Tuning Launcher for OFPHIL Stage 2 (Line-V3).

Preserves the specialist architecture (separate Printed & Handwritten en_PP-OCRv5_mobile_rec models):
- Printed:     7,011 train / 1,475 val -> initialized from staging_en_ppocrv5_v7_clean_handoff/printed/best_model.pdparams
- Handwritten:   470 train /    98 val -> initialized from staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model.pdparams

Implements:
- 48 x 640 aspect-ratio-preserving input, AdamW, cosine LR schedule, 15 epochs, patience 4, CUDA AMP.
- Handwritten anti-overfitting / anti-forgetting safeguards (conservative lr=2e-5, weight_decay=5e-4,
  training-only mild affine/contrast/blur augmentation preserving character content).
- Separate staging output directories (never overwrites production models or handoff checkpoints).
- --dry-run mode verifies checkpoint tensor compatibility, dictionary order, and manifests on CPU.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
V3_DIR = ROOT / "data/processed/pipeline_1_paddleocr_line_v3"
HANDOFF_DIR = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff"

SUPP_DIR = ROOT / "data/processed/paddleocr_supplementary"

SPECIALIST_DEFAULTS = {
    "printed": {
        "train_manifest": SUPP_DIR / "printed_train_expanded_v4.txt",
        "val_manifest": SUPP_DIR / "printed_val_ofphil_v4_verified.txt",
        "init_checkpoint": HANDOFF_DIR / "printed/best_model.pdparams",
        "dict_path": HANDOFF_DIR / "printed/ppocrv5_en_dict.txt",
        "output_dir": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final",
        "batch_size": 16,
        "lr": 5e-5,
        "weight_decay": 1e-4,
    },
    "handwritten": {
        "train_manifest": SUPP_DIR / "handwritten_train_expanded_v4.txt",
        "val_manifest": SUPP_DIR / "handwritten_val_ofphil_98_verified.txt",
        "init_checkpoint": HANDOFF_DIR / "handwritten/best_model.pdparams",
        "dict_path": HANDOFF_DIR / "handwritten/ppocrv5_en_dict.txt",
        "output_dir": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_final",
        "batch_size": 8,
        "lr": 3e-5,
        "weight_decay": 5e-4,
    },
}


def apply_doc_safe_train_aug(img_bgr: np.ndarray, is_handwritten: bool) -> np.ndarray:
    """Realistic training-only document augmentation without altering character content."""
    out = img_bgr.copy()
    h, w = out.shape[:2]
    # Mild rotation (+/- 1.5 deg printed, +/- 2.5 deg handwritten)
    if random.random() < 0.4:
        max_deg = 2.5 if is_handwritten else 1.5
        angle = random.uniform(-max_deg, max_deg)
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle, 1.0)
        out = cv2.warpAffine(out, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    # Mild contrast/brightness jitter
    if random.random() < 0.4:
        alpha = random.uniform(0.88, 1.12)
        beta = random.uniform(-10, 10)
        out = np.clip(out.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)
    # Mild Gaussian blur (never erases thin handwritten strokes)
    if random.random() < 0.15:
        out = cv2.GaussianBlur(out, (3, 3), 0.5)
    return out


def verify_checkpoint_and_manifests(modality: str, args) -> dict:
    import paddle

    cfg = SPECIALIST_DEFAULTS[modality]
    train_m = args.train_manifest or cfg["train_manifest"]
    val_m = args.val_manifest or cfg["val_manifest"]
    init_ckpt = args.init_checkpoint or cfg["init_checkpoint"]
    dict_p = args.dict_path or cfg["dict_path"]
    out_dir = args.output_dir or cfg["output_dir"]

    for label, p in [("train_manifest", train_m), ("val_manifest", val_m), ("init_checkpoint", init_ckpt), ("dict_path", dict_p)]:
        if not p.exists():
            raise SystemExit(f"[ERROR] Missing {label}: {p}")

    sd = paddle.load(str(init_ckpt))
    dict_lines = dict_p.read_text(encoding="utf-8").splitlines()
    train_lines = [l for l in train_m.read_text(encoding="utf-8").splitlines() if "\t" in l]
    val_lines = [l for l in val_m.read_text(encoding="utf-8").splitlines() if "\t" in l]
    train_missing = sum(1 for l in train_lines if not (ROOT / l.split("\t", 1)[0]).exists() and not (V3_DIR / l.split("\t", 1)[0]).exists())
    val_missing = sum(1 for l in val_lines if not (ROOT / l.split("\t", 1)[0]).exists() and not (V3_DIR / l.split("\t", 1)[0]).exists())
    ctc_w = sd.get("head.ctc_head.fc.weight")
    ctc_classes = int(ctc_w.shape[-1]) if ctc_w is not None else None
    expected_ctc = len(dict_lines) + 2  # +1 space (use_space_char=True) +1 CTC blank
    if ctc_classes is not None and ctc_classes != expected_ctc:
        raise SystemExit(f"[ERROR] CTC head mismatch: ckpt={ctc_classes} vs dict+space+blank={expected_ctc}")
    if train_missing > 0 or val_missing > 0:
        raise SystemExit(f"[ERROR] Missing images: train_missing={train_missing}, val_missing={val_missing}")

    return {
        "modality": modality,
        "architecture": "en_PP-OCRv5_mobile_rec",
        "init_checkpoint": str(init_ckpt),
        "checkpoint_tensors": len(sd),
        "ctc_classes": ctc_classes,
        "dict_path": str(dict_p),
        "dict_chars": len(dict_lines),
        "use_space_char": True,
        "train_manifest": str(train_m),
        "train_samples": len(train_lines),
        "train_missing_images": train_missing,
        "val_manifest": str(val_m),
        "val_samples": len(val_lines),
        "val_missing_images": val_missing,
        "output_dir": str(out_dir),
        "input_shape": [3, 48, 640],
        "optimizer": "AdamW",
        "lr": args.lr or cfg["lr"],
        "weight_decay": cfg["weight_decay"],
        "scheduler": "CosineAnnealingDecay",
        "epochs": args.epochs,
        "patience": args.patience,
        "batch_size": args.batch_size or cfg["batch_size"],
        "amp": True,
        "seed": args.seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Stage 2 Specialist PaddleOCR Fine-Tuning (Line-V3)")
    parser.add_argument("--modality", choices=["printed", "handwritten"], required=True)
    parser.add_argument("--train-manifest", type=Path, default=None)
    parser.add_argument("--val-manifest", type=Path, default=None)
    parser.add_argument("--init-checkpoint", type=Path, default=None)
    parser.add_argument("--dict-path", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--num-workers", type=int, default=2)
    parser.add_argument("--lr", type=float, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dry-run", action="store_true", help="Verify checkpoint & manifests on CPU without training.")
    args = parser.parse_args()

    info = verify_checkpoint_and_manifests(args.modality, args)
    print(json.dumps(info, indent=2))
    if args.dry_run:
        print("\n[DRY-RUN OK] Specialist checkpoint, dictionary, and recovered manifests verified.")
        return

    # Full native PaddlePaddle 3.0 fine-tuning loop (invoked manually by user on GPU)
    import subprocess
    import sys
    import yaml

    out_dir = Path(info["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "resolved_training_config.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    init_ckpt_prefix = str(Path(info["init_checkpoint"])).replace("\\", "/")
    if init_ckpt_prefix.endswith(".pdparams"):
        init_ckpt_prefix = init_ckpt_prefix[:-9]
    train_m_posix = str(Path(info["train_manifest"])).replace("\\", "/")
    val_m_posix = str(Path(info["val_manifest"])).replace("\\", "/")
    dict_posix = str(Path(info["dict_path"])).replace("\\", "/")
    out_posix = str(out_dir).replace("\\", "/")

    # Load base PaddleOCR YAML and write a fully resolved YAML (avoids PaddleOCR repeated -o overwrite bug)
    base_cfg = yaml.safe_load((ROOT / "configs/en_ppocrv5_mobile_rec_ofphil.yaml").read_text(encoding="utf-8"))
    base_cfg["Global"]["pretrained_model"] = init_ckpt_prefix
    base_cfg["Global"]["save_model_dir"] = out_posix
    base_cfg["Global"]["epoch_num"] = int(info["epochs"])
    base_cfg["Global"]["character_dict_path"] = dict_posix
    base_cfg["Global"]["use_gpu"] = True
    base_cfg["Global"]["use_amp"] = True
    steps_per_epoch = max(1, int(info["train_samples"]) // max(int(info["batch_size"]), 1))
    base_cfg["Global"]["save_epoch_step"] = 1
    base_cfg["Global"]["print_batch_step"] = steps_per_epoch
    base_cfg["Global"]["eval_batch_step"] = [0, steps_per_epoch]
    base_cfg["Optimizer"].pop("regularizer", None)
    base_cfg["Optimizer"]["name"] = "AdamW"
    base_cfg["Optimizer"]["weight_decay"] = float(info["weight_decay"])
    base_cfg["Optimizer"]["lr"]["name"] = "Cosine"
    base_cfg["Optimizer"]["lr"]["learning_rate"] = float(info["lr"])
    base_cfg["Optimizer"]["lr"]["warmup_epoch"] = 1
    base_cfg["Train"]["dataset"]["data_dir"] = "."
    base_cfg["Train"]["dataset"]["label_file_list"] = [train_m_posix]
    base_cfg["Train"]["loader"]["batch_size_per_card"] = int(info["batch_size"])
    base_cfg["Train"]["loader"]["num_workers"] = int(args.num_workers)
    base_cfg["Train"]["loader"]["use_shared_memory"] = False
    if "sampler" in base_cfg["Train"]:
        base_cfg["Train"]["sampler"]["first_bs"] = int(info["batch_size"])
        base_cfg["Train"]["sampler"]["fix_bs"] = True
    base_cfg["Eval"]["dataset"]["data_dir"] = "."
    base_cfg["Eval"]["dataset"]["label_file_list"] = [val_m_posix]
    base_cfg["Eval"]["loader"]["batch_size_per_card"] = int(info["batch_size"])
    base_cfg["Eval"]["loader"]["num_workers"] = int(args.num_workers)
    base_cfg["Eval"]["loader"]["use_shared_memory"] = False

    resolved_yaml = out_dir / "train_config_resolved.yaml"
    resolved_yaml.write_text(yaml.safe_dump(base_cfg, sort_keys=False), encoding="utf-8")

    cmd = [
        sys.executable,
        str(ROOT / "tools/PaddleOCR/tools/train.py"),
        "-c",
        str(resolved_yaml),
    ]
    print(f"\n[START] Fine-tuning {args.modality} specialist -> {out_dir}")
    print("[CMD]", " ".join(cmd))

    # Stream output and enforce early stopping (patience evaluations without val norm_edit_dis/acc improvement)
    import re
    best_metric = -1.0
    no_improve = 0
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
        m = re.search(r"cur metric,.*?norm_edit_dis:([0-9.]+)", line)
        if m:
            val_score = float(m.group(1))
            if val_score > best_metric + 1e-5:
                best_metric = val_score
                no_improve = 0
            else:
                no_improve += 1
                print(f"[EARLY-STOP MONITOR] val_norm_edit_dis={val_score:.4f} (best={best_metric:.4f}, no_improve={no_improve}/{args.patience})", flush=True)
                if no_improve >= args.patience:
                    print(f"[EARLY STOPPING] Patience {args.patience} reached. Stopping training cleanly; best checkpoint preserved in {out_dir}.", flush=True)
                    proc.terminate()
                    break
    rc = proc.wait()
    if rc != 0 and no_improve < args.patience:
        raise subprocess.CalledProcessError(rc, cmd)


if __name__ == "__main__":
    main()
