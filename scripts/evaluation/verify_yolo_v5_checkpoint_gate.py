"""Fail-fast checkpoint verification gate for YOLO11s-Seg V5 -> V6 fine-tuning."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import torch

EXPECTED_V5_SHA256 = "4fe636ab2496a72bd545b02bb5b2b1b3854e8d1c7afde5260bbfa5ed5fdc3471"
EXPECTED_CLASSES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail-fast verification gate for YOLO11s-Seg V5 best.pt.")
    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=Path("models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt"),
    )
    args = parser.parse_args()

    if not args.checkpoint.exists():
        raise SystemExit(f"[GATE FAILED] Checkpoint not found: {args.checkpoint}")

    sha = hashlib.sha256(args.checkpoint.read_bytes()).hexdigest()
    if sha != EXPECTED_V5_SHA256:
        raise SystemExit(
            f"[GATE FAILED] SHA-256 mismatch! Refusing to initialize V6 from wrong checkpoint.\n"
            f"  Expected: {EXPECTED_V5_SHA256}\n"
            f"  Actual:   {sha}"
        )

    ckpt = torch.load(str(args.checkpoint), map_location="cpu", weights_only=False)
    names = getattr(ckpt.get("model"), "names", None)
    if names != EXPECTED_CLASSES:
        raise SystemExit(f"[GATE FAILED] Class mapping mismatch: expected {EXPECTED_CLASSES}, got {names}")

    print(f"[GATE PASSED] Verified V5 checkpoint: {args.checkpoint}")
    print(f"  SHA-256: {sha}")
    print(f"  Classes: {names}")


if __name__ == "__main__":
    main()
