"""Pipeline 1 — Stage 2B: TrOCR Handwritten Text Recognition Training Script."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
from trocr_common import load_verified_ocr_crops, split_by_document, get_gpu_memory_snapshot, run_trocr_training

def main() -> None:
    ap = argparse.ArgumentParser(description="TrOCR Handwritten Recognition Training")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke-test", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.dry_run:
        rows = load_verified_ocr_crops("handwritten", ROOT / cfg["dataset"]["ocr_csv"], ROOT / cfg["dataset"]["det_csv"])
        tr, va, te = split_by_document(rows, seed=int(cfg["training"]["seed"]))
        print(json.dumps({
            "stage": cfg["stage"], "model_id": cfg["model_id"], "category": "handwritten",
            "total_verified_crops": len(rows),
            "splits": {"train": len(tr), "val": len(va), "held_out_test_untouched": len(te)},
            "lr": cfg["training"]["learning_rate"], "warmup_ratio": cfg["training"]["warmup_ratio"],
            "freeze_encoder": cfg["freeze_encoder"], "gpu": get_gpu_memory_snapshot(), "dry_run": True,
        }, indent=2))
        return
    res = run_trocr_training(cfg, category="handwritten", smoke_test=args.smoke_test)
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
