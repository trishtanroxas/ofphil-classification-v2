"""Pipeline 1 — Forensic Preprocessing CLI (RGB, RGB+ELA, RGB+NoisePrint, Combined)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import preprocess_forensic_tensor

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--mode", choices=["rgb", "rgb_ela", "rgb_noiseprint", "rgb_combined"], default="rgb")
    ap.add_argument("--image-size", type=int, default=384)
    args = ap.parse_args()
    t, meta = preprocess_forensic_tensor(args.image, mode=args.mode, image_size=args.image_size)
    meta["tensor_shape"] = list(t.shape)
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    main()
