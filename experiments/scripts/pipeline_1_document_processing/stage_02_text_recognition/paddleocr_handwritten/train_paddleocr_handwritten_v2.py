"""
OFPHIL Pipeline 1 Stage 2 — PaddleOCR Handwritten V2 Training Orchestrator.

Enforces pre-training readiness & data-leakage audit gates before launching training.
Do NOT run with --launch-training until the final handwritten dataset is locked.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "experiments" / "configs" / "paddleocr_handwritten_v2.yaml"


def validate_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    exp = cfg["experiment"]
    trn = cfg["training"]
    dict_path = PROJECT_ROOT / exp["char_dict_path"]
    assert dict_path.exists(), f"Missing PaddleOCR character dictionary: {dict_path}"
    assert trn["batch_size"] in (4, 8), "RTX 3050 4GB requires batch_size 4 or 8."
    assert trn["max_epochs"] <= 50
    assert trn["best_checkpoint_metric"] == "val_cer"
    return {
        "config_valid": True,
        "char_dict_size": len(dict_path.read_text(encoding="utf-8").splitlines()),
        "batch_size": trn["batch_size"],
        "head_lr": trn["head_learning_rate"],
        "backbone_lr": trn["backbone_learning_rate"],
        "max_epochs": trn["max_epochs"],
        "early_stopping_patience": trn["early_stopping_patience"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL PaddleOCR Handwritten V2 Training Orchestrator")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--dry-run", action="store_true", help="Validate config and gates without training")
    parser.add_argument("--audit-passed", action="store_true", help="Confirm final readiness & leakage audit passed")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    summary = validate_config(cfg)
    print(json.dumps(summary, indent=2))

    if args.dry_run or not args.audit_passed:
        print("DRY-RUN / GATE ACTIVE: Training not launched. Pass --audit-passed after dataset lock.")
        return

    raise RuntimeError("Dataset lock & leakage audit verification hook required before launching GPU training.")


if __name__ == "__main__":
    main()
