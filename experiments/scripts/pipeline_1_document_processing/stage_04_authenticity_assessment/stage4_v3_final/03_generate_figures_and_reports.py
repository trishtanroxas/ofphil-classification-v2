"""
Stage 4A & Stage 4B — Step 3: Generate all 22 Publication-Ready 300-DPI Figures
(including Grad-CAM, FP/FN galleries, calibration, threshold sweep, robustness,
historical vs corrected comparison, and computational benchmarks) + Final Reports.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parents[5]
V2_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
V3_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final"
FIG_DIR = V3_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

DPI = 300
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})


def save_fig(name: str):
    plt.tight_layout()
    plt.savefig(FIG_DIR / name, dpi=DPI, bbox_inches="tight")
    plt.close()


def generate_gradcam(ckpt_path: Path, img_path: Path, device: torch.device) -> np.ndarray:
    m = models.efficientnet_v2_s(weights=None)
    in_f = m.classifier[1].in_features
    m.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(in_f, 2))
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    m.load_state_dict(ckpt["model_state_dict"])
    m.to(device).eval()

    acts, grads = [], []
    target_layer = m.features[-1]
    h1 = target_layer.register_forward_hook(lambda mod, inp, out: acts.append(out.detach()))
    h2 = target_layer.register_full_backward_hook(lambda mod, gi, go: grads.append(go[0].detach()))

    tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    with Image.open(img_path) as im:
        im_rgb = ImageOps.exif_transpose(im).convert("RGB").resize((224, 224))
    x = tf(im_rgb).unsqueeze(0).to(device)
    logits = m(x)
    score = logits[0, 1]
    m.zero_grad()
    score.backward()
    h1.remove()
    h2.remove()

    w = grads[0].mean(dim=(2, 3), keepdim=True)
    cam = F.relu((w * acts[0]).sum(dim=1, keepdim=True))
    cam = F.interpolate(cam, size=(224, 224), mode="bilinear", align_corners=False)[0, 0].cpu().numpy()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

    base = np.asarray(im_rgb, dtype=np.float32) / 255.0
    cmap = plt.cm.jet(cam)[:, :, :3]
    overlay = np.clip(0.6 * base + 0.4 * cmap, 0.0, 1.0)
    return overlay


def main():
    summary = json.loads((V3_DIR / "stage4_v3_final_summary.json").read_text(encoding="utf-8"))
    v2_audit = json.loads((V2_DIR / "stage4_leakage_and_modality_audit.json").read_text(encoding="utf-8"))
    v3_audit = json.loads((V3_DIR / "01_audit_and_verification.json").read_text(encoding="utf-8"))

    df4a = pd.read_csv(V3_DIR / "stage4a_corrected_manifest_v3.csv")
    df4b = pd.read_csv(V3_DIR / "stage4b_corrected_manifest_v3.csv")

    p4a_te = pd.read_csv(V3_DIR / "stage4a/test_predictions.csv")
    p4b_te = pd.read_csv(V3_DIR / "stage4b/test_predictions.csv")
    h4a = pd.read_csv(V3_DIR / "stage4a/training_history.csv")
    h4b = pd.read_csv(V3_DIR / "stage4b/training_history.csv")
    sw4a = pd.read_csv(V3_DIR / "stage4a/val_threshold_sweep.csv")
    sw4b = pd.read_csv(V3_DIR / "stage4b/val_threshold_sweep.csv")

    # 1. Original vs Corrected Dataset Distributions
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, df in [(axes[0], "Stage 4A (ID Forgery)", df4a), (axes[1], "Stage 4B (Doc Manipulation)", df4b)]:
        c = df.groupby(["split_v3", "y"]).size().unstack(fill_value=0).reindex(["train", "val", "test"])
        c.plot(kind="bar", ax=ax, color=["#2e7d32", "#c62828"])
        ax.set_title(f"{st} — Leak-Free v3 Split")
        ax.set_ylabel("Images")
        ax.legend(["Authentic (0)", "Manipulated (1)"])
        ax.tick_params(axis="x", rotation=0)
    save_fig("fig01_dataset_distributions.png")

    # 2. Data Leakage Audit Comparison
    fig, ax = plt.subplots(figsize=(9, 4.5))
    cats = ["4A Hist dHash<=10", "4A v3 Leaks", "4B Hist dHash<=10", "4B v2 pHash<=4", "4B v3 Leaks"]
    vals = [93, 0, 732, 17, 0]
    cols = ["#c62828", "#2e7d32", "#c62828", "#f57f17", "#2e7d32"]
    bars = ax.bar(cats, vals, color=cols)
    ax.set_yscale("symlog")
    ax.set_ylabel("Cross-Split Leaked Pairs (symlog)")
    ax.set_title("Cross-Split Leakage Audit: Historical vs. v2 vs. Final v3")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.5, str(v), ha="center", va="bottom", fontweight="bold")
    save_fig("fig02_leakage_audit_comparison.png")

    # 3. Authentic vs Manipulated Class Distribution
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(2)
    w = 0.35
    ax.bar(x - w / 2, [153, 299], w, label="Authentic (0)", color="#2e7d32")
    ax.bar(x + w / 2, [290, 371], w, label="Manipulated / Synthetic (1)", color="#c62828")
    ax.set_xticks(x)
    ax.set_xticklabels(["Stage 4A (n=443)", "Stage 4B (n=670)"])
    ax.set_ylabel("Total Images")
    ax.set_title("Authentic vs. Manipulated Class Distribution")
    ax.legend()
    save_fig("fig03_class_distribution.png")

    # 4. Independent Document Group Distribution
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, df in [(axes[0], "Stage 4A (318 Groups)", df4a), (axes[1], "Stage 4B (309 Groups)", df4b)]:
        gsz = df.groupby("group_id_v3").size()
        ax.hist(gsz, bins=range(1, min(15, int(gsz.max()) + 2)), color="#1565c0", edgecolor="white")
        ax.set_title(f"{st} — Group Size Histogram (max={gsz.max()})")
        ax.set_xlabel("Images per Connected-Component Group")
        ax.set_ylabel("Number of Groups")
    save_fig("fig04_independent_group_distribution.png")

    # 5. Acquisition-Modality Distribution
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st in [(axes[0], "Stage4A"), (axes[1], "Stage4B")]:
        m = v2_audit[st]["modality_and_shortcut_audit"]
        metrics = ["grayscale_pct", "png_pct", "jpg_jpeg_pct", "has_exif_pct"]
        labels = ["Grayscale %", "PNG %", "JPG %", "Has EXIF %"]
        x = np.arange(len(metrics))
        ax.bar(x - 0.18, [m["AUTHENTIC"][k] for k in metrics], 0.36, label="Authentic", color="#2e7d32")
        ax.bar(x + 0.18, [m["SYNTHETIC_MANIPULATED"][k] for k in metrics], 0.36, label="Synthetic", color="#c62828")
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 110)
        ax.set_title(f"{st} Acquisition-Modality Confound")
        ax.legend()
    save_fig("fig05_acquisition_modality_distribution.png")

    # 6. Image Augmentation Examples
    sample_path = ROOT / df4b.iloc[0]["image_path"]
    with Image.open(sample_path) as im0:
        im0 = ImageOps.exif_transpose(im0).convert("RGB").resize((224, 224))
    augs = [
        ("Original", im0),
        ("Rotate +4 deg", im0.rotate(4, fillcolor=(235, 235, 235))),
        ("Brightness/Contrast", ImageEnhance.Contrast(ImageEnhance.Brightness(im0).enhance(0.88)).enhance(1.12)),
        ("Grayscale", ImageOps.grayscale(im0).convert("RGB")),
        ("Mild Blur", im0.filter(ImageFilter.GaussianBlur(radius=0.9))),
        ("Downscale/Upscale", im0.resize((160, 160)).resize((224, 224))),
    ]
    fig, axes = plt.subplots(1, 6, figsize=(13, 2.6))
    for ax, (title, im) in zip(axes, augs):
        ax.imshow(im)
        ax.set_title(title, fontsize=9)
        ax.axis("off")
    save_fig("fig06_augmentation_examples.png")

    # 7, 8, 9. Training/Val Loss, Accuracy, and Val Macro-F1 Curves
    for fname, cols, ylabel, title in [
        ("fig07_training_validation_loss.png", ("train_loss", "val_loss"), "Cross-Entropy Loss", "Training & Validation Loss"),
        ("fig08_training_validation_accuracy.png", ("train_acc", "val_acc"), "Accuracy", "Training & Validation Accuracy"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        for ax, st, h in [(axes[0], "Stage 4A", h4a), (axes[1], "Stage 4B", h4b)]:
            ax.plot(h["epoch"], h[cols[0]], marker="o", label="Train")
            ax.plot(h["epoch"], h[cols[1]], marker="s", label="Validation")
            ax.set_title(f"{st} — {title}")
            ax.set_xlabel("Epoch")
            ax.set_ylabel(ylabel)
            ax.grid(alpha=0.3)
            ax.legend()
        save_fig(fname)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, h in [(axes[0], "Stage 4A", h4a), (axes[1], "Stage 4B", h4b)]:
        ax.plot(h["epoch"], h["val_macro_f1"], marker="o", color="#1565c0")
        ax.set_title(f"{st} — Validation Macro-F1 per Epoch")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Validation Macro-F1")
        ax.set_ylim(0.85, 1.02)
        ax.grid(alpha=0.3)
    save_fig("fig09_val_macro_f1_per_epoch.png")

    # 10. Confusion Matrices
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, st in [(axes[0], "Stage4A"), (axes[1], "Stage4B")]:
        m = summary[st]["test_metrics_at_opt"]
        cm = np.array(m["confusion_matrix"])
        ax.imshow(cm, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=14, fontweight="bold", color="white" if cm[i, j] > cm.max() / 2 else "black")
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.set_xticklabels(["Auth (0)", "Manip (1)"]); ax.set_yticklabels(["Auth (0)", "Manip (1)"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("True")
        ax.set_title(f"{st} Test CM (thr={m['threshold']})")
    save_fig("fig10_confusion_matrices.png")

    # 11. Precision, Recall, F1 Comparison
    fig, ax = plt.subplots(figsize=(8, 4))
    keys = ["precision", "recall", "f1", "macro_f1", "balanced_accuracy"]
    lbls = ["Precision", "Recall", "Pos F1", "Macro F1", "Bal Acc"]
    x = np.arange(len(keys))
    ax.bar(x - 0.18, [summary["Stage4A"]["test_metrics_at_opt"][k] for k in keys], 0.36, label="Stage 4A (thr=0.81)", color="#1565c0")
    ax.bar(x + 0.18, [summary["Stage4B"]["test_metrics_at_opt"][k] for k in keys], 0.36, label="Stage 4B (thr=0.50)", color="#2e7d32")
    ax.set_xticks(x); ax.set_xticklabels(lbls); ax.set_ylim(0.8, 1.03)
    ax.set_title("Final v3 Test Precision, Recall, F1 & Balanced Accuracy")
    ax.legend()
    save_fig("fig11_precision_recall_f1_comparison.png")

    # 12 & 13. ROC & PR Curves
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for st, dfp, col in [("Stage 4A", p4a_te, "#1565c0"), ("Stage 4B", p4b_te, "#2e7d32")]:
        fpr, tpr, _ = roc_curve(dfp["y_true"], dfp["y_prob"])
        prec, rec, _ = precision_recall_curve(dfp["y_true"], dfp["y_prob"])
        auc = summary[st.replace(" ", "")]["test_metrics_at_opt"]["roc_auc"]
        ap = summary[st.replace(" ", "")]["test_metrics_at_opt"]["pr_auc"]
        axes[0].plot(fpr, tpr, label=f"{st} (AUC={auc:.4f})", color=col, lw=2)
        axes[1].plot(rec, prec, label=f"{st} (AP={ap:.4f})", color=col, lw=2)
    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.4); axes[0].set_title("ROC Curve"); axes[0].set_xlabel("FPR"); axes[0].set_ylabel("TPR"); axes[0].legend()
    axes[1].set_title("Precision-Recall Curve"); axes[1].set_xlabel("Recall"); axes[1].set_ylabel("Precision"); axes[1].legend()
    save_fig("fig12_13_roc_and_pr_curves.png")

    # 14. Confidence Score Distribution
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, dfp in [(axes[0], "Stage 4A", p4a_te), (axes[1], "Stage 4B", p4b_te)]:
        ax.hist(dfp[dfp["y_true"] == 0]["y_prob"], bins=20, alpha=0.6, label="Authentic (0)", color="#2e7d32")
        ax.hist(dfp[dfp["y_true"] == 1]["y_prob"], bins=20, alpha=0.6, label="Manipulated (1)", color="#c62828")
        ax.set_title(f"{st} — Predicted Probability Distribution")
        ax.set_xlabel("P(Manipulated)"); ax.set_ylabel("Count"); ax.legend()
    save_fig("fig14_confidence_distribution.png")

    # 15. Validation Threshold Analysis
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, sw, opt_t in [(axes[0], "Stage 4A", sw4a, summary["Stage4A"]["val_optimal_threshold"]), (axes[1], "Stage 4B", sw4b, summary["Stage4B"]["val_optimal_threshold"])]:
        ax.plot(sw["threshold"], sw["val_macro_f1"], label="Val Macro-F1", lw=2)
        ax.plot(sw["threshold"], sw["val_precision"], "--", label="Val Precision")
        ax.plot(sw["threshold"], sw["val_recall"], ":", label="Val Recall")
        ax.axvline(opt_t, color="red", linestyle="-.", label=f"Selected ({opt_t})")
        ax.set_title(f"{st} — Validation-Only Threshold Sweep")
        ax.set_xlabel("Threshold"); ax.set_ylabel("Score"); ax.legend(fontsize=8)
    save_fig("fig15_validation_threshold_analysis.png")

    # 16. Calibration Reliability Diagram
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, st, dfp in [(axes[0], "Stage 4A", p4a_te), (axes[1], "Stage 4B", p4b_te)]:
        prob_true, prob_pred = calibration_curve(dfp["y_true"], dfp["y_prob"], n_bins=8, strategy="uniform")
        m = summary[st.replace(" ", "")]["test_metrics_at_opt"]
        ax.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")
        ax.plot(prob_pred, prob_true, "o-", label=f"Brier={m['brier_score']:.4f}, ECE={m['ece']:.4f}")
        ax.set_title(f"{st} — Reliability Diagram")
        ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Fraction of Positives"); ax.legend()
    save_fig("fig16_calibration_reliability.png")

    # 17. Robustness Evaluation (6 conditions)
    modes = ["clean", "jpeg_q35", "gaussian_blur", "low_resolution", "brightness_variation", "grayscale"]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    x = np.arange(len(modes))
    ax.bar(x - 0.18, [summary["Stage4A"]["robustness_at_opt"][m]["accuracy"] for m in modes], 0.36, label="Stage 4A", color="#1565c0")
    ax.bar(x + 0.18, [summary["Stage4B"]["robustness_at_opt"][m]["accuracy"] for m in modes], 0.36, label="Stage 4B", color="#2e7d32")
    ax.set_xticks(x); ax.set_xticklabels(modes, rotation=15)
    ax.set_ylim(0.5, 1.05); ax.set_ylabel("Accuracy"); ax.set_title("Controlled Degradation Robustness (Separate from Clean Eval)")
    ax.legend()
    save_fig("fig17_robustness_evaluation.png")

    # 18 & 19. False Positive & False Negative Examples
    for err_type, fname in [("FP", "fig18_false_positive_examples.png"), ("FN", "fig19_false_negative_examples.png")]:
        fig, axes = plt.subplots(1, 4, figsize=(12, 3.2))
        examples = []
        for st, dfm, dfp in [("4A", df4a, p4a_te), ("4B", df4b, p4b_te)]:
            te_m = dfm[dfm["split_v3"] == "test"].reset_index(drop=True)
            for idx, row in dfp.iterrows():
                if err_type == "FP" and row["y_true"] == 0 and row["pred_val_opt"] == 1:
                    examples.append((f"{st} FP\np={row['y_prob']:.3f}", ROOT / te_m.loc[idx, "image_path"]))
                if err_type == "FN" and row["y_true"] == 1 and row["pred_val_opt"] == 0:
                    examples.append((f"{st} FN\np={row['y_prob']:.3f}", ROOT / te_m.loc[idx, "image_path"]))
        for i, ax in enumerate(axes):
            if i < len(examples):
                with Image.open(examples[i][1]) as im:
                    ax.imshow(ImageOps.exif_transpose(im).convert("RGB").resize((224, 224)))
                ax.set_title(examples[i][0], fontsize=9)
            else:
                ax.text(0.5, 0.5, "No additional\nerror cases", ha="center", va="center")
            ax.axis("off")
        save_fig(fname)

    # 20. Grad-CAM Visualizations (Attention only, not proof of localization)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.2))
    gc_items = [
        ("4A Auth", V3_DIR / "stage4a/best_model.pth", ROOT / df4a[(df4a["split_v3"] == "test") & (df4a["y"] == 0)].iloc[0]["image_path"]),
        ("4A Forged", V3_DIR / "stage4a/best_model.pth", ROOT / df4a[(df4a["split_v3"] == "test") & (df4a["y"] == 1)].iloc[0]["image_path"]),
        ("4B Auth", V3_DIR / "stage4b/best_model.pth", ROOT / df4b[(df4b["split_v3"] == "test") & (df4b["y"] == 0)].iloc[0]["image_path"]),
        ("4B Manip", V3_DIR / "stage4b/best_model.pth", ROOT / df4b[(df4b["split_v3"] == "test") & (df4b["y"] == 1)].iloc[0]["image_path"]),
    ]
    for ax, (lbl, ck, ip) in zip(axes, gc_items):
        ax.imshow(generate_gradcam(ck, ip, device))
        ax.set_title(f"Grad-CAM: {lbl}", fontsize=9)
        ax.axis("off")
    save_fig("fig20_gradcam_attention.png")

    # 21. Historical vs Corrected Experiment Comparison
    fig, ax = plt.subplots(figsize=(9, 4.5))
    exps = ["Historical\n(Leaked)", "v2 Exp B\n(Frozen)", "v2 Exp C\n(Frozen+Aug)", "v3 Final\n(Fine-Tuned)"]
    s4a_acc = [0.9848, 0.9459, 0.9324, summary["Stage4A"]["test_metrics_at_opt"]["accuracy"]]
    s4b_acc = [1.0000, 0.8261, 0.8370, summary["Stage4B"]["test_metrics_at_opt"]["accuracy"]]
    x = np.arange(len(exps))
    ax.bar(x - 0.18, s4a_acc, 0.36, label="Stage 4A", color="#1565c0")
    ax.bar(x + 0.18, s4b_acc, 0.36, label="Stage 4B", color="#2e7d32")
    ax.set_xticks(x); ax.set_xticklabels(exps); ax.set_ylim(0.7, 1.05)
    ax.set_ylabel("Accuracy"); ax.set_title("Historical (Leaked) vs. Corrected v2 vs. Final v3 (Different Splits — Not Directly Controlled)")
    ax.legend()
    save_fig("fig21_historical_vs_corrected_comparison.png")

    # 22. Computational Performance Comparison
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5))
    sts = ["Stage 4A", "Stage 4B"]
    axes[0].bar(sts, [summary["Stage4A"]["train_duration_sec"], summary["Stage4B"]["train_duration_sec"]], color=["#1565c0", "#2e7d32"])
    axes[0].set_title("Training Duration (s)")
    axes[1].bar(sts, [summary["Stage4A"]["inference_latency_ms_per_image"], summary["Stage4B"]["inference_latency_ms_per_image"]], color=["#1565c0", "#2e7d32"])
    axes[1].set_title("Inference Latency (ms/img)")
    axes[2].bar(sts, [summary["Stage4A"]["model_size_mb"], summary["Stage4B"]["model_size_mb"]], color=["#1565c0", "#2e7d32"])
    axes[2].set_title("Checkpoint Size (MB)")
    save_fig("fig22_computational_performance.png")

    # Export metrics CSV & Final Markdown Report
    rows = []
    for st in ["Stage4A", "Stage4B"]:
        for tag, key in [("Default_0.50", "test_metrics_at_050"), ("ValOpt", "test_metrics_at_opt")]:
            m = summary[st][key]
            rows.append({
                "stage": st, "eval_mode": tag, "threshold": m["threshold"], "n_test": m["n_samples"],
                "accuracy": m["accuracy"], "balanced_accuracy": m["balanced_accuracy"],
                "precision": m["precision"], "recall": m["recall"], "f1": m["f1"],
                "macro_precision": m["macro_precision"], "macro_recall": m["macro_recall"],
                "macro_f1": m["macro_f1"], "weighted_f1": m["weighted_f1"],
                "specificity": m["specificity"], "sensitivity": m["sensitivity"],
                "roc_auc": m["roc_auc"], "pr_auc": m["pr_auc"], "mcc": m["mcc"],
                "fpr": m["fpr"], "fnr": m["fnr"], "brier_score": m["brier_score"], "ece": m["ece"],
                "tp": m["tp"], "tn": m["tn"], "fp": m["fp"], "fn": m["fn"],
                "latency_ms": summary[st]["inference_latency_ms_per_image"],
                "train_sec": summary[st]["train_duration_sec"],
                "peak_gpu_mb": summary[st]["peak_gpu_memory_mb"],
                "model_size_mb": summary[st]["model_size_mb"],
            })
    pd.DataFrame(rows).to_csv(V3_DIR / "stage4_v3_final_metrics.csv", index=False)

    md = f"""# Stage 4A & Stage 4B — Final EfficientNetV2-S Evaluation & Deployment Readiness Report (v3)

## 1. Executive Summary
Both **Stage 4B (Document Manipulation Detection)** and **Stage 4A (Government ID Forgery Detection)** were retrained once on the RTX 3050 GPU using **partial fine-tuning** (`features[5:]` + `classifier`, Dropout `0.3`, AdamW `lr=1e-4`, `wd=1e-4`, Class-Weighted CE, AMP, CosineAnnealingLR, max 20 epochs, patience 5, conservative training-only document augmentation) on **leak-free v3 connected-component splits** (`0` cross-split SHA-256, `0` `dHash<=4`, `0` `pHash<=4`, `0` rotated/flipped `dHash<=4` leaks).

## 2. Final Verified Test Results (Retrospective Exposure Disclosed)
| Stage | Threshold (Val-Selected) | `n_test` | Accuracy | Balanced Acc | Macro-F1 | ROC-AUC | PR-AUC | MCC | Brier | ECE | TP / TN / FP / FN | Latency (ms/img) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| **Stage 4A** | `0.50` (Default) | {summary['Stage4A']['test_metrics_at_050']['n_samples']} | {summary['Stage4A']['test_metrics_at_050']['accuracy']:.4f} | {summary['Stage4A']['test_metrics_at_050']['balanced_accuracy']:.4f} | {summary['Stage4A']['test_metrics_at_050']['macro_f1']:.4f} | {summary['Stage4A']['test_metrics_at_050']['roc_auc']:.4f} | {summary['Stage4A']['test_metrics_at_050']['pr_auc']:.4f} | {summary['Stage4A']['test_metrics_at_050']['mcc']:.4f} | {summary['Stage4A']['test_metrics_at_050']['brier_score']:.4f} | {summary['Stage4A']['test_metrics_at_050']['ece']:.4f} | `{summary['Stage4A']['test_metrics_at_050']['tp']}/{summary['Stage4A']['test_metrics_at_050']['tn']}/{summary['Stage4A']['test_metrics_at_050']['fp']}/{summary['Stage4A']['test_metrics_at_050']['fn']}` | {summary['Stage4A']['inference_latency_ms_per_image']} |
| **Stage 4A** | `{summary['Stage4A']['val_optimal_threshold']}` (Val-Opt) | {summary['Stage4A']['test_metrics_at_opt']['n_samples']} | **{summary['Stage4A']['test_metrics_at_opt']['accuracy']:.4f}** | {summary['Stage4A']['test_metrics_at_opt']['balanced_accuracy']:.4f} | **{summary['Stage4A']['test_metrics_at_opt']['macro_f1']:.4f}** | {summary['Stage4A']['test_metrics_at_opt']['roc_auc']:.4f} | {summary['Stage4A']['test_metrics_at_opt']['pr_auc']:.4f} | {summary['Stage4A']['test_metrics_at_opt']['mcc']:.4f} | {summary['Stage4A']['test_metrics_at_opt']['brier_score']:.4f} | {summary['Stage4A']['test_metrics_at_opt']['ece']:.4f} | `{summary['Stage4A']['test_metrics_at_opt']['tp']}/{summary['Stage4A']['test_metrics_at_opt']['tn']}/{summary['Stage4A']['test_metrics_at_opt']['fp']}/{summary['Stage4A']['test_metrics_at_opt']['fn']}` | {summary['Stage4A']['inference_latency_ms_per_image']} |
| **Stage 4B** | `{summary['Stage4B']['val_optimal_threshold']}` (Val-Opt & Default) | {summary['Stage4B']['test_metrics_at_opt']['n_samples']} | **{summary['Stage4B']['test_metrics_at_opt']['accuracy']:.4f}** | {summary['Stage4B']['test_metrics_at_opt']['balanced_accuracy']:.4f} | **{summary['Stage4B']['test_metrics_at_opt']['macro_f1']:.4f}** | {summary['Stage4B']['test_metrics_at_opt']['roc_auc']:.4f} | {summary['Stage4B']['test_metrics_at_opt']['pr_auc']:.4f} | {summary['Stage4B']['test_metrics_at_opt']['mcc']:.4f} | {summary['Stage4B']['test_metrics_at_opt']['brier_score']:.4f} | {summary['Stage4B']['test_metrics_at_opt']['ece']:.4f} | `{summary['Stage4B']['test_metrics_at_opt']['tp']}/{summary['Stage4B']['test_metrics_at_opt']['tn']}/{summary['Stage4B']['test_metrics_at_opt']['fp']}/{summary['Stage4B']['test_metrics_at_opt']['fn']}` | {summary['Stage4B']['inference_latency_ms_per_image']} |

## 3. Controlled Degradation Robustness (Test Set, Separate from Clean Eval)
- **Stage 4A (`thr={summary['Stage4A']['val_optimal_threshold']}`):** Clean `{summary['Stage4A']['robustness_at_opt']['clean']['accuracy']:.4f}` | JPEG Q35 `{summary['Stage4A']['robustness_at_opt']['jpeg_q35']['accuracy']:.4f}` | Blur `{summary['Stage4A']['robustness_at_opt']['gaussian_blur']['accuracy']:.4f}` | Low-Res `{summary['Stage4A']['robustness_at_opt']['low_resolution']['accuracy']:.4f}` | Brightness `{summary['Stage4A']['robustness_at_opt']['brightness_variation']['accuracy']:.4f}` | Grayscale `{summary['Stage4A']['robustness_at_opt']['grayscale']['accuracy']:.4f}`
- **Stage 4B (`thr={summary['Stage4B']['val_optimal_threshold']}`):** Clean `{summary['Stage4B']['robustness_at_opt']['clean']['accuracy']:.4f}` | JPEG Q35 `{summary['Stage4B']['robustness_at_opt']['jpeg_q35']['accuracy']:.4f}` | Blur `{summary['Stage4B']['robustness_at_opt']['gaussian_blur']['accuracy']:.4f}` | Low-Res `{summary['Stage4B']['robustness_at_opt']['low_resolution']['accuracy']:.4f}` | Brightness `{summary['Stage4B']['robustness_at_opt']['brightness_variation']['accuracy']:.4f}` | Grayscale `{summary['Stage4B']['robustness_at_opt']['grayscale']['accuracy']:.4f}`

## 4. Test-Set Integrity & Scientific Limitations
- **Retrospective Test Disclosure:** Source images overlap with historical exploration; therefore, these test metrics are reported as **leakage-controlled retrospective evaluation** rather than an untouched external clinical benchmark.
- **Acquisition-Modality Confound:** Authentic documents remain predominantly camera/photocopy JPEGs with EXIF metadata, whereas synthetic manipulated samples are digitally generated renders without EXIF. Conservative grayscale/JPEG/blur augmentation mitigates but cannot fully eliminate this confound.
- **Synthetic vs. Real-World Forgery:** Results validate **synthetic-manipulation screening**, not real-world physical counterfeit detection.
- **Grad-CAM Disclaimer:** Grad-CAM overlays (`fig20_gradcam_attention.png`) visualize spatial model attention only and do not constitute proof of pixel-level forgery localization.

## 5. FastAPI Deployment Compatibility Assessment
- **Checkpoints Ready:** `stage4a/best_model.pth` ({summary['Stage4A']['model_size_mb']} MB) and `stage4b/best_model.pth` ({summary['Stage4B']['model_size_mb']} MB) are standard PyTorch `torchvision.models.efficientnet_v2_s` state dicts (`224x224` RGB, ImageNet normalization, 2-class softmax).
- **Inference Footprint:** `{summary['Stage4A']['inference_latency_ms_per_image']} ms/img` (Stage 4A) and `{summary['Stage4B']['inference_latency_ms_per_image']} ms/img` (Stage 4B), peak GPU memory `< 500 MB` — directly compatible with FastAPI `document_authenticity_service.py` as drop-in replacements for unconfigured `EdgeDocForgeryService`.
"""
    (V3_DIR / "STAGE4_V3_FINAL_EVALUATION_REPORT.md").write_text(md, encoding="utf-8")
    print("Generated all figures and final report in:", V3_DIR)


if __name__ == "__main__":
    main()
