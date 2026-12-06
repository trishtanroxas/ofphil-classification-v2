"""Pipeline 1 — Stage 3: Mask R-CNN Signature & Stamp Localization CLI."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))

from experiments.models.pipeline_1_document_processing.localization.maskrcnn_localizer import MaskRCNNLocalizer

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 3 Mask R-CNN Signature & Stamp Localization")
    ap.add_argument("--image", required=True)
    ap.add_argument("--checkpoint", default=str(ROOT / "experiments/checkpoints/pipeline_1/test_training/maskrcnn/best_model.pth"))
    ap.add_argument("--threshold", type=float, default=0.5)
    args = ap.parse_args()
    loc = MaskRCNNLocalizer(checkpoint_path=args.checkpoint, score_threshold=args.threshold)
    print(json.dumps(loc.detect(args.image), indent=2))

if __name__ == "__main__":
    main()
