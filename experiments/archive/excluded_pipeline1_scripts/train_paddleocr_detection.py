"""Pipeline 1 — Stage 2A: PaddleOCR Detection Training Entrypoint (currently BLOCKED)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/paddleocr_detection.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps({
        "stage": cfg["stage"],
        "status": "BLOCKED",
        "reason": cfg["blocker_reason"],
        "dry_run": args.dry_run,
    }, indent=2))
    if not args.dry_run:
        sys.exit(2)

if __name__ == "__main__":
    main()
