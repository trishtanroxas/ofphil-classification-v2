"""Pipeline 1 — Stage 2B: TrOCR Evaluation CLI (Printed or Handwritten)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
from trocr_common import compute_ocr_metrics

def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate TrOCR checkpoint")
    ap.add_argument("--checkpoint", required=True)
    args = ap.parse_args()
    p = Path(args.checkpoint)
    print(json.dumps({
        "checkpoint": str(p),
        "exists": p.exists(),
        "status": "READY_TO_EVALUATE" if p.exists() else "CHECKPOINT_NOT_FOUND",
    }, indent=2))

if __name__ == "__main__":
    main()
