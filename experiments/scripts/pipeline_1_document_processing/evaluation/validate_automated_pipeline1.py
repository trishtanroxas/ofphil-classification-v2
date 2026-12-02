"""
End-to-End Validation Script for Finalized Pipeline 1 — Fully Automated Document Authenticity Assessment.

Evaluates the complete automated pipeline (ResNet-50, PaddleOCR, YOLO11n, EfficientNetV2-S 4A/4B,
OpenCV reference-free signature & stamp analysis, digital forensics, rule-based validation,
and centralized evidence consolidation forwarding) on independent labeled test documents.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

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


def load_stratified_test_samples(
    csv_path: Path,
    image_index: Dict[str, Path],
    max_per_class: int = 8,
    source_tag: str = "stage4b",
) -> List[Tuple[Path, int, str]]:
    pos: List[Tuple[Path, int, str]] = []
    neg: List[Tuple[Path, int, str]] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fname = row["image_filename"].strip()
            y_true = int(row["y_true"])
            if fname not in image_index:
                continue
            if y_true == 1 and len(pos) < max_per_class:
                pos.append((image_index[fname], 1, source_tag))
            elif y_true == 0 and len(neg) < max_per_class:
                neg.append((image_index[fname], 0, source_tag))
            if len(pos) >= max_per_class and len(neg) >= max_per_class:
                break
    return neg + pos


def main() -> None:
    search_roots = [ROOT / "data" / "raw", ROOT / "data" / "interim", ROOT / "data" / "processed"]
    image_index = build_image_index(search_roots)

    s4a_csv = ROOT / "experiments" / "reports" / "pipeline_1_document_processing" / "stage4_v3_final" / "stage4a" / "test_predictions.csv"
    s4b_csv = ROOT / "experiments" / "reports" / "pipeline_1_document_processing" / "stage4_v3_final" / "stage4b" / "test_predictions.csv"

    samples: List[Tuple[Path, int, str]] = []
    if s4a_csv.exists():
        samples.extend(load_stratified_test_samples(s4a_csv, image_index, max_per_class=6, source_tag="stage4a_id_test"))
    if s4b_csv.exists():
        samples.extend(load_stratified_test_samples(s4b_csv, image_index, max_per_class=6, source_tag="stage4b_doc_test"))

    forwarded_payloads: List[Dict[str, object]] = []
    pipeline = AutomatedDocumentAuthenticityPipeline(
        enable_ocr=True,
        consolidation_callback=lambda payload: forwarded_payloads.append(payload),
    )

    records = []
    tp = tn = fp = fn = inconclusive_auth = inconclusive_manip = 0
    t0_all = time.perf_counter()

    for img_path, y_true, src_tag in samples:
        t0 = time.perf_counter()
        report = pipeline.assess_document(img_path, document_id=img_path.stem)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        pred_cls = report["decision"]["classification"]
        if pred_cls == "INCONCLUSIVE":
            if y_true == 1:
                inconclusive_manip += 1
            else:
                inconclusive_auth += 1
        elif pred_cls == "SUSPECTED_MANIPULATED":
            if y_true == 1:
                tp += 1
            else:
                fp += 1
        elif pred_cls == "LIKELY_AUTHENTIC":
            if y_true == 0:
                tn += 1
            else:
                fn += 1

        records.append(
            {
                "filename": img_path.name,
                "source_split": src_tag,
                "y_true": y_true,
                "y_true_label": "MANIPULATED" if y_true == 1 else "AUTHENTIC",
                "predicted_classification": pred_cls,
                "doc_class": report["document_classification"].get("predicted_class"),
                "doc_class_conf": report["document_classification"].get("confidence"),
                "stage4_model": report["forgery_detection"].get("model_stage"),
                "stage4_manip_prob": report["forgery_detection"].get("manipulation_probability"),
                "aggregate_risk_score": report["decision"].get("aggregate_risk_score"),
                "yolo_counts": report["element_localization"].get("counts"),
                "ocr_status": report["ocr_extraction"].get("status"),
                "ocr_words": report["ocr_extraction"].get("word_count"),
                "signature_status": report["signature_analysis"].get("status"),
                "stamp_status": report["stamp_seal_analysis"].get("status"),
                "latency_ms": dt_ms,
            }
        )

    total_time_s = round(time.perf_counter() - t0_all, 2)
    decisive = tp + tn + fp + fn
    acc_decisive = (tp + tn) / decisive if decisive > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    summary = {
        "total_evaluated": len(samples),
        "decisive_count": decisive,
        "inconclusive_count": inconclusive_auth + inconclusive_manip,
        "inconclusive_breakdown": {
            "true_authentic": inconclusive_auth,
            "true_manipulated": inconclusive_manip,
        },
        "confusion_matrix_decisive": {"TP": tp, "TN": tn, "FP": fp, "FN": fn},
        "metrics_on_decisive": {
            "accuracy": round(acc_decisive, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
        },
        "forwarded_to_centralized_consolidation_count": len(forwarded_payloads),
        "total_runtime_seconds": total_time_s,
        "mean_latency_ms": round(sum(r["latency_ms"] for r in records) / max(1, len(records)), 2),
        "records": records,
    }

    out_dir = ROOT / "experiments" / "reports" / "pipeline_1_document_processing" / "automated_pipeline1_validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "validation_report.json"
    out_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps({k: v for k, v in summary.items() if k != "records"}, indent=2))
    print(f"Saved full validation report to: {out_file}")


if __name__ == "__main__":
    main()
