"""
OFPHIL — Chapter 4 Final Model Evaluation Results & Graphs Builder (CPU-only).
Consolidates verified existing evaluation artifacts for:
  1. ResNet-50 (Document Classification)
  2. YOLO11s (Element Localization)
  3. EfficientNetV2-S (Document Manipulation Classification)

Strictly follows Chapter 4 presentation rules:
- 300 DPI PNGs, clean white background, academic typography & colors
- No version numbers in figure titles
- No historical comparisons or ablation studies
- No fabricated metrics (unavailable items marked NOT EVALUATED)
- No PII, model weights, or raw datasets in the ZIP
"""
from __future__ import annotations

import csv
import json
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    auc,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "reports" / "OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS"
ZIP_PATH = ROOT / "reports" / "OFPHIL_CHAPTER4_FINAL_MODEL_RESULTS.zip"

# Consistent academic palette
PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "slate": "#4A6572",
    "amber": "#D97706",
    "crimson": "#B91C1C",
    "forest": "#15803D",
    "purple": "#6D28D9",
    "gray": "#6B7280",
    "light_bg": "#FFFFFF",
}

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.labelweight": "bold",
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
})


def save_fig(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_confusion_matrix(
    cm: np.ndarray,
    labels: List[str],
    title: str,
    out_path: Path,
    normalize: bool = False,
    cmap: str = "Blues",
) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 5.6))
    if normalize:
        row_sums = cm.sum(axis=1, keepdims=True)
        data = np.divide(cm.astype(float), row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums != 0)
        vmax = 1.0
    else:
        data = cm
        vmax = max(int(cm.max()), 1)

    im = ax.imshow(data, interpolation="nearest", cmap=cmap, vmin=0, vmax=vmax)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.set_ylabel("Proportion" if normalize else "Count", rotation=270, labelpad=14)

    ax.set_xticks(np.arange(len(labels)))
    ax.set_yticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=28, ha="right")
    ax.set_yticklabels(labels)
    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("True Label")
    ax.set_title(title, pad=12)
    ax.grid(False)

    thresh = vmax * 0.55
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = data[i, j]
            txt = f"{val:.2f}\n({cm[i, j]})" if normalize else f"{cm[i, j]}"
            color = "white" if val > thresh else "#111827"
            ax.text(j, i, txt, ha="center", va="center", color=color, fontsize=9.5, fontweight="bold")

    save_fig(fig, out_path)


def make_notebook(title: str, code_cells: List[Tuple[str, str]]) -> dict:
    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [f"# {title}\n", "\n", "Reproducible CPU-only evaluation summary notebook using verified saved artifacts.\n"],
        }
    ]
    for heading, code in code_cells:
        cells.append({"cell_type": "markdown", "metadata": {}, "source": [f"## {heading}\n"]})
        cells.append({
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [line + "\n" for line in code.strip().splitlines()],
        })
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def build_resnet50(fig_inventory: List[dict]) -> None:
    d = OUT_DIR / "01_ResNet50"
    g = d / "Graphs"
    g.mkdir(parents=True, exist_ok=True)

    res_json = json.loads((ROOT / "reports/pipeline_1/resnet50_reg_10ep/evaluation_results.json").read_text(encoding="utf-8"))
    hist = pd.read_csv(ROOT / "reports/pipeline_1/resnet50_reg_10ep/training_metrics.csv")
    manifest = pd.read_csv(ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv")

    class_keys = [
        "government_id",
        "certificate_of_indigency",
        "electricity_bill",
        "water_bill",
        "medical_certificate",
    ]
    class_labels = [
        "Government ID",
        "Certificate of\nIndigency",
        "Electricity Bill",
        "Water Bill",
        "Medical\nCertificate",
    ]
    class_labels_flat = [
        "Government ID",
        "Certificate of Indigency",
        "Electricity Bill",
        "Water Bill",
        "Medical Certificate",
    ]

    # 1. Training and Validation Accuracy
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(hist["epoch"], hist["train_acc"] * 100, marker="o", lw=2.2, color=PALETTE["navy"], label="Training Accuracy")
    ax.plot(hist["epoch"], hist["val_acc"] * 100, marker="s", lw=2.2, color=PALETTE["teal"], label="Validation Accuracy")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("ResNet-50: Training and Validation Accuracy")
    ax.set_xticks(hist["epoch"])
    ax.set_ylim(55, 102)
    ax.legend(frameon=True)
    save_fig(fig, g / "01_training_validation_accuracy.png")
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.1", "File": "01_ResNet50/Graphs/01_training_validation_accuracy.png", "Title": "ResNet-50: Training and Validation Accuracy", "Status": "GENERATED"})

    # 2. Training and Validation Loss
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(hist["epoch"], hist["train_loss"], marker="o", lw=2.2, color=PALETTE["navy"], label="Training Loss")
    ax.plot(hist["epoch"], hist["val_loss"], marker="s", lw=2.2, color=PALETTE["crimson"], label="Validation Loss")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Cross-Entropy Loss (Label Smoothed)")
    ax.set_title("ResNet-50: Training and Validation Loss")
    ax.set_xticks(hist["epoch"])
    ax.legend(frameon=True)
    save_fig(fig, g / "02_training_validation_loss.png")
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.2", "File": "01_ResNet50/Graphs/02_training_validation_loss.png", "Title": "ResNet-50: Training and Validation Loss", "Status": "GENERATED"})

    # 3 & 4. Confusion Matrix & Normalized Confusion Matrix
    cm = np.array(res_json["test_confusion_matrix_205"], dtype=int)
    plot_confusion_matrix(cm, class_labels_flat, "ResNet-50: Locked Test Confusion Matrix (n = 205)", g / "03_confusion_matrix.png", normalize=False)
    plot_confusion_matrix(cm, class_labels_flat, "ResNet-50: Normalized Locked Test Confusion Matrix (n = 205)", g / "04_normalized_confusion_matrix.png", normalize=True)
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.3", "File": "01_ResNet50/Graphs/03_confusion_matrix.png", "Title": "ResNet-50: Locked Test Confusion Matrix (n = 205)", "Status": "GENERATED"})
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.4", "File": "01_ResNet50/Graphs/04_normalized_confusion_matrix.png", "Title": "ResNet-50: Normalized Locked Test Confusion Matrix (n = 205)", "Status": "GENERATED"})

    # 5. Per-Class Precision, Recall, and F1-Score
    pc = res_json["test_per_class_205"]
    precs = [pc[k]["precision"] * 100 for k in class_keys]
    recs = [pc[k]["recall"] * 100 for k in class_keys]
    f1s = [pc[k]["f1-score"] * 100 for k in class_keys]
    x = np.arange(len(class_keys))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    b1 = ax.bar(x - w, precs, w, label="Precision", color=PALETTE["navy"])
    b2 = ax.bar(x, recs, w, label="Recall", color=PALETTE["teal"])
    b3 = ax.bar(x + w, f1s, w, label="F1-Score", color=PALETTE["amber"])
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(class_labels)
    ax.set_ylabel("Score (%)")
    ax.set_ylim(0, 108)
    ax.set_title("ResNet-50: Per-Class Precision, Recall, and F1-Score (Locked Test, n = 205)")
    ax.legend(frameon=True, loc="lower right")
    save_fig(fig, g / "05_per_class_metrics.png")
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.5", "File": "01_ResNet50/Graphs/05_per_class_metrics.png", "Title": "ResNet-50: Per-Class Precision, Recall, and F1-Score", "Status": "GENERATED"})

    # 6. Dataset Class Distribution
    ct = pd.crosstab(manifest["split"], manifest["label"])
    train_c = [int(ct.loc["train", i]) for i in range(5)]
    val_c = [int(ct.loc["val", i]) for i in range(5)]
    test_c = [int(ct.loc["test", i]) for i in range(5)]
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.bar(x - w, train_c, w, label=f"Train (n={sum(train_c)})", color=PALETTE["navy"])
    ax.bar(x, val_c, w, label=f"Validation (n={sum(val_c)})", color=PALETTE["teal"])
    ax.bar(x + w, test_c, w, label=f"Locked Test (n={sum(test_c)})", color=PALETTE["amber"])
    for xi, (tr, va, te) in enumerate(zip(train_c, val_c, test_c)):
        ax.text(xi - w, tr + 5, str(tr), ha="center", va="bottom", fontsize=8.5)
        ax.text(xi, va + 5, str(va), ha="center", va="bottom", fontsize=8.5)
        ax.text(xi + w, te + 5, str(te), ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels(class_labels)
    ax.set_ylabel("Number of Images")
    ax.set_ylim(0, max(train_c) + 55)
    ax.set_title("ResNet-50: Dataset Class Distribution Across Splits (Total = 1,254)")
    ax.legend(frameon=True)
    save_fig(fig, g / "06_dataset_class_distribution.png")
    fig_inventory.append({"Model": "ResNet-50", "Figure_ID": "Fig 4.6", "File": "01_ResNet50/Graphs/06_dataset_class_distribution.png", "Title": "ResNet-50: Dataset Class Distribution Across Splits", "Status": "GENERATED"})

    # Note unavailable curve artifacts honestly
    for fid, title in [
        ("N/A", "ResNet-50: ROC Curve (raw per-sample probabilities not persisted)"),
        ("N/A", "ResNet-50: Precision-Recall Curve (raw per-sample probabilities not persisted)"),
        ("N/A", "ResNet-50: Calibration Curve (raw per-sample probabilities not persisted)"),
    ]:
        fig_inventory.append({"Model": "ResNet-50", "Figure_ID": fid, "File": "NOT EVALUATED", "Title": title, "Status": "NOT EVALUATED"})

    # Dataset_Statistics.csv
    ds_rows = []
    for i, lbl in enumerate(class_labels_flat):
        ds_rows.append({
            "Class_ID": i,
            "Class_Name": lbl,
            "Train": train_c[i],
            "Validation": val_c[i],
            "Locked_Test": test_c[i],
            "Total": train_c[i] + val_c[i] + test_c[i],
        })
    ds_rows.append({
        "Class_ID": "ALL",
        "Class_Name": "Total",
        "Train": sum(train_c),
        "Validation": sum(val_c),
        "Locked_Test": sum(test_c),
        "Total": sum(train_c) + sum(val_c) + sum(test_c),
    })
    pd.DataFrame(ds_rows).to_csv(d / "Dataset_Statistics.csv", index=False)

    # Evaluation_Metrics.csv
    best_row = hist.loc[hist["epoch"] == 10].iloc[0]
    val_o = res_json["val_overall"]
    test_o = res_json["test_overall_205"]
    test_c161 = res_json["test_conservative_161"]
    gen_gap_acc = round(float(best_row["train_acc"]) - float(val_o["accuracy"]), 4)
    gen_gap_test = round(float(best_row["train_acc"]) - float(test_o["accuracy"]), 4)

    metrics_rows = [
        {"Split": "Training (Epoch 10)", "Metric": "Accuracy", "Value": f"{best_row['train_acc']:.4f}"},
        {"Split": "Training (Epoch 10)", "Metric": "Loss", "Value": f"{best_row['train_loss']:.5f}"},
        {"Split": "Validation (n=211)", "Metric": "Accuracy", "Value": f"{val_o['accuracy']:.4f}"},
        {"Split": "Validation (n=211)", "Metric": "Loss", "Value": f"{val_o['loss']:.5f}"},
        {"Split": "Validation (n=211)", "Metric": "Balanced Accuracy", "Value": f"{val_o['balanced_accuracy']:.4f}"},
        {"Split": "Validation (n=211)", "Metric": "Macro Precision", "Value": f"{val_o['macro_precision']:.4f}"},
        {"Split": "Validation (n=211)", "Metric": "Macro Recall", "Value": f"{val_o['macro_recall']:.4f}"},
        {"Split": "Validation (n=211)", "Metric": "Macro F1-Score", "Value": f"{val_o['macro_f1']:.4f}"},
        {"Split": "Validation (n=211)", "Metric": "Macro ROC-AUC", "Value": f"{val_o['macro_roc_auc']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Accuracy", "Value": f"{test_o['accuracy']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Loss", "Value": f"{test_o['loss']:.5f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Balanced Accuracy", "Value": f"{test_o['balanced_accuracy']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Macro Precision", "Value": f"{test_o['macro_precision']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Macro Recall", "Value": f"{test_o['macro_recall']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Macro F1-Score", "Value": f"{test_o['macro_f1']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Weighted Precision", "Value": f"{pc['weighted avg']['precision']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Weighted Recall", "Value": f"{pc['weighted avg']['recall']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Weighted F1-Score", "Value": f"{pc['weighted avg']['f1-score']:.4f}"},
        {"Split": "Locked Test (n=205)", "Metric": "Macro ROC-AUC", "Value": f"{test_o['macro_roc_auc']:.4f}"},
        {"Split": "Conservative Test (n=161)", "Metric": "Accuracy", "Value": f"{test_c161['accuracy']:.4f}"},
        {"Split": "Conservative Test (n=161)", "Metric": "Balanced Accuracy", "Value": f"{test_c161['balanced_accuracy']:.4f}"},
        {"Split": "Conservative Test (n=161)", "Metric": "Macro F1-Score", "Value": f"{test_c161['macro_f1']:.4f}"},
        {"Split": "Generalization", "Metric": "Train - Val Accuracy Gap", "Value": f"{gen_gap_acc:.4f}"},
        {"Split": "Generalization", "Metric": "Train - Test Accuracy Gap", "Value": f"{gen_gap_test:.4f}"},
        {"Split": "Runtime", "Metric": "Inference Latency (ms/image)", "Value": "NOT EVALUATED"},
    ]
    for k, lbl in zip(class_keys, class_labels_flat):
        metrics_rows.append({"Split": f"Locked Test Per-Class ({lbl})", "Metric": "Precision", "Value": f"{pc[k]['precision']:.4f}"})
        metrics_rows.append({"Split": f"Locked Test Per-Class ({lbl})", "Metric": "Recall", "Value": f"{pc[k]['recall']:.4f}"})
        metrics_rows.append({"Split": f"Locked Test Per-Class ({lbl})", "Metric": "F1-Score", "Value": f"{pc[k]['f1-score']:.4f}"})
        metrics_rows.append({"Split": f"Locked Test Per-Class ({lbl})", "Metric": "Support", "Value": f"{int(pc[k]['support'])}"})
    pd.DataFrame(metrics_rows).to_csv(d / "Evaluation_Metrics.csv", index=False)

    # Notebook
    nb = make_notebook("ResNet-50 — Document Classification Evaluation", [
        ("Load Saved Metrics and Training History", """
import json, pandas as pd
metrics = pd.read_csv('Evaluation_Metrics.csv')
ds = pd.read_csv('Dataset_Statistics.csv')
display(ds)
display(metrics)
"""),
    ])
    (d / "Evaluation_Notebook.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def build_yolo11s(fig_inventory: List[dict]) -> None:
    d = OUT_DIR / "02_YOLO11s"
    g = d / "Graphs"
    g.mkdir(parents=True, exist_ok=True)

    res = pd.read_csv(ROOT / "colab_exports/yolo11s_v3_1280/yolo11s_v3_1280_run/results.csv")
    res.columns = [c.strip() for c in res.columns]
    seal_inv = json.loads((ROOT / "reports/pipeline_1/yolo11s_v3_seal_investigation/seal_investigation_summary.json").read_text(encoding="utf-8"))

    # 1-3. Box, Cls, DFL Loss curves
    loss_specs = [
        ("01_box_loss.png", "train/box_loss", "val/box_loss", "YOLO11s: Training and Validation Box Loss", "Box Loss", "Fig 4.7"),
        ("02_classification_loss.png", "train/cls_loss", "val/cls_loss", "YOLO11s: Training and Validation Classification Loss", "Classification Loss", "Fig 4.8"),
        ("03_dfl_loss.png", "train/dfl_loss", "val/dfl_loss", "YOLO11s: Training and Validation Distribution Focal Loss", "Distribution Focal Loss (DFL)", "Fig 4.9"),
    ]
    for fname, tr_col, va_col, title, ylabel, fid in loss_specs:
        fig, ax = plt.subplots(figsize=(7.2, 4.6))
        ax.plot(res["epoch"], res[tr_col], lw=2.0, color=PALETTE["navy"], label="Training")
        ax.plot(res["epoch"], res[va_col], lw=2.0, color=PALETTE["crimson"], label="Validation")
        ax.set_xlabel("Epoch")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.legend(frameon=True)
        save_fig(fig, g / fname)
        fig_inventory.append({"Model": "YOLO11s", "Figure_ID": fid, "File": f"02_YOLO11s/Graphs/{fname}", "Title": title, "Status": "GENERATED"})

    # 4-7. Precision, Recall, mAP50, mAP50-95 learning curves
    metric_specs = [
        ("04_precision_learning_curve.png", "metrics/precision(B)", "YOLO11s: Validation Precision Learning Curve", "Precision", PALETTE["navy"], "Fig 4.10"),
        ("05_recall_learning_curve.png", "metrics/recall(B)", "YOLO11s: Validation Recall Learning Curve", "Recall", PALETTE["teal"], "Fig 4.11"),
        ("06_map50_learning_curve.png", "metrics/mAP50(B)", "YOLO11s: Validation mAP@50 Learning Curve", "mAP@50", PALETTE["forest"], "Fig 4.12"),
        ("07_map50_95_learning_curve.png", "metrics/mAP50-95(B)", "YOLO11s: Validation mAP@50–95 Learning Curve", "mAP@50–95", PALETTE["amber"], "Fig 4.13"),
    ]
    for fname, col, title, ylabel, color, fid in metric_specs:
        fig, ax = plt.subplots(figsize=(7.2, 4.6))
        ax.plot(res["epoch"], res[col], lw=2.2, color=color)
        best_idx = res[col].idxmax()
        ax.scatter([res.loc[best_idx, "epoch"]], [res.loc[best_idx, col]], color=PALETTE["crimson"], zorder=5,
                   label=f"Peak: {res.loc[best_idx, col]:.4f} (Epoch {int(res.loc[best_idx, 'epoch'])})")
        ax.set_xlabel("Epoch")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.set_ylim(0, 1.0)
        ax.legend(frameon=True)
        save_fig(fig, g / fname)
        fig_inventory.append({"Model": "YOLO11s", "Figure_ID": fid, "File": f"02_YOLO11s/Graphs/{fname}", "Title": title, "Status": "GENERATED"})

    # 8. Per-Class Detection Performance (AP@50: Validation vs Locked Test from verified Colab BoxPR_curve.png)
    classes = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
    val_ap50 = [0.775, 0.830, 0.878]
    test_ap50 = [0.847, 0.523, 0.818]
    x = np.arange(len(classes))
    w = 0.32
    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    b1 = ax.bar(x - w / 2, [v * 100 for v in val_ap50], w, label="Validation AP@50 (n = 113 imgs)", color=PALETTE["navy"])
    b2 = ax.bar(x + w / 2, [v * 100 for v in test_ap50], w, label="Locked Test AP@50 (n = 104 imgs)", color=PALETTE["amber"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.set_ylabel("Average Precision at IoU 0.50 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("YOLO11s: Per-Class Detection Performance (AP@50)")
    ax.legend(frameon=True)
    save_fig(fig, g / "08_per_class_detection_performance.png")
    fig_inventory.append({"Model": "YOLO11s", "Figure_ID": "Fig 4.14", "File": "02_YOLO11s/Graphs/08_per_class_detection_performance.png", "Title": "YOLO11s: Per-Class Detection Performance (AP@50)", "Status": "GENERATED"})

    # 9. Dataset & Object Instance Distribution
    tr_inst = [504, 260, 452]
    va_inst = [142, 73, 104]
    te_inst = [117, 62, 97]
    w3 = 0.25
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    ax.bar(x - w3, tr_inst, w3, label="Train (472 imgs, 1,216 inst)", color=PALETTE["navy"])
    ax.bar(x, va_inst, w3, label="Validation (113 imgs, 319 inst)", color=PALETTE["teal"])
    ax.bar(x + w3, te_inst, w3, label="Locked Test (104 imgs, 276 inst)", color=PALETTE["amber"])
    for xi, (a, b, c) in enumerate(zip(tr_inst, va_inst, te_inst)):
        ax.text(xi - w3, a + 8, str(a), ha="center", va="bottom", fontsize=8.5)
        ax.text(xi, b + 8, str(b), ha="center", va="bottom", fontsize=8.5)
        ax.text(xi + w3, c + 8, str(c), ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.set_ylabel("Number of Annotated Object Instances")
    ax.set_ylim(0, 580)
    ax.set_title("YOLO11s: Dataset Object Instance Distribution (689 Images, 1,811 Instances)")
    ax.legend(frameon=True)
    save_fig(fig, g / "09_dataset_instance_distribution.png")
    fig_inventory.append({"Model": "YOLO11s", "Figure_ID": "Fig 4.15", "File": "02_YOLO11s/Graphs/09_dataset_instance_distribution.png", "Title": "YOLO11s: Dataset Object Instance Distribution", "Status": "GENERATED"})

    # Copy verified Colab evaluation curves & bounding-box visualizations
    colab_copies = [
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/BoxF1_curve.png", "10_f1_confidence_curve_test.png", "YOLO11s: Locked Test F1-Confidence Curve", "Fig 4.16"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/BoxP_curve.png", "11_precision_confidence_curve_test.png", "YOLO11s: Locked Test Precision-Confidence Curve", "Fig 4.17"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/BoxR_curve.png", "12_recall_confidence_curve_test.png", "YOLO11s: Locked Test Recall-Confidence Curve", "Fig 4.18"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/BoxPR_curve.png", "13_precision_recall_curve_test.png", "YOLO11s: Locked Test Precision-Recall Curve", "Fig 4.19"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/confusion_matrix.png", "14_confusion_matrix_test.png", "YOLO11s: Locked Test Confusion Matrix", "Fig 4.20"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/confusion_matrix_normalized.png", "15_normalized_confusion_matrix_test.png", "YOLO11s: Normalized Locked Test Confusion Matrix", "Fig 4.21"),
        ("colab_exports/yolo11s_v3_1280/yolo11s_v3_1280_run/BoxPR_curve.png", "16_precision_recall_curve_val.png", "YOLO11s: Validation Precision-Recall Curve", "Fig 4.22"),
        ("colab_exports/yolo11s_v3_1280/yolo11s_v3_1280_run/confusion_matrix_normalized.png", "17_normalized_confusion_matrix_val.png", "YOLO11s: Normalized Validation Confusion Matrix", "Fig 4.23"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/val_batch0_labels.jpg", "18_test_ground_truth_boxes_batch0.jpg", "YOLO11s: Locked Test Ground-Truth Bounding Boxes (Batch 0)", "Fig 4.24a"),
        ("colab_exports/yolo11s_v3_1280/locked_test_eval/val_batch0_pred.jpg", "19_test_predicted_boxes_batch0.jpg", "YOLO11s: Locked Test Predicted Bounding Boxes (Batch 0)", "Fig 4.24b"),
        ("reports/pipeline_1/yolo11s_v3_seal_investigation/seal_stamp_conf_recall_curve_300dpi.png", "20_seal_stamp_confidence_recall_analysis.png", "YOLO11s: Seal/Stamp Recall Across Confidence Thresholds", "Fig 4.25"),
        ("reports/pipeline_1/yolo11s_v3_seal_investigation/missed_seal_or_stamp_val_sheet.jpg", "21_representative_missed_seal_detections.jpg", "YOLO11s: Representative Missed Seal/Stamp Detections", "Fig 4.26"),
    ]
    for src_rel, dst_name, title, fid in colab_copies:
        src = ROOT / src_rel
        if src.exists():
            shutil.copy2(src, g / dst_name)
            fig_inventory.append({"Model": "YOLO11s", "Figure_ID": fid, "File": f"02_YOLO11s/Graphs/{dst_name}", "Title": title, "Status": "VERIFIED_ARTIFACT"})

    # Dataset_Statistics.csv
    ds_rows = [
        {"Split": "Train", "Images": 472, "SIGNATURE": 504, "SEAL_OR_STAMP": 260, "LOGO": 452, "Total_Instances": 1216},
        {"Split": "Validation", "Images": 113, "SIGNATURE": 142, "SEAL_OR_STAMP": 73, "LOGO": 104, "Total_Instances": 319},
        {"Split": "Locked Test", "Images": 104, "SIGNATURE": 117, "SEAL_OR_STAMP": 62, "LOGO": 97, "Total_Instances": 276},
        {"Split": "Total", "Images": 689, "SIGNATURE": 763, "SEAL_OR_STAMP": 395, "LOGO": 653, "Total_Instances": 1811},
    ]
    pd.DataFrame(ds_rows).to_csv(d / "Dataset_Statistics.csv", index=False)

    # Evaluation_Metrics.csv (distinguish Colab 1280 candidate vs deployed 960 checkpoint)
    best_ep = res.loc[res["metrics/mAP50-95(B)"].idxmax()]
    metrics_rows = [
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Epoch 32)", "Metric": "Precision", "Value": f"{best_ep['metrics/precision(B)']:.4f}"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Epoch 32)", "Metric": "Recall", "Value": f"{best_ep['metrics/recall(B)']:.4f}"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Epoch 32)", "Metric": "mAP@50", "Value": f"{best_ep['metrics/mAP50(B)']:.4f}"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Epoch 32)", "Metric": "mAP@50-95", "Value": f"{best_ep['metrics/mAP50-95(B)']:.4f}"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Checkpoint Eval)", "Metric": "Overall mAP@50", "Value": "0.8280"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation (Best Checkpoint Eval)", "Metric": "Peak F1 (at conf=0.536)", "Value": "0.8100"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation Per-Class", "Metric": "SIGNATURE AP@50", "Value": "0.7750"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation Per-Class", "Metric": "SEAL_OR_STAMP AP@50", "Value": "0.8300"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Validation Per-Class", "Metric": "LOGO AP@50", "Value": "0.8780"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test (n=104 imgs, 276 inst)", "Metric": "Overall mAP@50", "Value": "0.7290"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test (n=104 imgs, 276 inst)", "Metric": "Peak F1 (at conf=0.481)", "Value": "0.7300"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test Per-Class", "Metric": "SIGNATURE AP@50", "Value": "0.8470"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test Per-Class", "Metric": "SEAL_OR_STAMP AP@50", "Value": "0.5230"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test Per-Class", "Metric": "LOGO AP@50", "Value": "0.8180"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Locked Test", "Metric": "mAP@50-95", "Value": "NOT EVALUATED (not persisted in Colab export)"},
        {"Checkpoint_Role": "Colab Candidate (1280px, Not Yet Deployed)", "Split": "Runtime", "Metric": "Inference Latency (ms/image)", "Value": "NOT EVALUATED"},
        {"Checkpoint_Role": "Currently Deployed Backend Checkpoint (960px, Provisional)", "Split": "Validation (n=113 imgs)", "Metric": "Precision", "Value": f"{seal_inv['v2_960_val_overall']['P']:.4f}"},
        {"Checkpoint_Role": "Currently Deployed Backend Checkpoint (960px, Provisional)", "Split": "Validation (n=113 imgs)", "Metric": "Recall", "Value": f"{seal_inv['v2_960_val_overall']['R']:.4f}"},
        {"Checkpoint_Role": "Currently Deployed Backend Checkpoint (960px, Provisional)", "Split": "Validation (n=113 imgs)", "Metric": "mAP@50", "Value": f"{seal_inv['v2_960_val_overall']['mAP50']:.4f}"},
        {"Checkpoint_Role": "Currently Deployed Backend Checkpoint (960px, Provisional)", "Split": "Validation (n=113 imgs)", "Metric": "mAP@50-95", "Value": f"{seal_inv['v2_960_val_overall']['mAP50_95']:.4f}"},
    ]
    pd.DataFrame(metrics_rows).to_csv(d / "Evaluation_Metrics.csv", index=False)

    nb = make_notebook("YOLO11s — Element Localization Evaluation", [
        ("Load Saved Metrics and Dataset Statistics", """
import pandas as pd
display(pd.read_csv('Dataset_Statistics.csv'))
display(pd.read_csv('Evaluation_Metrics.csv'))
"""),
    ])
    (d / "Evaluation_Notebook.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def build_efficientnetv2s(fig_inventory: List[dict]) -> None:
    d = OUT_DIR / "03_EfficientNetV2S"
    g = d / "Graphs"
    g.mkdir(parents=True, exist_ok=True)

    base = ROOT / "reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep"
    hist = pd.read_csv(base / "training_metrics.csv")
    fe = json.loads((base / "final_evaluation/final_evaluation_metrics.json").read_text(encoding="utf-8"))
    preds_test = pd.read_csv(base / "final_evaluation/raw_predictions_test_380.csv")
    manifest = pd.read_csv(ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_direct_raw_jpeg95_v5_optionC2/manifest_optionC2_direct_raw_q95_v5.csv")

    # 1. Training and Validation Accuracy
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    ax.plot(hist["epoch"], hist["train_acc"] * 100, marker="o", lw=2.2, color=PALETTE["navy"], label="Training Accuracy")
    ax.plot(hist["epoch"], hist["val_acc"] * 100, marker="s", lw=2.2, color=PALETTE["teal"], label="Validation Accuracy (Conservative, n = 158)")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("EfficientNetV2-S: Training and Validation Accuracy")
    ax.set_xticks(hist["epoch"])
    ax.set_ylim(60, 102)
    ax.legend(frameon=True)
    save_fig(fig, g / "01_training_validation_accuracy.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.27", "File": "03_EfficientNetV2S/Graphs/01_training_validation_accuracy.png", "Title": "EfficientNetV2-S: Training and Validation Accuracy", "Status": "GENERATED"})

    # 2. Training and Validation Loss
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    ax.plot(hist["epoch"], hist["train_loss"], marker="o", lw=2.2, color=PALETTE["navy"], label="Training Loss")
    ax.plot(hist["epoch"], hist["val_loss"], marker="s", lw=2.2, color=PALETTE["crimson"], label="Validation Loss (Conservative, n = 158)")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Binary Cross-Entropy Loss")
    ax.set_title("EfficientNetV2-S: Training and Validation Loss")
    ax.set_xticks(hist["epoch"])
    ax.legend(frameon=True)
    save_fig(fig, g / "02_training_validation_loss.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.28", "File": "03_EfficientNetV2S/Graphs/02_training_validation_loss.png", "Title": "EfficientNetV2-S: Training and Validation Loss", "Status": "GENERATED"})

    # 3 & 4. Confusion Matrix & Normalized Confusion Matrix (Full Locked Test n=380)
    cm_dict = fe["test_subgroups"]["full_locked_test_380"]["cm"]
    cm = np.array([[cm_dict["tn"], cm_dict["fp"]], [cm_dict["fn"], cm_dict["tp"]]], dtype=int)
    plot_confusion_matrix(cm, ["Authentic", "Manipulated"], "EfficientNetV2-S: Locked Test Confusion Matrix (n = 380)", g / "03_confusion_matrix.png", normalize=False)
    plot_confusion_matrix(cm, ["Authentic", "Manipulated"], "EfficientNetV2-S: Normalized Locked Test Confusion Matrix (n = 380)", g / "04_normalized_confusion_matrix.png", normalize=True)
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.29", "File": "03_EfficientNetV2S/Graphs/03_confusion_matrix.png", "Title": "EfficientNetV2-S: Locked Test Confusion Matrix (n = 380)", "Status": "GENERATED"})
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.30", "File": "03_EfficientNetV2S/Graphs/04_normalized_confusion_matrix.png", "Title": "EfficientNetV2-S: Normalized Locked Test Confusion Matrix (n = 380)", "Status": "GENERATED"})

    # Identify probability & label columns in raw_predictions_test_380.csv
    y_col = "true_label" if "true_label" in preds_test.columns else "label"
    p_col = "prob_calibrated" if "prob_calibrated" in preds_test.columns else ("calibrated_prob" if "calibrated_prob" in preds_test.columns else [c for c in preds_test.columns if "prob" in c.lower()][-1])
    y_true = preds_test[y_col].values.astype(int)
    y_prob = preds_test[p_col].values.astype(float)

    # 5. ROC Curve
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    roc_auc = auc(fpr, tpr)
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.plot(fpr, tpr, lw=2.3, color=PALETTE["navy"], label=f"EfficientNetV2-S (ROC-AUC = {roc_auc:.4f})")
    ax.plot([0, 1], [0, 1], lw=1.2, ls="--", color=PALETTE["gray"], label="Random Classifier")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Sensitivity)")
    ax.set_title("EfficientNetV2-S: Receiver Operating Characteristic Curve (n = 380)")
    ax.legend(frameon=True, loc="lower right")
    save_fig(fig, g / "05_roc_curve.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.31", "File": "03_EfficientNetV2S/Graphs/05_roc_curve.png", "Title": "EfficientNetV2-S: ROC Curve (n = 380)", "Status": "GENERATED"})

    # 6. Precision-Recall Curve
    prec_c, rec_c, _ = precision_recall_curve(y_true, y_prob)
    pr_auc = average_precision_score(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.plot(rec_c, prec_c, lw=2.3, color=PALETTE["teal"], label=f"EfficientNetV2-S (PR-AUC = {pr_auc:.4f})")
    ax.set_xlabel("Recall (Sensitivity)")
    ax.set_ylabel("Precision")
    ax.set_title("EfficientNetV2-S: Precision-Recall Curve (n = 380)")
    ax.set_ylim(0, 1.03)
    ax.legend(frameon=True, loc="lower left")
    save_fig(fig, g / "06_precision_recall_curve.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.32", "File": "03_EfficientNetV2S/Graphs/06_precision_recall_curve.png", "Title": "EfficientNetV2-S: Precision-Recall Curve (n = 380)", "Status": "GENERATED"})

    # 7. Calibration Curve (10 bins)
    bins = np.linspace(0.0, 1.0, 11)
    bin_ids = np.digitize(y_prob, bins) - 1
    bin_ids = np.clip(bin_ids, 0, 9)
    mean_pred, frac_pos = [], []
    for b in range(10):
        mask = bin_ids == b
        if mask.sum() > 0:
            mean_pred.append(y_prob[mask].mean())
            frac_pos.append(y_true[mask].mean())
    ece_val = fe["test_subgroups"]["full_locked_test_380"]["ece"]
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.plot([0, 1], [0, 1], ls="--", lw=1.2, color=PALETTE["gray"], label="Perfect Calibration")
    ax.plot(mean_pred, frac_pos, marker="o", lw=2.2, color=PALETTE["navy"], label=f"Calibrated (T = 1.35, ECE = {ece_val:.4f})")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Observed Fraction of Manipulated Documents")
    ax.set_title("EfficientNetV2-S: Reliability / Calibration Curve (n = 380)")
    ax.legend(frameon=True, loc="upper left")
    save_fig(fig, g / "07_calibration_curve.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.33", "File": "03_EfficientNetV2S/Graphs/07_calibration_curve.png", "Title": "EfficientNetV2-S: Reliability / Calibration Curve (n = 380)", "Status": "GENERATED"})

    # 8. Prediction Probability Distribution
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.hist(y_prob[y_true == 0], bins=25, alpha=0.65, color=PALETTE["teal"], label=f"Authentic (n = {(y_true == 0).sum()})")
    ax.hist(y_prob[y_true == 1], bins=25, alpha=0.65, color=PALETTE["crimson"], label=f"Manipulated (n = {(y_true == 1).sum()})")
    ax.axvline(0.28, color=PALETTE["navy"], ls="--", lw=2.0, label="Operating Threshold (0.28)")
    ax.set_xlabel("Calibrated Manipulation Probability")
    ax.set_ylabel("Number of Documents")
    ax.set_title("EfficientNetV2-S: Prediction Probability Distribution (n = 380)")
    ax.legend(frameon=True)
    save_fig(fig, g / "08_prediction_probability_distribution.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.34", "File": "03_EfficientNetV2S/Graphs/08_prediction_probability_distribution.png", "Title": "EfficientNetV2-S: Prediction Probability Distribution", "Status": "GENERATED"})

    # 9. Per-Category Classification Performance
    cats = list(fe["test_per_category"].keys())
    cat_labels = [c.replace("_", " ").title() for c in cats]
    cat_acc = [fe["test_per_category"][c]["accuracy"] * 100 for c in cats]
    cat_bacc = [fe["test_per_category"][c]["balanced_accuracy"] * 100 for c in cats]
    x = np.arange(len(cats))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.4, 5.0))
    b1 = ax.bar(x - w / 2, cat_acc, w, label="Accuracy (%)", color=PALETTE["navy"])
    b2 = ax.bar(x + w / 2, cat_bacc, w, label="Balanced Accuracy (%)", color=PALETTE["amber"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(cat_labels, rotation=24, ha="right")
    ax.set_ylabel("Score (%)")
    ax.set_ylim(0, 109)
    ax.set_title("EfficientNetV2-S: Per-Document-Category Classification Performance (n = 380)")
    ax.legend(frameon=True, loc="lower right")
    save_fig(fig, g / "09_per_category_performance.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.35", "File": "03_EfficientNetV2S/Graphs/09_per_category_performance.png", "Title": "EfficientNetV2-S: Per-Document-Category Performance", "Status": "GENERATED"})

    # 10. Authentic and Manipulated Class Distribution
    ct = pd.crosstab(manifest["split"], manifest["label"])
    splits = ["train", "val", "test"]
    split_lbls = ["Train (n = 758)", "Validation (n = 184)", "Locked Test (n = 380)"]
    auth_c = [int(ct.loc[s, 0]) for s in splits]
    manip_c = [int(ct.loc[s, 1]) for s in splits]
    xs = np.arange(len(splits))
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.bar(xs - 0.18, auth_c, 0.34, label="Authentic", color=PALETTE["teal"])
    ax.bar(xs + 0.18, manip_c, 0.34, label="Manipulated", color=PALETTE["crimson"])
    for xi, (a, m) in enumerate(zip(auth_c, manip_c)):
        ax.text(xi - 0.18, a + 6, str(a), ha="center", va="bottom", fontsize=9)
        ax.text(xi + 0.18, m + 6, str(m), ha="center", va="bottom", fontsize=9)
    ax.set_xticks(xs)
    ax.set_xticklabels(split_lbls)
    ax.set_ylabel("Number of Images")
    ax.set_ylim(0, max(auth_c + manip_c) + 55)
    ax.set_title("EfficientNetV2-S: Authentic vs. Manipulated Class Distribution (Total = 1,322)")
    ax.legend(frameon=True)
    save_fig(fig, g / "10_class_distribution.png")
    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "Fig 4.36", "File": "03_EfficientNetV2S/Graphs/10_class_distribution.png", "Title": "EfficientNetV2-S: Authentic vs. Manipulated Class Distribution", "Status": "GENERATED"})

    fig_inventory.append({"Model": "EfficientNetV2-S", "Figure_ID": "N/A", "File": "NOT EVALUATED", "Title": "EfficientNetV2-S: Grad-CAM Visualizations (no standalone artifact saved)", "Status": "NOT EVALUATED"})

    # Dataset_Statistics.csv
    ds_rows = [
        {"Split": "Train", "Authentic": auth_c[0], "Manipulated": manip_c[0], "Total": auth_c[0] + manip_c[0]},
        {"Split": "Validation (Full)", "Authentic": auth_c[1], "Manipulated": manip_c[1], "Total": auth_c[1] + manip_c[1]},
        {"Split": "Validation (Conservative Calib)", "Authentic": 82, "Manipulated": 76, "Total": 158},
        {"Split": "Locked Test (Conservative)", "Authentic": 109, "Manipulated": 153, "Total": 262},
        {"Split": "Locked Test (Full)", "Authentic": auth_c[2], "Manipulated": manip_c[2], "Total": auth_c[2] + manip_c[2]},
    ]
    pd.DataFrame(ds_rows).to_csv(d / "Dataset_Statistics.csv", index=False)

    # Evaluation_Metrics.csv
    rows = []
    for sub_key, sub_name in [
        ("val_conservative_158_calibrated", "Validation Conservative (n=158)"),
        ("conservative_test_262", "Conservative Locked Test (n=262)"),
        ("full_locked_test_380", "Full Locked Test (n=380)"),
        ("government_ids_test", "Government IDs Test (n=176)"),
        ("supporting_documents_test", "Supporting Documents Test (n=204)"),
    ]:
        obj = fe[sub_key] if sub_key in fe else fe["test_subgroups"][sub_key]
        for mk in ["accuracy", "balanced_accuracy", "precision", "recall", "f1", "macro_f1", "sensitivity", "specificity", "roc_auc", "pr_auc", "fpr", "fnr", "ece"]:
            rows.append({"Subset": sub_name, "Metric": mk, "Value": f"{obj[mk]:.4f}"})
    for cat, obj in fe["test_per_category"].items():
        rows.append({"Subset": f"Per-Category ({cat}, n={obj['n']})", "Metric": "accuracy", "Value": f"{obj['accuracy']:.4f}"})
        rows.append({"Subset": f"Per-Category ({cat}, n={obj['n']})", "Metric": "balanced_accuracy", "Value": f"{obj['balanced_accuracy']:.4f}"})
        rows.append({"Subset": f"Per-Category ({cat}, n={obj['n']})", "Metric": "sensitivity", "Value": f"{obj['sensitivity']:.4f}"})
        rows.append({"Subset": f"Per-Category ({cat}, n={obj['n']})", "Metric": "specificity", "Value": f"{obj['specificity']:.4f}"})
    pd.DataFrame(rows).to_csv(d / "Evaluation_Metrics.csv", index=False)

    nb = make_notebook("EfficientNetV2-S — Document Manipulation Classification Evaluation", [
        ("Load Saved Metrics and Dataset Statistics", """
import pandas as pd
display(pd.read_csv('Dataset_Statistics.csv'))
display(pd.read_csv('Evaluation_Metrics.csv'))
"""),
    ])
    (d / "Evaluation_Notebook.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")


def write_markdown_docs(fig_inventory: List[dict]) -> None:
    # --- 01_ResNet50 ---
    r = OUT_DIR / "01_ResNet50"
    (r / "Performance_Table.md").write_text("""# ResNet-50 — Document Classification Performance Summary

## Overall Performance Across Splits

| Split | Samples (n) | Accuracy | Balanced Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Macro ROC-AUC | Loss |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Training (Epoch 10) | 838 | 99.64% | — | — | — | — | — | — | 0.4988 |
| Validation | 211 | 93.36% | 90.87% | 91.40% | 90.87% | 90.73% | — | 0.9929 | 0.6768 |
| Locked Test (Full) | 205 | 96.59% | 94.83% | 96.11% | 94.83% | 95.38% | 96.55% | 0.9991 | 0.5930 |
| Locked Test (Conservative) | 161 | 96.27% | 95.10% | 96.87% | 95.10% | 95.81% | — | — | — |

- **Train–Validation Generalization Gap:** 6.28 percentage points (99.64% vs. 93.36%).
- **Train–Test Generalization Gap:** 3.05 percentage points (99.64% vs. 96.59%).
- **Inference Latency:** NOT EVALUATED.

## Per-Class Locked Test Performance (n = 205)

| Document Class | Support | Precision | Recall | F1-Score |
| :--- | :---: | :---: | :---: | :---: |
| Government ID | 75 | 98.67% | 98.67% | 98.67% |
| Certificate of Indigency | 33 | 100.00% | 93.94% | 96.88% |
| Electricity Bill | 20 | 94.44% | 85.00% | 89.47% |
| Water Bill | 48 | 94.12% | 100.00% | 96.97% |
| Medical Certificate | 29 | 93.33% | 96.55% | 94.92% |
| **Macro Average** | **205** | **96.11%** | **94.83%** | **95.38%** |
| **Weighted Average** | **205** | **96.65%** | **96.59%** | **96.55%** |
""", encoding="utf-8")

    (r / "Figure_Captions.md").write_text("""# ResNet-50 — Figure Captions

- **Figure 4.1 (`01_training_validation_accuracy.png`):** Training and validation accuracy trajectories of ResNet-50 across 10 regularized training epochs on the five-class document classification dataset.
- **Figure 4.2 (`02_training_validation_loss.png`):** Label-smoothed cross-entropy training and validation loss curves of ResNet-50 across 10 epochs.
- **Figure 4.3 (`03_confusion_matrix.png`):** Locked test-set confusion matrix of ResNet-50 (n = 205) across five OFPHIL document classes.
- **Figure 4.4 (`04_normalized_confusion_matrix.png`):** Row-normalized locked test-set confusion matrix of ResNet-50 (n = 205) illustrating per-class recall and error distribution.
- **Figure 4.5 (`05_per_class_metrics.png`):** Per-class precision, recall, and F1-score of ResNet-50 evaluated on the locked test set (n = 205).
- **Figure 4.6 (`06_dataset_class_distribution.png`):** Distribution of the 1,254 document images across training (838), validation (211), and locked test (205) splits.
- **Unavailable Figures (NOT EVALUATED):** ROC Curve, Precision-Recall Curve, and Calibration Curve were not generated because per-sample test probabilities were not persisted in the saved evaluation artifact (scalar Macro ROC-AUC = 0.9991 is reported).
""", encoding="utf-8")

    (r / "Interpretation_and_Analysis.md").write_text("""# ResNet-50 — Interpretation and Performance Analysis

## Overall Performance Analysis
ResNet-50 serves as Stage 1 of the OFPHIL document screening pipeline, routing each uploaded document into one of five operational categories: Government ID, Certificate of Indigency, Electricity Bill, Water Bill, and Medical Certificate. Trained for 10 regularized epochs on 838 leakage-free images and evaluated on 211 validation images and 205 locked test images, the model achieved **96.59% test accuracy**, **94.83% balanced accuracy**, **95.38% macro F1-score**, and **0.9991 macro ROC-AUC**. On the conservative test subset (n = 161), accuracy remained consistent at **96.27%** (macro F1 = 95.81%), confirming stable generalization across unseen documents.

## Figure-by-Figure Interpretation

### Figure 4.1 & 4.2 — Training and Validation Accuracy and Loss
Training accuracy rose rapidly from 63.60% in Epoch 1 to 99.64% in Epoch 10, while validation accuracy improved steadily from 77.25% to 93.36% (best checkpoint at Epoch 10). Training loss declined smoothly from 1.3078 to 0.4988, and validation loss decreased from 0.9692 to 0.6768 without late-epoch divergence. The 6.28 percentage-point train-to-validation gap (and 3.05-point train-to-test gap) reflects controlled regularization rather than severe overfitting.

### Figure 4.3, 4.4 & 4.5 — Confusion Matrix and Per-Class Performance
Out of 205 locked test documents, 198 were classified correctly and only 7 were misclassified:
- **Government ID (n = 75):** 98.67% precision and recall (74/75 correct; 1 misclassified as Electricity Bill).
- **Water Bill (n = 48):** 100.00% recall and 94.12% precision (48/48 correct).
- **Certificate of Indigency (n = 33):** 100.00% precision and 93.94% recall (31/33 correct; 2 misclassified as Medical Certificate, likely due to shared formal letter/header layouts).
- **Medical Certificate (n = 29):** 93.33% precision and 96.55% recall (28/29 correct; 1 misclassified as Water Bill).
- **Electricity Bill (n = 20):** Lowest recall at 85.00% (17/20 correct; 2 misclassified as Water Bill due to similar tabular utility-bill layouts, and 1 as Government ID).

### Figure 4.6 — Dataset Class Distribution
The dataset exhibits moderate class imbalance, with Government ID representing the largest class (504 total images) and Electricity Bill the smallest in the locked test split (20 images). Despite this imbalance, macro F1 (95.38%) and balanced accuracy (94.83%) remain high, demonstrating that class-weighted/regularized training preserved minority-class discrimination.

## Strengths, Limitations, and System Relevance
- **Strengths:** Near-perfect routing accuracy for Government IDs and Water Bills; strong macro ROC-AUC (0.9991) indicating well-separated class probabilities.
- **Limitations:** Minor visual confusion between utility bills (Electricity vs. Water) and formal certificates (Indigency vs. Medical); inference latency and per-sample calibration curves were not logged in the saved evaluation run.
- **Relevance to OFPHIL:** Reliable Stage 1 routing ensures that downstream OCR parsing, element localization, and manipulation screening apply the correct document-type rules before caseworker review.
""", encoding="utf-8")

    # --- 02_YOLO11s ---
    y = OUT_DIR / "02_YOLO11s"
    (y / "Performance_Table.md").write_text("""# YOLO11s — Element Localization Performance Summary

> **Deployment Status Notice:** The currently deployed backend checkpoint is the provisional 960-pixel YOLO11s checkpoint (validation mAP@50 = 0.8246, mAP@50–95 = 0.4874). The 1280-pixel Google Colab checkpoint reported below was trained and evaluated on the identical leakage-free dataset (689 images, 1,811 instances) and is documented here as the complete Chapter 4 evaluation candidate; it is **not** claimed to be deployed in production until formally promoted.

## Overall Detection Performance

| Checkpoint Context | Split | Images | Instances | Precision | Recall | Peak F1 | mAP@50 | mAP@50–95 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Colab Candidate (1280px) | Validation (Best Ep. 32) | 113 | 319 | 84.28% | 78.38% | 0.81 (conf=0.536) | 82.80% | 48.51% |
| Colab Candidate (1280px) | Locked Test | 104 | 276 | — | — | 0.73 (conf=0.481) | 72.90% | NOT EVALUATED |
| Deployed Backend (960px, Provisional) | Validation | 113 | 319 | 83.51% | 78.09% | — | 82.46% | 48.74% |

- **Inference Latency:** NOT EVALUATED.

## Per-Class Detection Performance (AP@50, Colab Candidate)

| Element Class | Val Instances | Val AP@50 | Test Instances | Locked Test AP@50 |
| :--- | :---: | :---: | :---: | :---: |
| `SIGNATURE` | 142 | 77.50% | 117 | 84.70% |
| `SEAL_OR_STAMP` | 73 | 83.00% | 62 | 52.30% |
| `LOGO` | 104 | 87.80% | 97 | 81.80% |
| **All Classes (mAP@50)** | **319** | **82.80%** | **276** | **72.90%** |
""", encoding="utf-8")

    (y / "Figure_Captions.md").write_text("""# YOLO11s — Figure Captions

- **Figure 4.7 (`01_box_loss.png`):** Training and validation bounding-box regression loss of YOLO11s across 47 epochs.
- **Figure 4.8 (`02_classification_loss.png`):** Training and validation classification loss of YOLO11s across 47 epochs.
- **Figure 4.9 (`03_dfl_loss.png`):** Training and validation Distribution Focal Loss (DFL) of YOLO11s across 47 epochs.
- **Figure 4.10 (`04_precision_learning_curve.png`):** Validation precision learning curve of YOLO11s across 47 epochs.
- **Figure 4.11 (`05_recall_learning_curve.png`):** Validation recall learning curve of YOLO11s across 47 epochs.
- **Figure 4.12 (`06_map50_learning_curve.png`):** Validation mAP@50 learning curve of YOLO11s across 47 epochs.
- **Figure 4.13 (`07_map50_95_learning_curve.png`):** Validation mAP@50–95 learning curve of YOLO11s across 47 epochs (peak 0.4851 at Epoch 32).
- **Figure 4.14 (`08_per_class_detection_performance.png`):** Per-class AP@50 comparison between validation (n = 113 images) and locked test (n = 104 images) sets for SIGNATURE, SEAL_OR_STAMP, and LOGO.
- **Figure 4.15 (`09_dataset_instance_distribution.png`):** Distribution of 1,811 annotated object instances across training, validation, and locked test splits.
- **Figure 4.16 (`10_f1_confidence_curve_test.png`):** Locked test F1-confidence curve of YOLO11s (peak F1 = 0.73 at confidence 0.481).
- **Figure 4.17 (`11_precision_confidence_curve_test.png`):** Locked test precision-confidence curve of YOLO11s.
- **Figure 4.18 (`12_recall_confidence_curve_test.png`):** Locked test recall-confidence curve of YOLO11s.
- **Figure 4.19 (`13_precision_recall_curve_test.png`):** Locked test precision-recall curve of YOLO11s (overall mAP@50 = 0.729).
- **Figure 4.20 (`14_confusion_matrix_test.png`):** Locked test confusion matrix of YOLO11s across SIGNATURE, SEAL_OR_STAMP, LOGO, and background.
- **Figure 4.21 (`15_normalized_confusion_matrix_test.png`):** Normalized locked test confusion matrix of YOLO11s.
- **Figure 4.22 (`16_precision_recall_curve_val.png`):** Validation precision-recall curve of YOLO11s (overall mAP@50 = 0.828).
- **Figure 4.23 (`17_normalized_confusion_matrix_val.png`):** Normalized validation confusion matrix of YOLO11s.
- **Figure 4.24a–b (`18_test_ground_truth_boxes_batch0.jpg`, `19_test_predicted_boxes_batch0.jpg`):** Representative ground-truth versus predicted bounding boxes on locked test documents.
- **Figure 4.25 (`20_seal_stamp_confidence_recall_analysis.png`):** Seal and stamp recall across confidence thresholds (0.05–0.50), separated by ink stamps and dry/embossed seals.
- **Figure 4.26 (`21_representative_missed_seal_detections.jpg`):** Representative missed and misclassified seal/stamp instances on validation documents.
""", encoding="utf-8")

    (y / "Interpretation_and_Analysis.md").write_text("""# YOLO11s — Interpretation and Performance Analysis

## Overall Performance Analysis
YOLO11s performs Stage 3 element localization in the OFPHIL pipeline, detecting three visual authenticity cues: `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO`. Trained on 472 annotated images (1,216 instances) and validated on 113 images (319 instances), the Colab 1280-pixel run converged smoothly over 47 epochs (early stopping after peak validation performance around Epoch 32: **mAP@50 = 82.80%**, **mAP@50–95 = 48.51%**, **peak F1 = 0.81** at confidence 0.536). On the locked test set (104 images, 276 instances), YOLO11s achieved **72.90% mAP@50** and **0.73 peak F1** (at confidence 0.481).

## Per-Class Performance and Generalization
- **`SIGNATURE` (Test AP@50 = 84.70%, Val AP@50 = 77.50%):** Strong generalization to unseen documents, with 110/117 true test signatures localized.
- **`LOGO` (Test AP@50 = 81.80%, Val AP@50 = 87.80%):** Consistent high precision and recall (93/97 true test logos localized), aided by distinctive institutional graphics.
- **`SEAL_OR_STAMP` (Test AP@50 = 52.30%, Val AP@50 = 83.00%):** Exhibits a pronounced 30.7 percentage-point drop from validation to locked test, representing the primary bottleneck of Stage 3.

## Honest Discussion of Seal/Stamp Detection Limitations
The seal/stamp diagnostic investigation identified three structural causes behind the lower locked-test performance on `SEAL_OR_STAMP`:
1. **Severe Class Under-Representation:** `SEAL_OR_STAMP` has only 260 training instances (21.4% of all training boxes), nearly half the count of `SIGNATURE` (504) and `LOGO` (452).
2. **Inter-Class Visual Ambiguity:** On the locked test confusion matrix (62 true seals/stamps), 10 instances (16.1%) were misclassified as `LOGO` and 2 as `SIGNATURE`, because circular barangay/municipal ink stamps closely resemble institutional logos.
3. **Low-Contrast and Embossed Impressions:** Faded ink stamps, overlapping text, and dry/embossed seals produce weak edges that are frequently missed (9/62 missed as background) or suppressed at standard confidence thresholds.

## Relevance to OFPHIL
Because `SIGNATURE` and `LOGO` localization remain reliable (>81% AP@50 on locked test), YOLO11s effectively supports automated element verification. However, due to the `SEAL_OR_STAMP` limitation, missing seal detections must be treated as advisory flags for human caseworker inspection rather than automatic document rejection.
""", encoding="utf-8")

    # --- 03_EfficientNetV2S ---
    e = OUT_DIR / "03_EfficientNetV2S"
    (e / "Performance_Table.md").write_text("""# EfficientNetV2-S — Document Manipulation Classification Performance Summary

**Validated Calibration Parameters (Validation-Only):** Temperature `T = 1.35`, Probability Threshold `thr = 0.28` (calibrated strictly on the 158-image conservative validation set).

## Overall Performance Across Evaluation Subsets

| Evaluation Subset | n | Accuracy | Balanced Acc | Precision | Recall (Sens.) | Specificity | F1-Score | Macro F1 | ROC-AUC | PR-AUC | FPR | FNR | ECE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Validation (Conservative) | 158 | 98.73% | 98.68% | 100.00% | 97.37% | 100.00% | 98.67% | 98.73% | 0.9973 | 0.9973 | 0.00% | 2.63% | 0.0370 |
| Locked Test (Conservative) | 262 | 96.95% | 96.99% | 98.01% | 96.73% | 97.25% | 97.37% | 96.87% | 0.9963 | 0.9974 | 2.75% | 3.27% | 0.0281 |
| Locked Test (Full) | 380 | 97.11% | 96.90% | 97.42% | 97.84% | 95.95% | 97.63% | 96.95% | 0.9963 | 0.9977 | 4.05% | 2.16% | 0.0162 |
| Government IDs (Test) | 176 | 96.59% | 93.18% | 95.65% | 100.00% | 86.36% | 97.78% | 95.23% | 1.0000 | 1.0000 | 13.64% | 0.00% | 0.0255 |
| Supporting Docs (Test) | 204 | 97.55% | 97.50% | 100.00% | 95.00% | 100.00% | 97.44% | 97.54% | 0.9987 | 0.9987 | 0.00% | 5.00% | 0.0429 |

## Per-Document-Category Locked Test Performance (n = 380)

| Document Category | n | Accuracy | Balanced Acc | Sensitivity | Specificity | FPR | FNR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Certificate of Indigency | 52 | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| Water Bill | 52 | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| Photocopy (Authentic Only) | 24 | 100.00% | 100.00% | — | 100.00% | 0.00% | — |
| License | 58 | 98.28% | 96.43% | 100.00% | 92.86% | 7.14% | 0.00% |
| Medical Certificate | 40 | 97.50% | 97.50% | 95.00% | 100.00% | 0.00% | 5.00% |
| Passport | 73 | 97.26% | 90.00% | 100.00% | 80.00% | 20.00% | 0.00% |
| PhilID | 34 | 94.12% | 92.86% | 100.00% | 85.71% | 14.29% | 0.00% |
| UMID | 11 | 90.91% | 91.67% | 100.00% | 83.33% | 16.67% | 0.00% |
| Electricity Bill | 36 | 88.89% | 87.50% | 75.00% | 100.00% | 0.00% | 25.00% |
""", encoding="utf-8")

    (e / "Figure_Captions.md").write_text("""# EfficientNetV2-S — Figure Captions

- **Figure 4.27 (`01_training_validation_accuracy.png`):** Training and validation accuracy of EfficientNetV2-S across selected training epochs.
- **Figure 4.28 (`02_training_validation_loss.png`):** Binary cross-entropy training and validation loss of EfficientNetV2-S.
- **Figure 4.29 (`03_confusion_matrix.png`):** Locked test confusion matrix of EfficientNetV2-S (n = 380) using validated temperature T = 1.35 and threshold 0.28 (TN = 142, FP = 6, FN = 5, TP = 227).
- **Figure 4.30 (`04_normalized_confusion_matrix.png`):** Row-normalized locked test confusion matrix of EfficientNetV2-S (n = 380).
- **Figure 4.31 (`05_roc_curve.png`):** Receiver Operating Characteristic (ROC) curve of EfficientNetV2-S on the locked test set (ROC-AUC = 0.9963).
- **Figure 4.32 (`06_precision_recall_curve.png`):** Precision-Recall curve of EfficientNetV2-S on the locked test set (PR-AUC = 0.9977).
- **Figure 4.33 (`07_calibration_curve.png`):** Reliability (calibration) curve of EfficientNetV2-S after temperature scaling (T = 1.35, ECE = 0.0162).
- **Figure 4.34 (`08_prediction_probability_distribution.png`):** Distribution of calibrated manipulation probabilities for authentic and manipulated test documents relative to the 0.28 operating threshold.
- **Figure 4.35 (`09_per_category_performance.png`):** Per-document-category accuracy and balanced accuracy of EfficientNetV2-S on the locked test set (n = 380).
- **Figure 4.36 (`10_class_distribution.png`):** Authentic and manipulated class distribution across training (758), validation (184), and locked test (380) splits.
- **Unavailable Figures (NOT EVALUATED):** Standalone Grad-CAM visualization artifacts were not persisted in the frozen evaluation directory.
""", encoding="utf-8")

    (e / "Interpretation_and_Analysis.md").write_text("""# EfficientNetV2-S — Interpretation and Performance Analysis

## Overall Performance Analysis
EfficientNetV2-S serves as Stage 4 of the OFPHIL pipeline, performing binary classification between authentic and manipulated documents. Using validation-calibrated temperature scaling (`T = 1.35`) and an operating probability threshold of `0.28`, the model achieved **97.11% accuracy**, **96.90% balanced accuracy**, **97.84% sensitivity**, **95.95% specificity**, **0.9963 ROC-AUC**, **0.9977 PR-AUC**, and a low Expected Calibration Error (**ECE = 0.0162**) on the full locked test set (n = 380: TN = 142, FP = 6, FN = 5, TP = 227). On the conservative locked test subset (n = 262), performance remained closely aligned (**96.95% accuracy**, **96.99% balanced accuracy**, **ECE = 0.0281**).

## Subgroup and Per-Category Observations
- **Supporting Documents (n = 204):** 97.55% accuracy, **100.00% specificity** (0 false positives), and 95.00% sensitivity (5 false negatives, of which 4 occurred in Electricity Bills and 1 in Medical Certificates).
- **Government IDs (n = 176):** 96.59% accuracy and **100.00% sensitivity** (0 missed manipulations), but **86.36% specificity** (**13.64% FPR**, 6/44 authentic IDs flagged across Passport, PhilID, License, and UMID).

## Documented Acquisition-Domain Limitations and Operational Policy
A critical methodological limitation must be stated explicitly: in the curated research dataset, authentic samples are predominantly physical camera-captured or photocopied documents, whereas manipulated samples are digitally edited documents. Although direct raw-to-JPEG Q95 standardization and random resized cropping mitigated framing shortcuts, residual acquisition-domain differences remain possible. Consequently, EfficientNetV2-S is **not** validated for unrestricted real-world forensic forgery detection. Within OFPHIL, its probability output provides **supplementary manipulation screening evidence** to prioritize human caseworker verification and must **never** be used as definitive proof of forgery or for automated patient disqualification.
""", encoding="utf-8")

    # --- ROOT MASTER FILES ---
    (OUT_DIR / "MASTER_MODEL_RESULTS.md").write_text("""# OFPHIL — Master Final Model Evaluation Results (Chapter 4)

| Stage | Model | Task | Primary Split (n) | Headline Metrics | Status |
| :---: | :--- | :--- | :--- | :--- | :--- |
| Stage 1 | **ResNet-50** | Document Classification (5 classes) | Locked Test (205) | Acc = **96.59%**, Bal Acc = **94.83%**, Macro F1 = **95.38%**, ROC-AUC = **0.9991** | Approved Final |
| Stage 3 | **YOLO11s** | Element Localization (3 classes) | Val (113) / Locked Test (104) | Val mAP@50 = **82.80%** (mAP@50–95 = **48.51%**); Test mAP@50 = **72.90%**, Peak F1 = **0.73** | Colab Candidate (960px Deployed Provisionally) |
| Stage 4 | **EfficientNetV2-S** | Manipulation Classification (Binary) | Locked Test (380) | Acc = **97.11%**, Bal Acc = **96.90%**, Sens = **97.84%**, Spec = **95.95%**, ROC-AUC = **0.9963**, ECE = **0.0162** | Approved & Frozen (T=1.35, thr=0.28) |
""", encoding="utf-8")

    (OUT_DIR / "CHAPTER4_RESULTS_AND_DISCUSSION.md").write_text("""# Chapter 4: Results and Discussion (OFPHIL Pipeline 1 Visual Models)

## 4.1 Overview of Evaluated Models
This chapter presents the final, verified evaluation results of the three core computer-vision models in Pipeline 1 of the OFPHIL document screening system: (1) **ResNet-50** for five-class document classification, (2) **YOLO11s** for structural element localization (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`), and (3) **EfficientNetV2-S** for binary document manipulation screening. All metrics were verified directly against saved evaluation artifacts on leakage-free train/validation/test splits.

## 4.2 ResNet-50 Document Classification
ResNet-50 achieved 93.36% validation accuracy (n = 211) and 96.59% locked test accuracy (n = 205; macro F1 = 95.38%, balanced accuracy = 94.83%, macro ROC-AUC = 0.9991). Per-class performance exceeded 94% F1 on Government ID (98.67%), Water Bill (96.97%), Certificate of Indigency (96.88%), and Medical Certificate (94.92%), while Electricity Bill showed the lowest recall (85.00%) due to visual similarity with Water Bills. Detailed figures and tables are provided in `01_ResNet50/`.

## 4.3 YOLO11s Element Localization
Trained on 472 images (1,216 object instances) and evaluated on 113 validation images (319 instances) and 104 locked test images (276 instances), YOLO11s achieved 82.80% validation mAP@50 (48.51% mAP@50–95, peak F1 = 0.81) and 72.90% locked test mAP@50 (peak F1 = 0.73). Strong test localization was observed for `SIGNATURE` (84.70% AP@50) and `LOGO` (81.80% AP@50), whereas `SEAL_OR_STAMP` dropped to 52.30% AP@50 due to class under-representation, logo confusion, and faint/embossed impressions. Detailed figures and tables are provided in `02_YOLO11s/`.

## 4.4 EfficientNetV2-S Document Manipulation Classification
Evaluated with validation-calibrated temperature scaling (`T = 1.35`) and probability threshold `0.28`, EfficientNetV2-S achieved 97.11% accuracy, 96.90% balanced accuracy, 97.84% sensitivity, 95.95% specificity, 0.9963 ROC-AUC, 0.9977 PR-AUC, and 0.0162 ECE on the full locked test set (n = 380). Supporting documents achieved 100.00% specificity and 95.00% sensitivity, while Government IDs achieved 100.00% sensitivity with 86.36% specificity (13.64% FPR). Because authentic and manipulated samples differ in acquisition modality, outputs are restricted to supplementary screening evidence for caseworker review. Detailed figures and tables are provided in `03_EfficientNetV2S/`.
""", encoding="utf-8")

    (OUT_DIR / "RESEARCH_LIMITATIONS.md").write_text("""# Research Limitations

1. **ResNet-50 (Document Classification):** Moderate class imbalance (smallest test class: Electricity Bill, n = 20) and minor layout confusion between utility bills. Per-sample test probabilities and inference latency were not logged in the saved evaluation artifact (`NOT EVALUATED`).
2. **YOLO11s (Element Localization):** `SEAL_OR_STAMP` exhibits a 30.7 percentage-point drop between validation (83.00% AP@50) and locked test (52.30% AP@50) due to under-representation (260 train instances), visual overlap with circular logos, and low-contrast ink/embossed impressions. Locked-test mAP@50–95 and inference latency were not persisted in the Colab export (`NOT EVALUATED`). The 1280px Colab checkpoint is not yet promoted to production (960px remains provisionally deployed).
3. **EfficientNetV2-S (Document Manipulation Classification):** Authentic samples are predominantly physical camera/photocopied documents while manipulated samples are digitally edited, introducing potential acquisition-domain bias. Government IDs exhibit a 13.64% false positive rate (6/44 authentic IDs flagged). Therefore, predictions provide supplementary screening evidence only and never definitive proof of forgery or grounds for automatic patient disqualification.
""", encoding="utf-8")

    (OUT_DIR / "SOURCE_ARTIFACT_REFERENCES.md").write_text("""# Source Artifact References (Internal Reproducibility Only)

- **ResNet-50:**
  - Checkpoint: `models/pipeline_1/stage_01_document_classification/resnet50/final_v7_reg_10ep/best_model.pt`
  - Evaluation JSON: `reports/pipeline_1/resnet50_reg_10ep/evaluation_results.json`
  - Training CSV: `reports/pipeline_1/resnet50_reg_10ep/training_metrics.csv`
  - Manifest: `data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv`
- **YOLO11s:**
  - Colab Candidate Checkpoint (1280px, not yet deployed): `colab_exports/yolo11s_v3_1280/yolo11s_v3_1280_run/weights/best.pt`
  - Colab Logs & Curves: `colab_exports/yolo11s_v3_1280/yolo11s_v3_1280_run/results.csv`, `colab_exports/yolo11s_v3_1280/locked_test_eval/`
  - Deployed Provisional Checkpoint (960px): `models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt`
  - Seal Investigation: `reports/pipeline_1/yolo11s_v3_seal_investigation/seal_investigation_summary.json`
  - Dataset Root: `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/`
- **EfficientNetV2-S:**
  - Frozen Checkpoint: `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt`
  - Evaluation JSON: `reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/final_evaluation/final_evaluation_metrics.json`
  - Freeze Certificate: `reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/final_evaluation/OFFICIAL_STAGE4A_FREEZE_CERTIFICATE.md`
  - Training CSV: `reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/training_metrics.csv`
  - Raw Predictions (used locally for plotting, excluded from ZIP to prevent file-path/PII exposure): `reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/final_evaluation/raw_predictions_test_380.csv`
""", encoding="utf-8")

    pd.DataFrame(fig_inventory).to_csv(OUT_DIR / "COMPLETE_FIGURE_INVENTORY.csv", index=False)


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    fig_inventory: List[dict] = []
    build_resnet50(fig_inventory)
    build_yolo11s(fig_inventory)
    build_efficientnetv2s(fig_inventory)
    write_markdown_docs(fig_inventory)

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(OUT_DIR))

    graphs = [f for f in fig_inventory if f["Status"] != "NOT EVALUATED"]
    missing = [f for f in fig_inventory if f["Status"] == "NOT EVALUATED"]
    print(f"ZIP_PATH={ZIP_PATH}")
    print(f"ZIP_SIZE_MB={ZIP_PATH.stat().st_size / (1024 * 1024):.2f}")
    print(f"TOTAL_GRAPHS={len(graphs)}")
    print(f"NOT_EVALUATED_GRAPHS={len(missing)}")
    for m in missing:
        print(f"  MISSING: {m['Model']} - {m['Title']}")


if __name__ == "__main__":
    main()
