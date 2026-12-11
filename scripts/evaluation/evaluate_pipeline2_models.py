"""
OFPHIL Pipeline 2 — Post-Training Evaluation & 300 DPI Academic Graph Generator.

Computes Accuracy, Balanced Accuracy, Precision, Recall, F1 (Binary/Macro/Weighted),
Sensitivity, Specificity, FPR, FNR, ROC-AUC, PR-AUC, Confusion Matrix, and 300 DPI
publication-ready figures (ROC, PR, Confusion Matrix, Calibration) once official
locked_test_predictions.csv files exist.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def compute_full_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sensitivity = tp / (tp + fn) if (tp + fn) else 0.0
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_binary": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "sensitivity": round(float(sensitivity), 4),
        "specificity": round(float(specificity), 4),
        "fpr": round(float(1.0 - specificity), 4),
        "fnr": round(float(1.0 - sensitivity), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def save_300dpi_plots(y_true: np.ndarray, y_prob: np.ndarray, title: str, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # ROC Curve
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    plt.figure(figsize=(6, 5), dpi=300)
    plt.plot(fpr, tpr, label=f"AUC = {roc_auc_score(y_true, y_prob):.3f}", lw=2)
    plt.plot([0, 1], [0, 1], "k--", lw=1)
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title(f"{title} — ROC Curve")
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(out_dir / "roc_curve_300dpi.png", dpi=300)
    plt.close()

    # PR Curve
    prec, rec, _ = precision_recall_curve(y_true, y_prob)
    plt.figure(figsize=(6, 5), dpi=300)
    plt.plot(rec, prec, label=f"PR-AUC = {average_precision_score(y_true, y_prob):.3f}", lw=2)
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title(f"{title} — Precision-Recall Curve")
    plt.legend(loc="lower left")
    plt.tight_layout()
    plt.savefig(out_dir / "pr_curve_300dpi.png", dpi=300)
    plt.close()

    # Calibration Curve
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=8, strategy="uniform")
    plt.figure(figsize=(6, 5), dpi=300)
    plt.plot(prob_pred, prob_true, "s-", label=title)
    plt.plot([0, 1], [0, 1], "k--", label="Perfectly calibrated")
    plt.xlabel("Mean Predicted Probability")
    plt.ylabel("Fraction of Positives")
    plt.title(f"{title} — Calibration Curve")
    plt.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(out_dir / "calibration_curve_300dpi.png", dpi=300)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Pipeline 2 locked_test_predictions.csv")
    parser.add_argument("--predictions-csv", type=Path, required=True)
    parser.add_argument("--prob-col", default="y_prob")
    parser.add_argument("--title", default="OFPHIL Pipeline 2")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    df = pd.read_csv(args.predictions_csv)
    y_true = df["y_true"].to_numpy()
    y_prob = df[args.prob_col].to_numpy()
    metrics = compute_full_metrics(y_true, y_prob)
    save_300dpi_plots(y_true, y_prob, args.title, args.out_dir)
    with (args.out_dir / "evaluation_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
