"""Pipeline 1 — Stage 1: ResNet-50 Document Classification CLI."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))

from experiments.models.pipeline_1_document_processing.document_classifier.resnet50_classifier import ResNet50DocumentClassifier

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 ResNet-50 Document Classification")
    ap.add_argument("--image", required=True)
    ap.add_argument("--checkpoint", default=str(ROOT / "experiments/checkpoints/pipeline_1/test_training/resnet50/best_model.pth"))
    args = ap.parse_args()
    clf = ResNet50DocumentClassifier(checkpoint_path=args.checkpoint)
    print(json.dumps(clf.predict(args.image), indent=2))

if __name__ == "__main__":
    main()
