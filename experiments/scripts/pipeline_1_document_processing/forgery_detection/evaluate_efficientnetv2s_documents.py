"""Evaluate Stage 4B EfficientNetV2-S Supporting Document Manipulation Checkpoint."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))
from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import load_stage4_checkpoint

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default=str(ROOT / "experiments/checkpoints/pipeline_1/stage4b_efficientnetv2s_documents/best_model.pth"))
    args = ap.parse_args()
    p = Path(args.checkpoint)
    if not p.exists():
        print(json.dumps({"stage": "STAGE_4B_DOCUMENT_MANIPULATION", "status": "NOT_TRAINED_YET", "checkpoint": str(p)}, indent=2))
        return
    model, meta = load_stage4_checkpoint(str(p), stage="4B")
    print(json.dumps({"stage": "STAGE_4B_DOCUMENT_MANIPULATION", "status": "CHECKPOINT_LOADED", "metadata": meta}, indent=2))

if __name__ == "__main__":
    main()
