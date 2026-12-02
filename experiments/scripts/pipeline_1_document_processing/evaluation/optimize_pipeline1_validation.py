"""
Validation-Only Optimization for Pipeline 1 Evidence Aggregation.

Uses ONLY Stage 4A (val_predictions.csv) and Stage 4B (val_predictions.csv) validation data.
Never touches any test split or the previously evaluated 24 test documents.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.services.document_screening.automated_pipeline import (
    _load_exif_aware_rgb,
    assess_image_quality,
    run_digital_forensics,
)


def build_image_index(search_roots: List[Path]) -> Dict[str, Path]:
    index: Dict[str, Path] = {}
    for root in search_roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
                index.setdefault(p.name, p)
    return index


def load_val_rows(csv_path: Path, stage: str) -> List[Dict[str, Any]]:
    rows = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    "filename": r["image_filename"].strip(),
                    "y_true": int(r["y_true"]),
                    "y_prob": float(r["y_prob"]),
                    "stage": stage,
                }
            )
    return rows


def main() -> None:
    image_index = build_image_index([ROOT / "data" / "raw", ROOT / "data" / "interim", ROOT / "data" / "processed"])
    val_4a = load_val_rows(
        ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4a/val_predictions.csv",
        "STAGE_4A_ID_FORGERY",
    )
    val_4b = load_val_rows(
        ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4b/val_predictions.csv",
        "STAGE_4B_DOCUMENT_MANIPULATION",
    )
    all_val = val_4a + val_4b

    # Audit forensic flag rates on authentic vs manipulated validation images
    forensic_audit = {
        "authentic": {"total": 0, "ela_flagged": 0, "noise_flagged": 0, "cmfd_flagged": 0, "meta_flagged": 0, "any_flagged": 0},
        "manipulated": {"total": 0, "ela_flagged": 0, "noise_flagged": 0, "cmfd_flagged": 0, "meta_flagged": 0, "any_flagged": 0},
    }
    val_features: List[Dict[str, Any]] = []

    for row in all_val:
        p = image_index.get(row["filename"])
        if p is None:
            continue
        pil_img, exif_meta = _load_exif_aware_rgb(p)
        rgb_np = np.asarray(pil_img)
        quality = assess_image_quality(rgb_np)
        forensics = run_digital_forensics(pil_img, rgb_np, exif_meta)

        grp = "manipulated" if row["y_true"] == 1 else "authentic"
        forensic_audit[grp]["total"] += 1
        ef = bool(forensics["ela_forensics"].get("flagged"))
        nf = bool(forensics["noise_forensics"].get("flagged"))
        cf = bool(forensics["copy_move_forensics"].get("flagged"))
        mf = bool(forensics["metadata_forensics"].get("flagged"))
        forensic_audit[grp]["ela_flagged"] += int(ef)
        forensic_audit[grp]["noise_flagged"] += int(nf)
        forensic_audit[grp]["cmfd_flagged"] += int(cf)
        forensic_audit[grp]["meta_flagged"] += int(mf)
        forensic_audit[grp]["any_flagged"] += int(ef or nf or cf or mf)

        val_features.append(
            {
                **row,
                "quality_tier": quality["quality_tier"],
                "ela_score": forensics["ela_forensics"].get("score"),
                "noise_score": forensics["noise_forensics"].get("score"),
                "cmfd_score": forensics["copy_move_forensics"].get("score"),
                "meta_score": forensics["metadata_forensics"].get("score"),
                "forensic_flags": int(ef) + int(nf) + int(cf) + int(mf),
            }
        )

    # Sweep evidence weight configurations on validation set
    # Stage-specific validated thresholds: 4A=0.81, 4B=0.50
    candidates = [
        {"name": "w_neural_0.55_legacy", "w_neural": 0.55, "w_forensic_each": 0.1125, "margin": 0.10},
        {"name": "w_neural_0.75_margin_0.08", "w_neural": 0.75, "w_forensic_each": 0.0625, "margin": 0.08},
        {"name": "w_neural_0.80_margin_0.08", "w_neural": 0.80, "w_forensic_each": 0.0500, "margin": 0.08},
        {"name": "w_neural_0.85_margin_0.05", "w_neural": 0.85, "w_forensic_each": 0.0375, "margin": 0.05},
    ]

    sweep_results = []
    for cfg in candidates:
        tp = tn = fp = fn = inc = 0
        for item in val_features:
            if item["quality_tier"] == "CRITICAL_LOW":
                inc += 1
                continue
            th = 0.81 if item["stage"] == "STAGE_4A_ID_FORGERY" else 0.50
            p_m = item["y_prob"]
            # Dynamic weighted score
            w_sum = cfg["w_neural"]
            s_sum = cfg["w_neural"] * p_m
            for k in ("ela_score", "noise_score", "cmfd_score", "meta_score"):
                if item[k] is not None:
                    w_sum += cfg["w_forensic_each"]
                    s_sum += cfg["w_forensic_each"] * item[k]
            agg = s_sum / w_sum

            # Decision: high-confidence neural overrides isolated noisy forensic spikes
            if p_m >= th + cfg["margin"]:
                pred = 1
            elif p_m <= th - cfg["margin"]:
                pred = 0
            else:
                # Borderline neural zone -> use combined aggregate score & forensic corroboration
                if agg >= th or item["forensic_flags"] >= 2:
                    pred = 1
                elif agg <= th - 0.15 and item["forensic_flags"] == 0:
                    pred = 0
                else:
                    pred = -1

            if pred == -1:
                inc += 1
            elif pred == 1 and item["y_true"] == 1:
                tp += 1
            elif pred == 0 and item["y_true"] == 0:
                tn += 1
            elif pred == 1 and item["y_true"] == 0:
                fp += 1
            else:
                fn += 1

        n = len(val_features)
        dec = tp + tn + fp + fn
        sweep_results.append(
            {
                **cfg,
                "n_val": n,
                "overall_accuracy": round((tp + tn) / max(1, n), 4),
                "decisive_accuracy": round((tp + tn) / max(1, dec), 4),
                "coverage": round(dec / max(1, n), 4),
                "inconclusive_rate": round(inc / max(1, n), 4),
                "tp": tp,
                "tn": tn,
                "fp": fp,
                "fn": fn,
                "inc": inc,
            }
        )

    out = {
        "validation_samples_audited": len(val_features),
        "forensic_false_positive_audit": forensic_audit,
        "validation_weight_sweep": sweep_results,
    }
    out_dir = ROOT / "experiments/reports/pipeline_1_document_processing/defense_lock_optimization"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "validation_optimization_audit.json"
    out_file.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
