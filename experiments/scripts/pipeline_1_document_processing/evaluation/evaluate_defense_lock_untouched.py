"""
Defense-Lock Final Evaluation on Separate Untouched Test Set.

- Explicitly excludes all 24 previously evaluated test documents from validation_report.json.
- Compares Model-Only (EfficientNetV2-S V3 at 4A=0.81, 4B=0.50) vs. Combined Automated Pipeline 1
  on identical untouched test documents.
- Computes all 12 defense-required metrics including ROC-AUC, Macro F1, Specificity, Coverage,
  Per-Class Inconclusive Rate, 2x3 Confusion Matrix, and End-to-End Latency.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np
from sklearn.metrics import f1_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.services.document_screening.automated_pipeline import AutomatedDocumentAuthenticityPipeline


def build_image_index(search_roots: List[Path]) -> Dict[str, Path]:
    index: Dict[str, Path] = {}
    for root in search_roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
                index.setdefault(p.name, p)
    return index


def load_untouched_samples(
    csv_path: Path,
    image_index: Dict[str, Path],
    excluded_filenames: Set[str],
    max_per_class: int = 10,
    source_tag: str = "stage4b",
) -> List[Tuple[Path, int, str]]:
    pos: List[Tuple[Path, int, str]] = []
    neg: List[Tuple[Path, int, str]] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fname = row["image_filename"].strip()
            if fname in excluded_filenames or fname not in image_index:
                continue
            y_true = int(row["y_true"])
            if y_true == 1 and len(pos) < max_per_class:
                pos.append((image_index[fname], 1, source_tag))
            elif y_true == 0 and len(neg) < max_per_class:
                neg.append((image_index[fname], 0, source_tag))
            if len(pos) >= max_per_class and len(neg) >= max_per_class:
                break
    return neg + pos


def compute_metrics(
    y_true: List[int],
    preds: List[str],
    cont_scores: List[float],
) -> Dict[str, Any]:
    n = len(y_true)
    tp = tn = fp = fn = inc_auth = inc_manip = 0
    dec_y_true: List[int] = []
    dec_y_pred: List[int] = []

    for yt, pr in zip(y_true, preds):
        if pr == "INCONCLUSIVE":
            if yt == 1:
                inc_manip += 1
            else:
                inc_auth += 1
        elif pr == "SUSPECTED_MANIPULATED":
            dec_y_true.append(yt)
            dec_y_pred.append(1)
            if yt == 1:
                tp += 1
            else:
                fp += 1
        elif pr == "LIKELY_AUTHENTIC":
            dec_y_true.append(yt)
            dec_y_pred.append(0)
            if yt == 0:
                tn += 1
            else:
                fn += 1

    decisive = tp + tn + fp + fn
    inc_total = inc_auth + inc_manip
    n_auth = sum(1 for y in y_true if y == 0)
    n_manip = sum(1 for y in y_true if y == 1)

    overall_acc = (tp + tn) / max(1, n)
    decisive_acc = (tp + tn) / max(1, decisive)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    specificity = tn / max(1, tn + fp)
    macro_f1 = float(f1_score(dec_y_true, dec_y_pred, average="macro")) if decisive > 0 else 0.0
    roc_auc = float(roc_auc_score(y_true, cont_scores)) if len(set(y_true)) == 2 else 0.0

    return {
        "n_total": n,
        "overall_accuracy": round(overall_acc, 4),
        "correct_classification_rate": round(overall_acc, 4),
        "decisive_accuracy": round(decisive_acc, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "macro_f1_score": round(macro_f1, 4),
        "specificity": round(specificity, 4),
        "roc_auc": round(roc_auc, 4),
        "decision_coverage": round(decisive / max(1, n), 4),
        "inconclusive_rate": round(inc_total / max(1, n), 4),
        "per_class_inconclusive_rate": {
            "authentic": round(inc_auth / max(1, n_auth), 4),
            "manipulated": round(inc_manip / max(1, n_manip), 4),
        },
        "confusion_matrix_with_inconclusive": {
            "true_authentic": {
                "LIKELY_AUTHENTIC": tn,
                "SUSPECTED_MANIPULATED": fp,
                "INCONCLUSIVE": inc_auth,
            },
            "true_manipulated": {
                "LIKELY_AUTHENTIC": fn,
                "SUSPECTED_MANIPULATED": tp,
                "INCONCLUSIVE": inc_manip,
            },
        },
    }


def main() -> None:
    prev_report_path = ROOT / "experiments/reports/pipeline_1_document_processing/automated_pipeline1_validation/validation_report.json"
    excluded: Set[str] = set()
    if prev_report_path.exists():
        prev = json.loads(prev_report_path.read_text(encoding="utf-8"))
        excluded = {r["filename"] for r in prev.get("records", [])}

    image_index = build_image_index([ROOT / "data" / "raw", ROOT / "data" / "interim", ROOT / "data" / "processed"])
    s4a_csv = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4a/test_predictions.csv"
    s4b_csv = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final/stage4b/test_predictions.csv"

    samples = []
    samples.extend(load_untouched_samples(s4a_csv, image_index, excluded, max_per_class=10, source_tag="stage4a_id_untouched"))
    samples.extend(load_untouched_samples(s4b_csv, image_index, excluded, max_per_class=10, source_tag="stage4b_doc_untouched"))

    forwarded: List[Dict[str, Any]] = []
    pipeline = AutomatedDocumentAuthenticityPipeline(
        enable_ocr=True,
        consolidation_callback=lambda payload: forwarded.append(payload),
    )

    y_true_all: List[int] = []
    combined_preds: List[str] = []
    combined_scores: List[float] = []
    model_only_preds: List[str] = []
    model_only_scores: List[float] = []
    latencies_ms: List[float] = []
    records: List[Dict[str, Any]] = []

    t0_all = time.perf_counter()
    for img_path, y_true, src_tag in samples:
        t0 = time.perf_counter()
        report = pipeline.assess_document(img_path, document_id=img_path.stem)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies_ms.append(dt_ms)

        s4_prob = float(report["forgery_detection"]["manipulation_probability"])
        s4_stage = str(report["forgery_detection"]["model_stage"])
        s4_th = 0.81 if "4A" in s4_stage else 0.50
        m_only_pred = "SUSPECTED_MANIPULATED" if s4_prob >= s4_th else "LIKELY_AUTHENTIC"

        comb_pred = report["decision"]["classification"]
        comb_score = float(report["decision"]["aggregate_risk_score"]) if report["decision"]["aggregate_risk_score"] is not None else s4_prob

        y_true_all.append(y_true)
        model_only_preds.append(m_only_pred)
        model_only_scores.append(s4_prob)
        combined_preds.append(comb_pred)
        combined_scores.append(comb_score)

        records.append(
            {
                "filename": img_path.name,
                "source_split": src_tag,
                "y_true": y_true,
                "doc_class": report["document_classification"]["predicted_class"],
                "stage4_model": s4_stage,
                "stage4_manip_prob": s4_prob,
                "model_only_pred": m_only_pred,
                "combined_pred": comb_pred,
                "aggregate_risk_score": comb_score,
                "latency_ms": dt_ms,
            }
        )

    total_time_s = round(time.perf_counter() - t0_all, 2)
    summary = {
        "excluded_previous_test_count": len(excluded),
        "untouched_test_samples_evaluated": len(samples),
        "forwarded_to_centralized_consolidation": len(forwarded),
        "total_runtime_seconds": total_time_s,
        "latency_ms": {
            "mean": round(float(np.mean(latencies_ms)), 2) if latencies_ms else 0.0,
            "median": round(float(np.median(latencies_ms)), 2) if latencies_ms else 0.0,
        },
        "model_only_baseline": compute_metrics(y_true_all, model_only_preds, model_only_scores),
        "combined_automated_pipeline1": compute_metrics(y_true_all, combined_preds, combined_scores),
        "records": records,
    }

    out_dir = ROOT / "experiments/reports/pipeline_1_document_processing/defense_lock_optimization"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "untouched_test_evaluation.json"
    out_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "records"}, indent=2))


if __name__ == "__main__":
    main()
