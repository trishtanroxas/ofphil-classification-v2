"""
Pipeline 1 — Digital Image Forensics CLI.
Invokes the existing deterministic DocumentForensicAnalyzer on an input image.

Usage:
  python experiments/scripts/pipeline_1_document_processing/digital_forensics/run_forensics.py --image <path>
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

from app.services.document_screening.forgery_detection.forensic_analyzer import DocumentForensicAnalyzer  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic Digital Image Forensics Screening")
    parser.add_argument("--image", type=str, required=True, help="Path to input document image")
    args = parser.parse_args()

    img_path = Path(args.image)
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    analyzer = DocumentForensicAnalyzer()
    result = analyzer.analyze(img_path.read_bytes(), filename=img_path.name)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
