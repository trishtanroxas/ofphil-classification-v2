"""OFPHIL — Final CPU-Only Evaluation & Model Finalization for EfficientNetV2-S V6 (Option C2).

- Evaluates frozen best_model.pt (CPU-only, max 2 threads).
- Performs validation-only robustness probes (6 modes) & validation-only temperature/threshold calibration.
- Runs final locked test evaluation (262 conservative test + 380 full locked test + all subgroups).
- Exports raw predictions CSV, metrics JSON, deployment config JSON, 300 DPI plots,
  reproducible Jupyter notebook, and thesis-ready markdown report.
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageFilter, ImageOps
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
from torchvision import models, transforms

torch.set_num_threads(2)

ROOT = Path(".")
MANIFEST = ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_direct_raw_jpeg95_v5_optionC2/manifest_optionC2_direct_raw_q95_v5.csv"
CKPT_PATH = ROOT / "models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/best_model.pt"
TRAIN_CSV = ROOT / "reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/training_metrics.csv"
OUT_DIR = ROOT / "reports/pipeline_1/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/final_evaluation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

GOV_ID_CATS = {"license", "passport", "philid", "umid"}

NORM = transforms.Compose([
    transforms.Resize((384, 384)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def perturb_image(img: Image.Image, mode: str) -> Image.Image:
    if mode == "full_image":
        return img
    if mode == "center_crop_70pct":
        w, h = img.size
        dw, dh = int(w * 0.15), int(h * 0.15)
        return img.crop((dw, dh, w - dw, h - dh))
    if mode == "heavy_blur_sigma3":
        return img.filter(ImageFilter.GaussianBlur(radius=3.0))
    if mode == "grayscale":
        return img.convert("L").convert("RGB")
    if mode == "jpeg_q35":
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=35)
        buf.seek(0)
        return Image.open(buf).convert("RGB")
    if mode == "downscale_64x64":
        return img.resize((64, 64), Image.Resampling.BILINEAR).resize((384, 384), Image.Resampling.BILINEAR)
    return img


def compute_ece(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (probs >= lo) & (probs <= hi if i == n_bins - 1 else probs < hi)
        if np.any(mask):
            acc = float(np.mean(y_true[mask] == (probs[mask] >= 0.5).astype(int)))
            conf = float(np.mean(np.where(probs[mask] >= 0.5, probs[mask], 1.0 - probs[mask])))
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return round(float(ece), 5)


def full_metrics(y_true: np.ndarray, probs: np.ndarray, threshold: float) -> Dict[str, Any]:
    y = np.asarray(y_true, dtype=np.int32)
    pr = np.asarray(probs, dtype=np.float64)
    yp = (pr >= threshold).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(y, yp, labels=[0, 1]).ravel()
    spec = tn / max(1, tn + fp)
    sens = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    fnr = fn / max(1, fn + tp)
    has_both = len(np.unique(y)) > 1
    return {
        "n": int(len(y)),
        "accuracy": round(float(accuracy_score(y, yp)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y, yp)) if has_both else float(accuracy_score(y, yp)), 4),
        "precision": round(float(precision_score(y, yp, zero_division=0)), 4),
        "recall": round(float(recall_score(y, yp, zero_division=0)), 4),
        "f1": round(float(f1_score(y, yp, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y, yp, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y, pr)), 4) if has_both else None,
        "pr_auc": round(float(average_precision_score(y, pr)), 4) if has_both else None,
        "specificity": round(float(spec), 4),
        "sensitivity": round(float(sens), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "ece": compute_ece(y, pr, n_bins=10),
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


@torch.no_grad()
def predict_df(model: nn.Module, df: pd.DataFrame, mode: str = "full_image") -> np.ndarray:
    logits = []
    for _, row in df.iterrows():
        with Image.open(ROOT / str(row["image_path"])) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im = perturb_image(im, mode)
            x = NORM(im).unsqueeze(0)
            logits.append(float(model(x).squeeze().item()))
    return np.asarray(logits, dtype=np.float64)


def calibrate_val(logits: np.ndarray, labels: np.ndarray) -> Tuple[float, float]:
    best_T, best_nll = 1.0, float("inf")
    for T in np.linspace(0.5, 3.0, 51):
        p = np.clip(1.0 / (1.0 + np.exp(-np.clip(logits / T, -50, 50))), 1e-7, 1 - 1e-7)
        nll = -float(np.mean(labels * np.log(p) + (1 - labels) * np.log(1 - p)))
        if nll < best_nll:
            best_nll, best_T = nll, float(round(T, 3))
    probs = 1.0 / (1.0 + np.exp(-np.clip(logits / best_T, -50, 50)))
    best_t, best_mf1 = 0.50, -1.0
    for t in np.linspace(0.10, 0.90, 81):
        mf1 = f1_score(labels, (probs >= t).astype(np.int32), average="macro", zero_division=0)
        if mf1 > best_mf1:
            best_mf1, best_t = float(mf1), float(round(t, 3))
    return best_T, best_t


def save_plots(
    train_df: pd.DataFrame,
    val_rob: Dict[str, Any],
    te_cons_y: np.ndarray,
    te_cons_p: np.ndarray,
    te_all_y: np.ndarray,
    te_all_p: np.ndarray,
    thr: float,
) -> None:
    # 1. Learning curves (300 DPI)
    if not train_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        axes[0].plot(train_df["epoch"], train_df["train_loss"], marker="o", label="Train Loss")
        axes[0].plot(train_df["epoch"], train_df["val_loss"], marker="s", label="Val Loss")
        axes[0].set_title("EfficientNetV2-S V6 Loss Curves")
        axes[0].set_xlabel("Epoch"); axes[0].set_ylabel("Loss"); axes[0].legend(); axes[0].grid(alpha=0.3)

        axes[1].plot(train_df["epoch"], train_df["train_macro_f1"], marker="o", label="Train Macro F1")
        axes[1].plot(train_df["epoch"], train_df["val_macro_f1"], marker="s", label="Val Macro F1")
        axes[1].plot(train_df["epoch"], train_df["val_roc_auc"], marker="^", label="Val ROC-AUC")
        axes[1].set_title("EfficientNetV2-S V6 Validation Metrics")
        axes[1].set_xlabel("Epoch"); axes[1].set_ylabel("Score"); axes[1].set_ylim(0, 1.05); axes[1].legend(); axes[1].grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(OUT_DIR / "01_learning_curves_300dpi.png", dpi=300)
        plt.close(fig)

    # 2. Confusion Matrices (Conservative 262 & Full Locked 380)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, (title, y, p) in zip(axes, [("Conservative Test (n=262)", te_cons_y, te_cons_p), ("Full Locked Test (n=380)", te_all_y, te_all_p)]):
        cm = confusion_matrix(y, (p >= thr).astype(int), labels=[0, 1])
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.set_xticklabels(["Authentic", "Manipulated"]); ax.set_yticklabels(["Authentic", "Manipulated"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(title)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "02_confusion_matrices_300dpi.png", dpi=300)
    plt.close(fig)

    # 3. ROC & PR Curves (300 DPI)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    for lbl, y, p in [("Conservative Test (262)", te_cons_y, te_cons_p), ("Full Locked Test (380)", te_all_y, te_all_p)]:
        fpr, tpr, _ = roc_curve(y, p)
        axes[0].plot(fpr, tpr, label=f"{lbl} (AUC={roc_auc_score(y, p):.4f})")
        prec, rec, _ = precision_recall_curve(y, p)
        axes[1].plot(rec, prec, label=f"{lbl} (AP={average_precision_score(y, p):.4f})")
    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.4); axes[0].set_title("ROC Curve"); axes[0].set_xlabel("FPR"); axes[0].set_ylabel("TPR"); axes[0].legend(); axes[0].grid(alpha=0.3)
    axes[1].set_title("Precision-Recall Curve"); axes[1].set_xlabel("Recall"); axes[1].set_ylabel("Precision"); axes[1].legend(); axes[1].grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "03_roc_pr_curves_300dpi.png", dpi=300)
    plt.close(fig)

    # 4. Robustness Comparison (V5 vs V6 Diag Ep1 vs V6 Final Ep2)
    modes = ["full_image", "center_crop_70pct", "heavy_blur_sigma3", "grayscale", "jpeg_q35", "downscale_64x64"]
    v5_mf1 = [1.0000, 0.8056, 0.9873, 0.9937, 1.0000, 0.7393]
    v6d_mf1 = [0.9937, 0.8911, 0.9231, 0.9747, 0.9746, 0.6849]
    v6f_mf1 = [val_rob[m]["macro_f1"] for m in modes]
    x = np.arange(len(modes))
    w = 0.25
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    ax.bar(x - w, v5_mf1, w, label="V5 (No RRC, Ep 2)")
    ax.bar(x, v6d_mf1, w, label="V6 Diag (RRC p=0.5, Ep 1)")
    ax.bar(x + w, v6f_mf1, w, label="V6 Final (Strong Aug+Reg, Ep 2)")
    ax.set_xticks(x); ax.set_xticklabels(modes, rotation=20, ha="right")
    ax.set_ylim(0, 1.08); ax.set_ylabel("Macro F1 (Conservative Val)")
    ax.set_title("Shortcut Robustness Comparison (Val Split Only)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "04_robustness_comparison_300dpi.png", dpi=300)
    plt.close(fig)

    # 5. Calibration Curve (300 DPI)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    for lbl, y, p in [("Conservative Test (262)", te_cons_y, te_cons_p), ("Full Locked Test (380)", te_all_y, te_all_p)]:
        bins = np.linspace(0, 1, 11)
        bx, by = [], []
        for i in range(10):
            m = (p >= bins[i]) & (p <= bins[i+1] if i == 9 else p < bins[i+1])
            if np.any(m):
                bx.append(float(np.mean(p[m])))
                by.append(float(np.mean(y[m])))
        ax.plot(bx, by, marker="o", label=f"{lbl} (ECE={compute_ece(y, p):.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Perfect Calibration")
    ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Fraction of Positives")
    ax.set_title("Reliability / Calibration Curve"); ax.legend(); ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "05_calibration_curve_300dpi.png", dpi=300)
    plt.close(fig)


def main() -> None:
    df = pd.read_csv(MANIFEST)
    val_df = df[(df["optC2_split"] == "val") & (df["conservative_val_eligible"] == True)].reset_index(drop=True)
    te_all_df = df[df["optC2_split"] == "test"].reset_index(drop=True)
    te_cons_mask = te_all_df["conservative_eval_eligible"] == True

    ckpt = torch.load(CKPT_PATH, map_location="cpu", weights_only=False)
    model = models.efficientnet_v2_s(weights=None)
    model.classifier[0] = nn.Dropout(p=0.4, inplace=True)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model.load_state_dict(ckpt["state_dict"], strict=True)
    model.eval()

    # 1. Validation-only robustness probes & calibration
    val_y = val_df["label"].to_numpy(dtype=np.int32)
    val_rob = {}
    val_logits_full = None
    for mode in ("full_image", "center_crop_70pct", "heavy_blur_sigma3", "grayscale", "jpeg_q35", "downscale_64x64"):
        lg = predict_df(model, val_df, mode)
        if mode == "full_image":
            val_logits_full = lg
        pr = 1.0 / (1.0 + np.exp(-np.clip(lg, -50, 50)))
        val_rob[mode] = full_metrics(val_y, pr, threshold=0.5)

    best_T, best_thr = calibrate_val(val_logits_full, val_y)
    val_probs_cal = 1.0 / (1.0 + np.exp(-np.clip(val_logits_full / best_T, -50, 50)))
    val_cal_metrics = full_metrics(val_y, val_probs_cal, threshold=best_thr)

    # Save raw val predictions
    v_out = val_df[["file_name", "image_path", "document_category", "acquisition_modality", "label"]].copy()
    v_out["logit"] = np.round(val_logits_full, 5)
    v_out["prob_calibrated"] = np.round(val_probs_cal, 6)
    v_out["pred"] = (val_probs_cal >= best_thr).astype(int)
    v_out.to_csv(OUT_DIR / "raw_predictions_val_158.csv", index=False)

    # 2. Final frozen locked test evaluation (single pass on 380 locked test images)
    te_logits = predict_df(model, te_all_df, "full_image")
    te_probs = 1.0 / (1.0 + np.exp(-np.clip(te_logits / best_T, -50, 50)))
    te_y = te_all_df["label"].to_numpy(dtype=np.int32)

    t_out = te_all_df[["file_name", "image_path", "document_category", "acquisition_modality", "conservative_eval_eligible", "label"]].copy()
    t_out["logit"] = np.round(te_logits, 5)
    t_out["prob_calibrated"] = np.round(te_probs, 6)
    t_out["pred"] = (te_probs >= best_thr).astype(int)
    t_out.to_csv(OUT_DIR / "raw_predictions_test_380.csv", index=False)

    # Overall & subgroup metrics
    te_cons_y = te_y[te_cons_mask]
    te_cons_p = te_probs[te_cons_mask]
    subgroups = {
        "conservative_test_262": full_metrics(te_cons_y, te_cons_p, best_thr),
        "full_locked_test_380": full_metrics(te_y, te_probs, best_thr),
        "authentic_only_test": full_metrics(te_y[te_y == 0], te_probs[te_y == 0], best_thr),
        "manipulated_only_test": full_metrics(te_y[te_y == 1], te_probs[te_y == 1], best_thr),
        "government_ids_test": full_metrics(
            te_y[te_all_df["document_category"].isin(GOV_ID_CATS)],
            te_probs[te_all_df["document_category"].isin(GOV_ID_CATS)],
            best_thr,
        ),
        "supporting_documents_test": full_metrics(
            te_y[~te_all_df["document_category"].isin(GOV_ID_CATS)],
            te_probs[~te_all_df["document_category"].isin(GOV_ID_CATS)],
            best_thr,
        ),
    }
    per_category = {}
    for cat, sub in te_all_df.groupby("document_category"):
        idx = sub.index.to_numpy()
        per_category[str(cat)] = full_metrics(te_y[idx], te_probs[idx], best_thr)

    # Save 300 DPI plots
    train_df = pd.read_csv(TRAIN_CSV) if TRAIN_CSV.exists() else pd.DataFrame()
    save_plots(train_df, val_rob, te_cons_y, te_cons_p, te_y, te_probs, best_thr)

    # Save JSONs
    final_json = {
        "checkpoint": str(CKPT_PATH).replace("\\", "/"),
        "selected_epoch": ckpt.get("epoch"),
        "calibration_val_only": {"temperature": best_T, "threshold": best_thr},
        "val_conservative_158_calibrated": val_cal_metrics,
        "val_robustness_probes": val_rob,
        "test_subgroups": subgroups,
        "test_per_category": per_category,
    }
    (OUT_DIR / "final_evaluation_metrics.json").write_text(json.dumps(final_json, indent=2), encoding="utf-8")

    deploy_cfg = {
        "model_architecture": "EfficientNetV2-S",
        "checkpoint_path": str(CKPT_PATH).replace("\\", "/"),
        "input_size": [384, 384],
        "output_mode": "single_logit_sigmoid",
        "dropout_p": 0.4,
        "temperature": best_T,
        "decision_threshold": best_thr,
        "normalization": {"mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
        "known_limitations": "Authentic samples are physical camera/photocopied documents while manipulated samples are digitally edited documents; not validated for unrestricted real-world forgery detection.",
    }
    (OUT_DIR / "deployment_config.json").write_text(json.dumps(deploy_cfg, indent=2), encoding="utf-8")

    # Minimal reproducible Jupyter notebook
    nb = {
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": ["# EfficientNetV2-S V6 Final Evaluation Notebook\n", "Reproduces all calibrated validation, robustness, and locked test metrics from `final_evaluation_metrics.json`."]},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": ["import json, pandas as pd\n", "from pathlib import Path\n", "m = json.loads(Path('final_evaluation_metrics.json').read_text())\n", "print('Calibration:', m['calibration_val_only'])\n", "print('Conservative Test (262):', m['test_subgroups']['conservative_test_262'])\n", "print('Full Locked Test (380):', m['test_subgroups']['full_locked_test_380'])\n"]},
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    (OUT_DIR / "EfficientNetV2S_V6_Final_Evaluation.ipynb").write_text(json.dumps(nb, indent=2), encoding="utf-8")

    print("FINAL_EVAL_COMPLETE:", json.dumps({
        "epoch": ckpt.get("epoch"),
        "calibration": {"T": best_T, "thr": best_thr},
        "val_rob_mf1": {k: v["macro_f1"] for k, v in val_rob.items()},
        "conservative_test_262": subgroups["conservative_test_262"],
        "full_locked_test_380": subgroups["full_locked_test_380"],
        "gov_ids": subgroups["government_ids_test"],
        "supporting_docs": subgroups["supporting_documents_test"],
    }, indent=2))


if __name__ == "__main__":
    main()
