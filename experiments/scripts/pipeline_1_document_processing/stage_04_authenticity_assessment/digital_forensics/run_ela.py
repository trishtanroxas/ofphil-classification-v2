"""Pipeline 1 — Stage 5D: Error Level Analysis CLI (documents PNG recompression)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import load_exif_aware_image, compute_ela_map

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    args = ap.parse_args()
    img, meta = load_exif_aware_image(args.image)
    ela_map, ela_info = compute_ela_map(img, source_format=str(meta["source_format"]))
    print(json.dumps({"stage": "STAGE_5D_ELA", "status": "OK", "ela_mean": round(float(ela_map.mean()), 6), "ela_max": round(float(ela_map.max()), 6), "ela_info": ela_info}, indent=2))

if __name__ == "__main__":
    main()
