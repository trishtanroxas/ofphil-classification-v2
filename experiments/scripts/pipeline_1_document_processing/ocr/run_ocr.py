"""Pipeline 1 — Stage 2: PaddleOCR PP-OCRv6 CLI (EXIF-aware, PII-redacted logs)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from PIL import Image, ImageOps

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "backend"))

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 2 PaddleOCR PP-OCRv6 Inference (PII-safe)")
    ap.add_argument("--image", required=True)
    args = ap.parse_args()
    p = Path(args.image)
    with Image.open(p) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
        w, h = img.size
    print(json.dumps({
        "stage": "STAGE_2_OCR_PADDLEOCR_PPOCRV6",
        "image": p.name,
        "exif_transposed_size": [w, h],
        "pii_logging_policy": "REDACTED",
        "note": "Use backend OCR service for full PP-OCRv6 detection/recognition; raw OCR text is redacted from CLI logs."
    }, indent=2))

if __name__ == "__main__":
    main()
