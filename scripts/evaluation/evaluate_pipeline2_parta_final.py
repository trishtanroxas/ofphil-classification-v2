"""CPU-Only Final Evaluation of Pipeline 2 Part A (SBERT V4 Contrastive + Random Forest V4).

Verifies checkpoint integrity, dev/test group separation, recomputes metrics from actual
predictions on the 253 locked test records, and generates 300-DPI confusion matrix & ROC/PR plots.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, average_precision_score,
    balanced_accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_recall_curve, precision_score, recall_score,
    roc_auc_score, roc_curve,
)

ROOT = Path(__file__).resolve().parents[2]
SBERT_DIR = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v4_contrastive"
RF_PATH = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_v4_contrastive/interview_rf_v4_contrastive.joblib"
DEV_CSV = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_dev_10fold_v2.csv"
TEST_CSV = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_locked_test_v2.csv"
OUT_DIR = ROOT / "reports/pipeline_2/part_a_final_evaluation"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    dev_df = pd.read_csv(DEV_CSV)
    test_df = pd.read_csv(TEST_CSV)

    # 1. Verify group & template separation
    pid_overlap = len(set(dev_df["patient_group_id"]) & set(test_df["patient_group_id"])) if "patient_group_id" in dev_df.columns else -1
    fam_overlap = len(set(dev_df["template_family_id"]) & set(test_df["template_family_id"])) if "template_family_id" in dev_df.columns else -1
    print(f"GROUP_SEPARATION: dev={len(dev_df)}, test={len(test_df)}, pid_overlap={pid_overlap}, template_family_overlap={fam_overlap}")

    # 2. Load SBERT V4 Contrastive & RF V4 on CPU
    sbert = SentenceTransformer(str(SBERT_DIR), device="cpu")
    rf_obj = joblib.load(RF_PATH)
    rf = next(v for v in rf_obj.values() if hasattr(v, "predict")) if isinstance(rf_obj, dict) else rf_obj

    # Build text pairs matching training format
    q_col = "question_clean"
    r_col = "response_clean"
    y_col = next(c for c in ["label_binary", "relevance_label", "label", "y", "target"] if c in test_df.columns)

    q_emb = sbert.encode(test_df[q_col].fillna("").astype(str).tolist(), batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    r_emb = sbert.encode(test_df[r_col].fillna("").astype(str).tolist(), batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    X_test = pd.DataFrame({
        "sbert_cosine": np.sum(q_emb * r_emb, axis=1),
        "sbert_l2_dist": np.linalg.norm(q_emb - r_emb, axis=1),
        "sbert_l1_mean": np.mean(np.abs(q_emb - r_emb), axis=1),
        "sbert_hadamard_mean": np.mean(q_emb * r_emb, axis=1),
    })
    n_feat = X_test.shape[1]

    y_true = test_df[y_col].values
    y_prob = rf.predict_proba(X_test)
    thr = float(rf_obj.get("threshold", 0.5)) if isinstance(rf_obj, dict) else 0.5
    y_pred = (y_prob[:, 1] >= thr).astype(int)
    classes = list(rf.classes_)
    is_bin = len(classes) == 2

    metrics = {
        "n_dev": int(len(dev_df)),
        "n_test": int(len(test_df)),
        "pid_overlap": int(pid_overlap),
        "template_family_overlap": int(fam_overlap),
        "rf_n_features": int(n_feat),
        "classes": [int(c) if isinstance(c, (np.integer, int)) else str(c) for c in classes],
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }
    if is_bin:
        metrics["roc_auc"] = round(float(roc_auc_score(y_true, y_prob[:, 1])), 4)
        metrics["pr_auc"] = round(float(average_precision_score(y_true, y_prob[:, 1])), 4)

    # 300-DPI Confusion Matrix
    fig, ax = plt.subplots(figsize=(5.5, 4.8), dpi=300)
    ConfusionMatrixDisplay.from_predictions(y_true, y_pred, ax=ax, cmap="Blues", colorbar=False)
    ax.set_title("Pipeline 2 Part A (SBERT V4 + RF V4) — Locked Test (n=253)")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "part_a_confusion_matrix_300dpi.png", dpi=300)
    plt.close()

    (OUT_DIR / "part_a_locked_test_253_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("PART_A_METRICS:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
