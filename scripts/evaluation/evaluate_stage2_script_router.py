"""
Independent Evaluation of the Non-Training Stage 2 Printed vs. Handwritten Crop Router.

Evaluates on:
  1. Validation split (printed val_list.txt + handwritten_val_ofphil_98_verified.txt)
  2. Locked Test split (1,478 printed + 83 handwritten = 1,561 crops)

Zero training, zero test-set threshold tuning. Saves JSON metrics to
reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_script_router_eval.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.ocr_script_router import classify_text_crop_script  # noqa: E402

PRINTED_VAL = ROOT / "data/processed/pipeline_1_paddleocr_printed/val_list.txt"
HW_VAL = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
PRINTED_TEST = ROOT / "data/processed/pipeline_1_paddleocr_printed/test_list.txt"
HW_TEST = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"
OUT_JSON = ROOT / "reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final/stage2_script_router_eval.json"


def load_manifest_paths(path: Path) -> list[Path]:
    paths = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rel = line.split("\t")[0].strip()
        p = Path(rel)
        if not p.is_absolute():
            p = ROOT / rel
            if not p.exists():
                p = path.parent / rel
        paths.append(p)
    return paths


def eval_split(printed_list: Path, hw_list: Path) -> dict:
    samples = [(p, "printed") for p in load_manifest_paths(printed_list)] + [
        (p, "handwritten") for p in load_manifest_paths(hw_list)
    ]
    # Confusion matrix on route_branch (positive class = handwritten)
    tp = fp = tn = fn = 0
    uncertain_count = 0
    uncertain_printed = 0
    uncertain_hw = 0
    decided_tp = decided_fp = decided_tn = decided_fn = 0

    for img_path, gt in samples:
        img = cv2.imread(str(img_path))
        res = classify_text_crop_script(img)
        pred = res["route_branch"]
        is_unc = res["uncertain"]
        if is_unc:
            uncertain_count += 1
            if gt == "printed":
                uncertain_printed += 1
            else:
                uncertain_hw += 1
        if gt == "handwritten" and pred == "handwritten":
            tp += 1
            if not is_unc:
                decided_tp += 1
        elif gt == "printed" and pred == "handwritten":
            fp += 1
            if not is_unc:
                decided_fp += 1
        elif gt == "printed" and pred == "printed":
            tn += 1
            if not is_unc:
                decided_tn += 1
        else:
            fn += 1
            if not is_unc:
                decided_fn += 1

    total = len(samples)
    acc = (tp + tn) / max(1, total)
    prec_hw = tp / max(1, tp + fp)
    rec_hw = tp / max(1, tp + fn)
    f1_hw = (2 * prec_hw * rec_hw / (prec_hw + rec_hw)) if (prec_hw + rec_hw) > 0 else 0.0

    prec_pr = tn / max(1, tn + fn)
    rec_pr = tn / max(1, tn + fp)
    f1_pr = (2 * prec_pr * rec_pr / (prec_pr + rec_pr)) if (prec_pr + rec_pr) > 0 else 0.0
    macro_f1 = 0.5 * (f1_hw + f1_pr)

    decided_total = total - uncertain_count
    decided_acc = (decided_tp + decided_tn) / max(1, decided_total)

    return {
        "n_total": total,
        "n_printed": tn + fp,
        "n_handwritten": tp + fn,
        "uncertain_total": uncertain_count,
        "uncertain_rate": round(uncertain_count / max(1, total), 4),
        "uncertain_breakdown": {"printed": uncertain_printed, "handwritten": uncertain_hw},
        "overall_routing_accuracy": round(acc, 4),
        "decided_only_accuracy": round(decided_acc, 4),
        "handwritten_precision": round(prec_hw, 4),
        "handwritten_recall": round(rec_hw, 4),
        "handwritten_f1": round(f1_hw, 4),
        "printed_precision": round(prec_pr, 4),
        "printed_recall": round(rec_pr, 4),
        "printed_f1": round(f1_pr, 4),
        "macro_f1": round(macro_f1, 4),
        "confusion_matrix": {
            "true_printed_pred_printed_TN": tn,
            "true_printed_pred_handwritten_FP": fp,
            "true_handwritten_pred_printed_FN": fn,
            "true_handwritten_pred_handwritten_TP": tp,
        },
    }


def main() -> None:
    report = {
        "validation_split": eval_split(PRINTED_VAL, HW_VAL),
        "locked_test_split": eval_split(PRINTED_TEST, HW_TEST),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
