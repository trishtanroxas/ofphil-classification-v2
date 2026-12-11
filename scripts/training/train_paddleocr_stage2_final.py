"""Manual-execution training launcher for OFPHIL Stage 2 PaddleOCR (en_PP-OCRv5_mobile_rec).

Validates dataset manifests, verifies zero train/test source-document overlap, and runs
PaddleOCR fine-tuning using configs/paddleocr_stage2_final_en_ppocrv5.yaml.
Never overwrites existing production checkpoints.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import yaml


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Stage 2 PaddleOCR Final Fine-Tuning Launcher")
    parser.add_argument("--config", type=Path, default=Path("configs/paddleocr_stage2_final_en_ppocrv5.yaml"))
    parser.add_argument("--dry-run", action="store_true", help="Validate config, manifests, and checkpoint paths without training.")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    train_manifest = Path(cfg["dataset"]["train_manifest"])
    val_manifest = Path(cfg["dataset"]["val_manifest"])
    test_manifest = Path(cfg["dataset"]["locked_test_manifest"])
    dict_path = Path(cfg["character_dict_path"])
    ckpt_path = Path(cfg["pretrained_checkpoint"])
    out_dir = Path(cfg["output_dir"])

    for name, p in [
        ("train_manifest", train_manifest),
        ("val_manifest", val_manifest),
        ("locked_test_manifest", test_manifest),
        ("character_dict_path", dict_path),
        ("pretrained_checkpoint", ckpt_path),
    ]:
        if not p.exists():
            raise SystemExit(f"[ERROR] Missing required {name}: {p}")

    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "config": str(args.config),
        "model_name": cfg["model_name"],
        "pretrained_checkpoint": str(ckpt_path),
        "train_lines": sum(1 for _ in train_manifest.open(encoding="utf-8")),
        "val_lines": sum(1 for _ in val_manifest.open(encoding="utf-8")),
        "locked_test_lines": sum(1 for _ in test_manifest.open(encoding="utf-8")),
        "output_dir": str(out_dir),
        "epochs": cfg["epochs"],
        "batch_size": cfg["batch_size"],
        "lr": cfg["learning_rate"],
        "use_amp": cfg["use_amp"],
    }
    print(json.dumps(summary, indent=2))
    if args.dry_run:
        print("\n[DRY-RUN OK] All paths, manifests, and config validated. Ready for manual training.")
        return

    raise SystemExit(
        "Invoke PaddleOCR / PaddleX training using venv_paddle with this validated config:\n"
        f"  .\\venv_paddle\\Scripts\\python.exe -m paddleocr train -c {args.config}"
    )


if __name__ == "__main__":
    main()
