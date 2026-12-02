"""
Pipeline 1 — Stage 4C: Siamese Signature Verification Evaluation Metrics.
Computes FAR, FRR, EER, ROC-AUC, Verification Accuracy, Confusion Matrix, and Threshold Calibration.
"""
from __future__ import annotations

from typing import Any, Dict, Sequence

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score, roc_curve


def compute_verification_metrics(
    distances: Sequence[float],
    labels: Sequence[int],
) -> Dict[str, Any]:
    """
    labels: 1 = genuine same-signer pair (smaller distance), 0 = dissimilar / forgery (larger distance).
    Similarity score = -distance.
    """
    d = np.asarray(distances, dtype=float)
    y = np.asarray(labels, dtype=int)
    scores = -d

    roc_auc = float(roc_auc_score(y, scores)) if len(np.unique(y)) == 2 else 0.0
    fpr, tpr, thresholds = roc_curve(y, scores, pos_label=1)
    fnr = 1.0 - tpr
    eer_idx = int(np.nanargmin(np.abs(fnr - fpr)))
    eer = float((fpr[eer_idx] + fnr[eer_idx]) / 2.0)
    best_dist_threshold = float(-thresholds[eer_idx])

    preds = (d <= best_dist_threshold).astype(int)
    acc = float(accuracy_score(y, preds))
    cm = confusion_matrix(y, preds, labels=[0, 1]).tolist()
    tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]
    far = float(fp / max(1, fp + tn))
    frr = float(fn / max(1, fn + tp))

    return {
        "eer": round(eer, 4),
        "far_at_eer": round(far, 4),
        "frr_at_eer": round(frr, 4),
        "roc_auc": round(roc_auc, 4),
        "verification_accuracy": round(acc, 4),
        "calibrated_distance_threshold": round(best_dist_threshold, 4),
        "confusion_matrix": cm,
    }
