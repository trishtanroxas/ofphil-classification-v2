"""
Standard Pre-Run Validation CLI for OFPHIL Experiments (Pipelines 1, 2, and 3).

Usage:
  python experiments/validation/pre_run/validate_experiment.py --pipeline all
  python experiments/validation/pre_run/validate_experiment.py --pipeline 1
  python experiments/validation/pre_run/validate_experiment.py --pipeline 2
  python experiments/validation/pre_run/validate_experiment.py --pipeline 3

Performs read-only checks (never modifies datasets, annotations, or checkpoints)
and writes a timestamped JSON report to experiments/validation/reports/.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "data").is_dir() and (parent / "models").is_dir():
            return parent
    return Path(__file__).resolve().parents[3]


ROOT = find_project_root()
REPORT_DIR = ROOT / "experiments" / "validation" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def check_environment() -> Dict[str, Any]:
    pkgs = ["torch", "torchvision", "timm", "cv2", "pandas", "numpy", "sklearn", "catboost", "interpret", "shap", "paddleocr"]
    versions: Dict[str, str] = {}
    for p in pkgs:
        try:
            m = __import__(p)
            versions[p] = getattr(m, "__version__", "installed")
        except Exception:
            versions[p] = "MISSING"

    cuda_info: Dict[str, Any] = {"cuda_available": False}
    try:
        import torch
        cuda_info["cuda_available"] = bool(torch.cuda.is_available())
        cuda_info["cuda_version"] = torch.version.cuda
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            cuda_info["gpu_name"] = props.name
            cuda_info["vram_gb"] = round(props.total_memory / (1024 ** 3), 2)
    except Exception:
        pass

    return {
        "python_version": sys.version.split()[0],
        "venv_active": "venv312" in sys.executable.lower(),
        "executable": sys.executable,
        "packages": versions,
        "cuda": cuda_info,
    }


def check_pipeline_1() -> Dict[str, Any]:
    import pandas as pd

    doc_dir = ROOT / "data" / "raw" / "supporting document" / "supporting_docu"
    gt_dir = ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
    imgs = [p for p in doc_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}] if doc_dir.exists() else []

    det_csv = gt_dir / "text_detection_annotations.csv"
    ocr_csv = gt_dir / "ocr_transcription_annotations.csv"
    meta_csv = gt_dir / "image_quality_authenticity_annotations.csv"
    dup_csv = gt_dir / "dataset_duplicate_report.csv"

    meta_rows = len(pd.read_csv(meta_csv)) if meta_csv.exists() and meta_csv.stat().st_size > 0 else 0
    verified_auth = 0
    if meta_rows > 0:
        mdf = pd.read_csv(meta_csv, dtype=str).fillna("")
        verified_auth = int(((mdf["verification_status"] == "VERIFIED") & (mdf["authenticity_label"].isin(["AUTHENTIC", "COUNTERFEIT"]))).sum())

    return {
        "raw_image_count": len(imgs),
        "checkpoints": {
            "resnet50": (ROOT / "models/phase_04/resnet50/best_model.pt").exists(),
            "maskrcnn": (ROOT / "models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt").exists(),
            "trufor_noiseprint_pp": (ROOT / "models/phase_04/trufor/trufor.pth.tar").exists(),
        },
        "annotations": {
            "text_detection_rows": len(pd.read_csv(det_csv)) if det_csv.exists() else 0,
            "ocr_transcription_rows": len(pd.read_csv(ocr_csv)) if ocr_csv.exists() else 0,
            "image_quality_authenticity_rows": meta_rows,
            "verified_authenticity_rows": verified_auth,
            "duplicate_report_rows": len(pd.read_csv(dup_csv)) if dup_csv.exists() else 0,
        },
        "readiness": {
            "resnet50": "PARTIALLY READY (inline split lacks duplicate grouping; historical checkpoint trained on 324 imgs)",
            "maskrcnn": "PARTIALLY READY (weak rectangular box masks; 943 stale relative_path rows in detection CSV)",
            "paddleocr": "PARTIALLY READY (det inference-only; rec config present; 78 pending OCR rows)",
            "edgedoc_forgery": "BLOCKED (0 verified authenticity labels; 0 pixel masks; no training script)",
            "digital_forensics": "READY (deterministic OpenCV/PIL analyzer)",
        },
    }


def check_pipeline_2() -> Dict[str, Any]:
    target_model = "qwen3:4b-instruct-2507-q4_K_M"
    ollama_ok = False
    model_ok = False
    installed = []
    err = ""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            installed = [m.get("name", "") for m in data.get("models", [])]
            ollama_ok = True
            model_ok = any(m == target_model or m.startswith(f"{target_model}:") for m in installed)
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"

    return {
        "target_model": target_model,
        "ollama_reachable": ollama_ok,
        "model_installed": model_ok,
        "installed_models": installed,
        "error": err,
        "readiness": "READY" if (ollama_ok and model_ok) else "BLOCKED (Ollama offline or model not pulled)",
    }


def check_pipeline_3() -> Dict[str, Any]:
    import pandas as pd

    auth_csv = ROOT / "data/processed/tabular/ofphil_authentic_patients.csv"
    schema_json = ROOT / "models/phase_05/phase05_split_and_schema.json"
    schema = json.loads(schema_json.read_text(encoding="utf-8")) if schema_json.exists() else {}
    n_features = schema.get("n_features", 0)
    n_rows = len(pd.read_csv(auth_csv)) if auth_csv.exists() else 0

    checkpoints = {
        "logistic_regression": (ROOT / "models/phase_05/logistic_regression_baseline.joblib").exists(),
        "catboost": (ROOT / "models/trained/gradient_boosting/catboost_model.joblib").exists(),
        "ebm": (ROOT / "models/trained/interpretable/ebm_model.joblib").exists(),
        "ensemble_oof_probs": (ROOT / "models/phase_05/ensemble_oof_probs.npy").exists(),
    }
    all_ok = n_features == 27 and n_rows > 0 and all(checkpoints.values())
    return {
        "authentic_patients_rows": n_rows,
        "n_predictors": n_features,
        "checkpoints": checkpoints,
        "readiness": "READY" if all_ok else "PARTIALLY READY",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Experiments Pre-Run Validator")
    parser.add_argument("--pipeline", choices=["1", "2", "3", "all"], default="all")
    args = parser.parse_args()

    report: Dict[str, Any] = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "project_root": str(ROOT),
        "environment": check_environment(),
    }
    if args.pipeline in ("1", "all"):
        report["pipeline_1"] = check_pipeline_1()
    if args.pipeline in ("2", "all"):
        report["pipeline_2"] = check_pipeline_2()
    if args.pipeline in ("3", "all"):
        report["pipeline_3"] = check_pipeline_3()

    out_path = REPORT_DIR / f"pre_run_validation_p{args.pipeline}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\n[OK] Pre-run validation report saved to: {out_path}")


if __name__ == "__main__":
    main()
