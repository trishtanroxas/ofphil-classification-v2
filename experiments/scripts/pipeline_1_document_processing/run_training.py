"""
OFPHIL Pipeline 1 — Unified Sequential Training Launcher.

Supports:
  --list         Show readiness status of every Pipeline 1 model
  --dry-run      Validate configs, datasets, and scripts without training
  --stage <id>   Run one stage (stage1, stage2a, stage2b, stage3, stage4a, stage4b)
  --all-ready    Run all READY stages sequentially (RTX 3050 4 GB VRAM safe; skips BLOCKED)
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())

STAGES = {
    "stage1": {
        "name": "Stage 1 — ResNet-50 Document Classification (Candidate 5: seed=505, dHash<=2)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/classification/train_resnet50.py",
        "config": "experiments/configs/pipeline_1_document_processing/resnet50_candidate5_seed505.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5",
    },
    "stage2a": {
        "name": "Stage 2A — PaddleOCR Detection",
        "status": "BLOCKED",
        "reason": "No full-page detection polygon manifest or standalone PaddleOCR training runner.",
        "script": "experiments/scripts/pipeline_1_document_processing/ocr/train_paddleocr_detection.py",
        "config": "experiments/configs/pipeline_1_document_processing/paddleocr_detection.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage2_paddleocr_detection",
    },
    "stage2b": {
        "name": "Stage 2B — PaddlePaddle GPU OCR Recognition (Standalone CTC; 1,773/303 resolved)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/ocr/train_paddleocr_recognition.py",
        "config": "experiments/configs/pipeline_1_document_processing/paddleocr_recognition.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage2_paddleocr_recognition",
    },
    "stage3": {
        "name": "Stage 3 — Mask R-CNN + ResNet-50-FPN (BBox Detection Only)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/localization/train_maskrcnn.py",
        "config": "experiments/configs/pipeline_1_document_processing/maskrcnn.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage3_maskrcnn",
    },
    "stage4b": {
        "name": "Stage 4B — EfficientNetV2-S Supporting Document Manipulation",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_documents.py",
        "config": "experiments/configs/pipeline_1_document_processing/stage4b_efficientnetv2s_documents.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage4b_efficientnetv2s_documents",
    },
    "stage4a": {
        "name": "Stage 4A — EfficientNetV2-S ID Forgery (Synthetic Manipulation; Modality Confound Noted)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/forgery_detection/train_efficientnetv2s_id.py",
        "config": "experiments/configs/pipeline_1_document_processing/stage4a_efficientnetv2s_id.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage4a_efficientnetv2s_id",
    },
    "trocr_printed": {
        "name": "Stage 2B Alt — TrOCR Printed Text Recognition (microsoft/trocr-base-printed)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/ocr/train_trocr_printed.py",
        "config": "experiments/configs/pipeline_1_document_processing/trocr_printed.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage2_trocr_printed",
    },
    "trocr_handwritten": {
        "name": "Stage 2B Alt — TrOCR Handwritten Text Recognition (microsoft/trocr-base-handwritten)",
        "status": "READY",
        "script": "experiments/scripts/pipeline_1_document_processing/ocr/train_trocr_handwritten.py",
        "config": "experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml",
        "checkpoint_dir": "experiments/checkpoints/pipeline_1/stage2_trocr_handwritten",
    },
}

READY_ORDER = ["stage4b", "stage4a", "stage1", "stage3"]

def _get_python_exe() -> str:
    venv_py = ROOT / "venv312" / "Scripts" / "python.exe"
    return str(venv_py) if venv_py.exists() else sys.executable


def run_stage(stage_id: str, dry_run: bool) -> None:
    info = STAGES[stage_id]
    if info["status"] == "BLOCKED" and not dry_run:
        print(f"[SKIPPED - BLOCKED] {stage_id}: {info.get('reason', '')}")
        sys.exit(2)
    cmd = [_get_python_exe(), str(ROOT / info["script"]), "--config", str(ROOT / info["config"])]
    if dry_run:
        cmd.append("--dry-run")
    print(f"\n>>> Running {stage_id} ({info['name']}) | dry_run={dry_run}")
    subprocess.run(cmd, check=True)

def main() -> None:
    ap = argparse.ArgumentParser(description="OFPHIL Pipeline 1 Unified Sequential Training Launcher")
    ap.add_argument("--list", action="store_true", help="List all stages and readiness status")
    ap.add_argument("--dry-run", action="store_true", help="Validate configs and datasets without training")
    ap.add_argument("--stage", choices=list(STAGES.keys()), help="Run a single stage")
    ap.add_argument("--all-ready", action="store_true", help="Run all READY stages sequentially")
    args = ap.parse_args()

    if args.list or (not args.stage and not args.all_ready and not args.dry_run):
        print(json.dumps({k: {"name": v["name"], "status": v["status"], "config": v["config"], "checkpoint_dir": v["checkpoint_dir"]} for k, v in STAGES.items()}, indent=2))
        return

    if args.stage:
        run_stage(args.stage, dry_run=args.dry_run)
        return

    # --all-ready or bare --dry-run runs sequentially over READY_ORDER
    for sid in READY_ORDER:
        run_stage(sid, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
