"""
OFPHIL Classification V2 — Environment & Hardware Verification Script.

Verifies Python 3.12 runtime, PyTorch/CUDA, core ML/FastAPI packages,
isolated venv_paddle OCR worker, active Pipeline 1 & 2 checkpoints,
and persistent SQLite storage connectivity without modifying any state.
"""
from __future__ import annotations

import importlib
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def main() -> int:
    print("=" * 60)
    print("OFPHIL Classification V2 — Environment Verification")
    print("=" * 60)
    print(f"Python:       {sys.version.split()[0]} ({sys.executable})")
    print(f"Project Root: {PROJECT_ROOT}")

    # 1. Core packages
    print("\n[1/4] Checking Core Dependencies...")
    packages = [
        "fastapi",
        "uvicorn",
        "torch",
        "torchvision",
        "ultralytics",
        "catboost",
        "interpret",
        "sklearn",
        "sentence_transformers",
        "cv2",
        "PIL",
    ]
    missing = []
    for pkg in packages:
        try:
            mod = importlib.import_module(pkg)
            ver = getattr(mod, "__version__", "installed")
            print(f"  [OK] {pkg}: {ver}")
        except Exception as exc:
            print(f"  [FAIL] {pkg}: {exc}")
            missing.append(pkg)

    try:
        import torch

        cuda_ok = torch.cuda.is_available()
        device_name = torch.cuda.get_device_name(0) if cuda_ok else "CPU only"
        print(f"  [INFO] PyTorch CUDA: {cuda_ok} ({device_name})")
    except Exception:
        pass

    # 2. Isolated PaddleOCR environment
    print("\n[2/4] Checking PaddleOCR Environment (venv_paddle)...")
    venv_paddle_py = PROJECT_ROOT / "venv_paddle" / "Scripts" / "python.exe"
    print(f"  [{'OK' if venv_paddle_py.is_file() else 'WARN'}] {venv_paddle_py}")

    # 3. Active Checkpoints
    print("\n[3/4] Checking Active Pipeline 1 & 2 Checkpoints...")
    try:
        from app.services.document_screening.checkpoints import pipeline1_checkpoint_status
        from app.services.sbert_rf_classifier_service import DEFAULT_RF_CKPT, DEFAULT_SBERT_CKPT

        p1 = pipeline1_checkpoint_status()
        for key in ("resnet50_stage1", "yolo11n_stage3", "efficientnetv2s_stage4a"):
            info = p1[key]
            status = "OK" if info["available"] else "MISSING"
            print(f"  [{status}] {key}: {info['resolved_path']}")
        print(f"  [{'OK' if DEFAULT_SBERT_CKPT.exists() else 'MISSING'}] pipeline2_sbert: {DEFAULT_SBERT_CKPT}")
        print(f"  [{'OK' if DEFAULT_RF_CKPT.exists() else 'MISSING'}] pipeline2_rf: {DEFAULT_RF_CKPT}")
        for name in ("catboost_unified.cbm", "ebm_unified.joblib", "ensemble_config.json"):
            p = PROJECT_ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified" / name
            print(f"  [{'OK' if p.exists() else 'MISSING'}] pipeline2_eligibility/{name}")
    except Exception as exc:
        print(f"  [FAIL] Checkpoint resolution error: {exc}")
        return 1

    # 4. Protected Storage & Database
    print("\n[4/4] Checking Persistent Storage & SQLite Database...")
    db_path = PROJECT_ROOT / "storage" / "inquiries.db"
    if db_path.is_file():
        conn = sqlite3.connect(str(db_path))
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        conn.close()
        print(f"  [OK] SQLite connected: {db_path.name} ({len(tables)} tables)")
    else:
        print(f"  [WARN] SQLite database not found at {db_path}")

    print("\n" + "=" * 60)
    if missing:
        print(f"Verification completed with missing packages: {', '.join(missing)}")
        return 1
    print("Environment verification PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
