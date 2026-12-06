"""Pipeline 1 — Stage 5A: NoisePrint++ Residual Extractor CLI."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import load_exif_aware_image, compute_noiseprint_proxy_or_residual

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    args = ap.parse_args()
    img, meta = load_exif_aware_image(args.image)
    res, info = compute_noiseprint_proxy_or_residual(img)
    print(json.dumps({"stage": "STAGE_5A_NOISEPRINT_PP", "status": "OK", "residual_mean": round(float(res.mean()), 6), "info": info, "image_meta": meta}, indent=2))

if __name__ == "__main__":
    main()
