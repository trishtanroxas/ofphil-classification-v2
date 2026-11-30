"""
Pipeline 1 — ID Forgery Detection (EdgeNeXt-XXS + NoisePrint++) Readiness Check CLI.

Verifies:
  1. Primary model availability: EdgeNeXt-XXS (timm: edgenext_xx_small.in1k)
  2. Supporting component availability: NoisePrint++ (models/phase_04/trufor/trufor.pth.tar)
  3. Verified authenticity ground-truth counts in image_quality_authenticity_annotations.csv
     (strictly excluding UNVERIFIED / NEEDS_VERIFICATION from training counts).

Usage:
  python experiments/scripts/pipeline_1_document_processing/forgery_detection/check_edgenext_readiness.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd


def find_project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "data").is_dir() and (p / "models").is_dir():
            return p
    return Path(__file__).resolve().parents[4]


ROOT = find_project_root()
sys.path.insert(0, str(ROOT / "backend"))


def main() -> None:
    meta_csv = ROOT / "data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv"
    trufor_ckpt = ROOT / "models/phase_04/trufor/trufor.pth.tar"
    mask_csv = ROOT / "data/interim/document_processing/ground_truth_annotations/forgery_localization_manifest.csv"

    verified_counts = {"AUTHENTIC": 0, "COUNTERFEIT": 0, "SYNTHETIC_AUTHENTIC": 0, "SYNTHETIC_MANIPULATED": 0}
    total_rows = 0
    if meta_csv.exists() and meta_csv.stat().st_size > 0:
        df = pd.read_csv(meta_csv, dtype=str).fillna("")
        total_rows = len(df)
        ver = df[df["verification_status"].str.strip() == "VERIFIED"]
        for k in verified_counts:
            verified_counts[k] = int((ver["authenticity_label"].str.strip() == k).sum())

    pixel_masks = 0
    if mask_csv.exists() and mask_csv.stat().st_size > 0:
        mdf = pd.read_csv(mask_csv)
        if "has_pixel_mask" in mdf.columns:
            pixel_masks = int(mdf["has_pixel_mask"].astype(bool).sum())

    import timm
    edgenext_available = "edgenext_xx_small.in1k" in timm.list_models("*edgenext_xx_small*")

    blockers = []
    if verified_counts["AUTHENTIC"] < 20 or verified_counts["COUNTERFEIT"] < 20:
        blockers.append("Insufficient VERIFIED AUTHENTIC/COUNTERFEIT ground-truth labels (UNVERIFIED excluded).")
    if pixel_masks == 0:
        blockers.append("0 pixel-level forgery localization masks available.")
    blockers.append("No authorized EdgeNeXt-XXS training loop implemented yet (template only).")

    report = {
        "component": "ID Forgery Detection",
        "primary_model": "EdgeNeXt-XXS (edgenext_xx_small.in1k)",
        "supporting_component": "NoisePrint++ (TruFor DnCNN)",
        "edgenext_model_available": edgenext_available,
        "noiseprint_checkpoint_exists": trufor_ckpt.exists(),
        "metadata_csv_rows": total_rows,
        "verified_label_counts": verified_counts,
        "pixel_masks_available": pixel_masks,
        "status": "BLOCKED" if blockers else "READY",
        "blockers": blockers,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
