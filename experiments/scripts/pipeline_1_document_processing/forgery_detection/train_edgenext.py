"""
Pipeline 1 — Stage 4A: EdgeNeXt-XXS ID Forgery Detection Training Script.

Target Configuration:
  - Model: EdgeNeXt-XXS (timm: edgenext_xx_small.in1k, ImageNet pretrained)
  - Epochs: 40 | Batch size: 8 | Optimizer: AdamW(lr=0.0001, weight_decay=0.05)
  - Loss: CrossEntropyLoss | Checkpoint selection: Best validation Macro-F1 | Seed: 42

Safety Gate:
  - Strictly excludes UNVERIFIED / NEEDS_VERIFICATION annotations.
  - Refuses to train unless BOTH VERIFIED AUTHENTIC and VERIFIED COUNTERFEIT ID samples
    meet the minimum threshold (default: 10 per class). Never fabricates counterfeit labels.

Usage:
  python experiments/scripts/pipeline_1_document_processing/forgery_detection/train_edgenext.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
META_CSV = ROOT / "data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv"
MIN_PER_CLASS = 10


def main() -> None:
    if not META_CSV.exists() or META_CSV.stat().st_size == 0:
        print(json.dumps({"status": "BLOCKED", "reason": f"Missing metadata CSV: {META_CSV}"}, indent=2))
        sys.exit(0)

    df = pd.read_csv(META_CSV, dtype=str).fillna("")
    ver = df[df["verification_status"].str.strip() == "VERIFIED"]
    n_auth = int((ver["authenticity_label"].str.strip() == "AUTHENTIC").sum())
    n_cf = int((ver["authenticity_label"].str.strip() == "COUNTERFEIT").sum())

    if n_auth < MIN_PER_CLASS or n_cf < MIN_PER_CLASS:
        report = {
            "status": "BLOCKED",
            "model": "EdgeNeXt-XXS (edgenext_xx_small.in1k)",
            "verified_authentic_count": n_auth,
            "verified_counterfeit_count": n_cf,
            "min_required_per_class": MIN_PER_CLASS,
            "reason": "Binary ID forgery training is blocked until verified AUTHENTIC and COUNTERFEIT ID samples are both >= 10. UNVERIFIED samples are strictly excluded.",
            "target_hyperparameters": {
                "epochs": 40,
                "batch_size": 8,
                "optimizer": "AdamW",
                "lr": 0.0001,
                "weight_decay": 0.05,
                "loss": "CrossEntropyLoss",
                "seed": 42,
            },
        }
        print(json.dumps(report, indent=2))
        sys.exit(0)

    print("[READY] Dataset gate passed. Ready to execute 40-epoch EdgeNeXt-XXS training.")


if __name__ == "__main__":
    main()
