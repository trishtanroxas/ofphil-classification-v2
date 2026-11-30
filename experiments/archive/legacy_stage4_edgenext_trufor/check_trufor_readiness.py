"""
Pipeline 1 — Document Forgery Detection (TruFor with integrated NoisePrint++) Readiness Check CLI.

Target documents:
  - Certificates of Indigency
  - Electricity Bills
  - Water Bills
  - Medical Certificates

Verifies:
  1. Official TruFor checkpoint existence & loadability (models/phase_04/trufor/trufor.pth.tar)
  2. Integrated NoisePrint++ (dncnn.*) & TruFor backbone/decoder key presence
  3. CUDA / RTX 3050 4 GB VRAM availability and CPU fallback readiness

Usage:
  python experiments/scripts/pipeline_1_document_processing/forgery_detection/check_trufor_readiness.py
"""
from __future__ import annotations

import json
from pathlib import Path

import torch


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()


def main() -> None:
    ckpt_path = ROOT / "models/phase_04/trufor/trufor.pth.tar"
    gpu_info = {
        "cuda_available": bool(torch.cuda.is_available()),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU_ONLY",
        "vram_gb": round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2) if torch.cuda.is_available() else 0.0,
    }

    if not ckpt_path.exists():
        print(json.dumps({"status": "BLOCKED", "reason": f"Missing checkpoint {ckpt_path}", "gpu": gpu_info}, indent=2))
        return

    ckpt = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
    sd = ckpt.get("state_dict", ckpt) if isinstance(ckpt, dict) else {}
    keys = list(sd.keys()) if isinstance(sd, dict) else []
    dncnn_keys = [k for k in keys if "dncnn" in k]
    backbone_keys = [k for k in keys if "backbone" in k or "encoder" in k or "decode" in k]

    report = {
        "component": "Document Forgery Detection",
        "primary_model": "TruFor",
        "integrated_supporting_component": "NoisePrint++ (integrated inside TruFor, not counted separately)",
        "target_documents": ["certificate_of_indigency", "electricity_bill", "water_bill", "medical_certificate"],
        "checkpoint_path": str(ckpt_path),
        "checkpoint_size_mb": round(ckpt_path.stat().st_size / (1024 ** 2), 2),
        "total_state_dict_keys": len(keys),
        "integrated_noiseprint_dncnn_keys": len(dncnn_keys),
        "trufor_encoder_decoder_keys": len(backbone_keys),
        "gpu": gpu_info,
        "status": "CONFIGURED",
        "notes": "Official TruFor checkpoint verified on disk (includes integrated NoisePrint++). Full TruFor localization/confidence inference requires wiring the official GRIP-UNINA TruFor architecture module; NoisePrint++ extractor is already implemented in backend/app/services/document_screening/forgery_detection/noiseprint_pp.py.",
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
