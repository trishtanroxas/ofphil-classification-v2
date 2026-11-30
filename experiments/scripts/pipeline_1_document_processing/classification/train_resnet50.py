"""Pipeline 1 — Stage 1: ResNet-50 Document Classification Training Entrypoint (20-epoch config)."""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path
import pandas as pd
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 ResNet-50 Training")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/resnet50.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    manifest = ROOT / cfg["dataset"]["manifest_csv"]
    df = pd.read_csv(manifest)
    summary = {
        "stage": cfg["stage"],
        "config": args.config,
        "manifest_exists": manifest.exists(),
        "splits": df["split"].value_counts().to_dict(),
        "epochs": cfg["training"]["epochs"],
        "patience": cfg["training"]["early_stopping_patience"],
        "checkpoint_dir": cfg["outputs"]["checkpoint_dir"],
        "dry_run": args.dry_run,
    }
    if args.dry_run:
        print(json.dumps(summary, indent=2))
        return

    # Delegate to verified ResNet-50 trainer script
    runner = ROOT / "experiments/scripts/pipeline_1_document_processing/classification/run_resnet50_test_training.py"
    subprocess.run([sys.executable, str(runner)], check=True)

if __name__ == "__main__":
    main()
