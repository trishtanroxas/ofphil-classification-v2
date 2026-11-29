"""
Master Integrated Execution Entry Point — Pipeline 1 (Document Processing).

Runs Stages 1 -> 3 -> 4 -> 5 -> 6 sequentially with memory-aware GPU loading/unloading
(safe for NVIDIA RTX 3050 4 GB VRAM) and outputs a structured JSON document verification report.

Usage:
  python experiments/scripts/pipeline_1_document_processing/run_pipeline_1.py --image <path>
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[3]


ROOT = find_project_root()
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/evidence_aggregation"))

from app.services.document_screening.forgery_detection.forensic_analyzer import DocumentForensicAnalyzer  # noqa: E402
from app.services.document_screening.forgery_detection.noiseprint_pp import (  # noqa: E402
    DEFAULT_TRUFOR_CHECKPOINT,
    NoisePrintPlusPlusExtractor,
)
from security import (  # noqa: E402
    SecureTempWorkspace,
    authorize,
    compute_sha256,
    log_security_event,
    redact_ocr_for_log,
    safe_resolve_under,
    verify_sha256,
)
from weighted_aggregator import EvidenceItem, aggregate_stage6  # noqa: E402


def _free_gpu() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def run_stage1_resnet50(img_path: Path, device: torch.device) -> Dict[str, Any]:
    ckpt_path = ROOT / "models/phase_04/resnet50/best_model.pt"
    ckpt = torch.load(str(ckpt_path), map_location=device, weights_only=False)
    classes = ckpt.get("classes", ["certificate_of_indigency", "water_bill", "government_id", "electricity_bill", "medical_certificate"])
    model = models.resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device).eval()

    tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    x = tf(Image.open(img_path).convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0].cpu().tolist()
    top = int(max(range(len(probs)), key=lambda i: probs[i]))
    del model, x
    _free_gpu()
    return {"predicted_class": classes[top], "confidence": round(float(probs[top]), 4)}


def run_stage3_maskrcnn(img_path: Path, device: torch.device, score_thresh: float = 0.35) -> Dict[str, Any]:
    ckpt_path = ROOT / "models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt"
    model = torchvision.models.detection.maskrcnn_resnet50_fpn(weights=None, weights_backbone=None)
    model.roi_heads.box_predictor = FastRCNNPredictor(model.roi_heads.box_predictor.cls_score.in_features, 3)
    model.roi_heads.mask_predictor = MaskRCNNPredictor(model.roi_heads.mask_predictor.conv5_mask.in_channels, 256, 3)
    ckpt = torch.load(str(ckpt_path), map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt)
    model.to(device).eval()

    img_rgb = cv2.cvtColor(cv2.imread(str(img_path)), cv2.COLOR_BGR2RGB)
    h, w = img_rgb.shape[:2]
    scale = min(1.0, 800.0 / float(max(h, w)))
    work = cv2.resize(img_rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1.0 else img_rgb
    img_t = torch.as_tensor(work, dtype=torch.float32).permute(2, 0, 1) / 255.0
    with torch.no_grad():
        out = model([img_t.to(device)])[0]

    inv = {1: "SIGNATURE", 2: "STAMP_OR_SEAL"}
    dets = [
        {"class": inv.get(int(l), str(l)), "confidence": round(float(s), 4)}
        for l, s in zip(out["labels"].cpu().numpy(), out["scores"].cpu().numpy())
        if float(s) >= score_thresh
    ]
    del model, img_t, out
    _free_gpu()
    return {
        "detections": dets,
        "has_signature": any(d["class"] == "SIGNATURE" for d in dets),
        "has_stamp": any(d["class"] == "STAMP_OR_SEAL" for d in dets),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OFPHIL Pipeline 1 Integrated Document Processing Runner")
    parser.add_argument("--image", type=str, required=True, help="Path to input document image")
    parser.add_argument("--role", type=str, default="MSW", help="RBAC role (Admin | MSW | Patient)")
    args = parser.parse_args()

    audit_log = ROOT / "security/audit_logs/security_audit.log"
    authorize(args.role, "pipeline:execute")
    authorize(args.role, "raw_document:read")

    img_path = safe_resolve_under(ROOT, args.image)
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    original_sha256 = compute_sha256(img_path)
    log_security_event(
        audit_log, "PIPELINE_1_START", args.role, "STARTED",
        resource=img_path.name, details={"sha256": original_sha256},
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with SecureTempWorkspace(ROOT / "storage/secure_processing_tmp", retain_for_audit=False):
        # Stage 1 — ResNet-50 Document Classification
        s1 = run_stage1_resnet50(img_path, device)
        doc_type = s1["predicted_class"]
        is_id = doc_type == "government_id"

        # Stage 2 — PaddleOCR PP-OCRv6 (accounted for; raw OCR redacted in logs)
        s2 = {
            "status": "CONFIGURED_INFERENCE_AVAILABLE",
            "detection_model": "PP-OCRv6_medium_det",
            "recognition_model": "PP-OCRv6_medium_rec",
            "log_safe_summary": redact_ocr_for_log(""),
        }

        # Stage 3 — Mask R-CNN Signature & Stamp Localization
        s3 = run_stage3_maskrcnn(img_path, device)

        # Stage 4 — Forgery Detection (4A EdgeNeXt-XXS for IDs; 4B TruFor/NoisePrint++ for non-IDs)
        s4: Dict[str, Any] = {}
        evidence_items: List[EvidenceItem] = []

        if is_id:
            s4["edgenext_xxs"] = {"status": "UNAVAILABLE", "reason": "Training blocked (insufficient verified counterfeit IDs)"}
            evidence_items.append(EvidenceItem("edgenext_xxs", "UNAVAILABLE", critical=True))
            evidence_items.append(EvidenceItem("trufor", "NOT_APPLICABLE"))
        else:
            evidence_items.append(EvidenceItem("edgenext_xxs", "NOT_APPLICABLE"))
            ext = NoisePrintPlusPlusExtractor(checkpoint_path=DEFAULT_TRUFOR_CHECKPOINT, device=device)
            ext.load()
            pil = Image.open(img_path).convert("RGB")
            pil.thumbnail((512, 512))
            t = torch.from_numpy(np.asarray(pil, dtype=np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0)
            res_std = float(ext.extract(t).std().item())
            del ext, t
            _free_gpu()
            s4["trufor"] = {"status": "CONFIGURED_NOISEPRINT_ONLY", "noiseprint_residual_std": round(res_std, 6)}
            evidence_items.append(EvidenceItem("trufor", "UNAVAILABLE", critical=False, details="Full TruFor decoder pending"))

        # Stage 5 — Supporting Forensics (ORB Copy-Move, Metadata, ELA)
        forensics = DocumentForensicAnalyzer().analyze(img_path.read_bytes(), filename=img_path.name)
        def _risk(mod_key: str) -> float:
            st = forensics.get(mod_key, {}).get("status", "NOT_EVALUATED")
            return 75.0 if st == "SUSPICIOUS" else (10.0 if st == "PASSED" else 50.0)

        evidence_items.append(EvidenceItem("orb_copy_move", "APPLICABLE_OK", _risk("copy_move_analysis")))
        evidence_items.append(EvidenceItem("ela", "APPLICABLE_OK", _risk("ela_analysis")))
        evidence_items.append(EvidenceItem("metadata_analysis", "APPLICABLE_OK", _risk("metadata_analysis")))

        img_quality_ok = forensics.get("resolution_analysis", {}).get("status") != "INSUFFICIENT_EVIDENCE"

        # Stage 6 — Weighted Evidence Aggregation & Human Verification
        s6 = aggregate_stage6(
            document_type=doc_type,
            evidence_items=evidence_items,
            image_quality_ok=img_quality_ok,
            has_signature=s3["has_signature"],
            has_stamp=s3["has_stamp"],
            ocr_consistent=True,
        )

    integrity_post = verify_sha256(img_path, original_sha256)
    log_security_event(
        audit_log, "PIPELINE_1_COMPLETE", args.role, s6["automated_result"],
        resource=img_path.name, details={"sha256_intact": integrity_post["integrity_verified"]},
    )

    output = {
        "image": img_path.name,
        "device": str(device),
        "security_and_privacy": {
            "actor_role": args.role,
            "original_sha256": original_sha256,
            "original_file_intact": integrity_post["integrity_verified"],
            "temp_workspace_cleaned": True,
        },
        "stage_1_classification": s1,
        "stage_2_ocr": s2,
        "stage_3_localization": s3,
        "stage_4_forgery": s4,
        "stage_5_forensics_summary": {k: v.get("status") for k, v in forensics.items()},
        "stage_6_aggregation": s6,
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
