"""
Pipeline 1 — PaddleOCR PP-OCRv6 Inference CLI.
Checks PaddleOCR configuration and runs text extraction on a single image via existing PaddleOCRService.

Usage:
  python experiments/scripts/pipeline_1_document_processing/ocr/run_paddleocr.py --check-only
  python experiments/scripts/pipeline_1_document_processing/ocr/run_paddleocr.py --image <path>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
sys.path.insert(0, str(ROOT / "backend"))


def main() -> None:
    parser = argparse.ArgumentParser(description="PaddleOCR PP-OCRv6 Inference CLI")
    parser.add_argument("--image", type=str, default="", help="Path to input document image")
    parser.add_argument("--check-only", action="store_true", help="Verify config and manifest paths without running OCR")
    args = parser.parse_args()

    cfg_path = ROOT / "models/phase_04/paddleocr_recognition/config.yaml"
    ds_dir = ROOT / "data/interim/document_processing/paddleocr_dataset"
    info = {
        "config_exists": cfg_path.exists(),
        "config_path": str(cfg_path),
        "manifests": {
            "train": (ds_dir / "rec_gt_train.txt").exists(),
            "val": (ds_dir / "rec_gt_val.txt").exists(),
            "test": (ds_dir / "rec_gt_test.txt").exists(),
        },
    }
    if args.check_only or not args.image:
        print(json.dumps(info, indent=2))
        return

    img_path = Path(args.image)
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    from app.services.document_screening.ocr.paddle_ocr import PaddleOCRService
    svc = PaddleOCRService()
    res = svc.extract_text(img_path.read_bytes())
    print(json.dumps({"image": str(img_path), "ocr_result": res}, indent=2, default=str))


if __name__ == "__main__":
    main()
