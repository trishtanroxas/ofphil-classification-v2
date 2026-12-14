"""Prepare Verified Chapter 4 Results & 300-DPI Figures for Element-Level Manipulation Detection (EfficientNetV2-S).

- Uses ONLY existing verified artifacts in experiments/stage_4b_element_manipulation/v3/.
- Zero retraining, zero threshold adjustment, zero fabricated curves.
- Packages all tables, 300-DPI PNG figures, and Markdown report into ELEMENT_LEVEL_MANIPULATION_CHAPTER4_RESULTS.zip.
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

ROOT = Path(__file__).resolve().parents[2]
V3_DIR = ROOT / "experiments/stage_4b_element_manipulation/v3"
RUN_DIR = V3_DIR / "runs_v3/all_efficientnet_v2_s_seed42"
OUT_DIR = ROOT / "reports/chapter_4/ELEMENT_LEVEL_MANIPULATION_300DPI"
ZIP_PATH = ROOT / "ELEMENT_LEVEL_MANIPULATION_CHAPTER4_RESULTS.zip"

NAVY, TEAL, CORAL, SAGE = "#1B365D", "#2E86AB", "#C85A53", "#3D7A5A"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.5,
})


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    res = json.loads((RUN_DIR / "results.json").read_text(encoding="utf-8"))
    tp_df = pd.read_csv(RUN_DIR / "test_predictions.csv")

    # 1. Load all 3 element split manifests
    manifests = []
    for fname in [
        "STAGE_4B_V3_SIGNATURE_SPLIT_MANIFEST.csv",
        "STAGE_4B_V3_SEAL_OR_STAMP_SPLIT_MANIFEST.csv",
        "STAGE_4B_V3_LOGO_SPLIT_MANIFEST.csv",
    ]:
        manifests.append(pd.read_csv(V3_DIR / fname))
    all_df = pd.concat(manifests, ignore_index=True)
    invalid_df = pd.read_csv(V3_DIR / "STAGE_4B_V3_INVALID_SAMPLES.csv") if (V3_DIR / "STAGE_4B_V3_INVALID_SAMPLES.csv").exists() else pd.DataFrame()

    total_crops = len(all_df)
    split_col = "split" if "split" in all_df.columns else "assigned_split"
    lbl_col = "validated_label" if "validated_label" in all_df.columns else "label"
    cat_col = "unified_category" if "unified_category" in all_df.columns else "category"
    crop_path_col = next((c for c in ["crop_path", "image_path", "file_path", "rel_path"] if c in all_df.columns), None)

    split_summary = []
    for sp in ["train", "val", "test"]:
        sub = all_df[all_df[split_col].astype(str).str.lower() == sp]
        n_u = int((sub[lbl_col].astype(str).str.upper() == "UNALTERED").sum())
        n_m = int((sub[lbl_col].astype(str).str.upper() == "MANIPULATED").sum())
        split_summary.append({
            "partition": sp,
            "total": len(sub),
            "pct_of_total": round(len(sub) / total_crops * 100.0, 2),
            "unaltered": n_u,
            "manipulated": n_m,
            "signature": int((sub[cat_col] == "SIGNATURE").sum()),
            "seal_or_stamp": int((sub[cat_col] == "SEAL_OR_STAMP").sum()),
            "logo": int((sub[cat_col] == "LOGO").sum()),
        })
    split_df = pd.DataFrame(split_summary)
    split_df.to_csv(OUT_DIR / "dataset_distribution.csv", index=False)

    # 2. Overall & Per-Element Test Metrics (n = 288)
    y_true = tp_df["y_true"].values
    y_prob = tp_df["y_prob"].values
    y_pred = tp_df["y_pred"].values
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    overall = {
        "n": int(len(tp_df)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)) * 100.0, 2),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)) * 100.0, 2),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)) * 100.0, 2),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)) * 100.0, 2),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }

    per_el_rows = []
    for cat in ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]:
        sub = tp_df[tp_df["unified_category"] == cat]
        yt, yp, ypr = sub["y_true"].values, sub["y_pred"].values, sub["y_prob"].values
        per_el_rows.append({
            "element_category": cat,
            "n_test": int(len(sub)),
            "accuracy_pct": round(float(accuracy_score(yt, yp)) * 100.0, 2),
            "precision_pct": round(float(precision_score(yt, yp, zero_division=0)) * 100.0, 2),
            "recall_pct": round(float(recall_score(yt, yp, zero_division=0)) * 100.0, 2),
            "f1_score_pct": round(float(f1_score(yt, yp, zero_division=0)) * 100.0, 2),
            "roc_auc": round(float(roc_auc_score(yt, ypr)), 4) if len(np.unique(yt)) == 2 else None,
        })
    per_el_df = pd.DataFrame(per_el_rows)
    per_el_df.to_csv(OUT_DIR / "per_element_test_metrics.csv", index=False)

    # 3. Extract history & best epoch
    hist = res["history"]
    epochs = [h["epoch"] for h in hist]
    tr_loss = [h["train_loss"] for h in hist]
    va_acc = [h["val"]["accuracy"] * 100.0 for h in hist]
    va_auc = [h["val"]["roc_auc"] for h in hist]
    best_idx = int(np.argmax(va_auc))
    best_ep = epochs[best_idx]

    # ── Figure 1: Dataset Distribution ──
    fig, ax = plt.subplots(figsize=(7.8, 4.6), dpi=300)
    x = np.arange(3)
    w = 0.25
    b1 = ax.bar(x - w, split_df["signature"], width=w, color=NAVY, label="Signature")
    b2 = ax.bar(x, split_df["seal_or_stamp"], width=w, color=TEAL, label="Seal or Stamp")
    b3 = ax.bar(x + w, split_df["logo"], width=w, color=CORAL, label="Logo")
    for b in list(b1) + list(b2) + list(b3):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2.0, h + 10, str(int(h)), ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r['partition'].capitalize()}\n(n={r['total']}, {r['pct_of_total']:.1f}%)" for _, r in split_df.iterrows()], fontweight="bold")
    ax.set_ylabel("Number of Cropped Element Images")
    ax.set_title(f"Element-Level Manipulation Detection — Dataset Distribution\n(Total Validated Crops: n = {total_crops:,})", fontweight="bold", pad=10)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "element_level_dataset_distribution.png", dpi=300); plt.close()

    # ── Figure 2: Training Loss (Val Loss Not Recorded) ──
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    ax.plot(epochs, tr_loss, color=NAVY, linestyle="-", marker="o", markersize=4.0, lw=2.0, label="Training Loss (Cross-Entropy)")
    ax.axvline(best_ep, color=CORAL, linestyle="--", lw=1.6, label=f"Selected Best Checkpoint (Epoch {best_ep})")
    ax.scatter([best_ep], [tr_loss[best_idx]], color=CORAL, s=60, zorder=5)
    ax.set_title("Element-Level Manipulation Detection — Training Loss\n(EfficientNetV2-S; Validation Loss Not Recorded in Original Log)", fontweight="bold", pad=10)
    ax.set_xlabel("Epoch"); ax.set_ylabel("Cross-Entropy Loss")
    ax.set_xticks(range(1, max(epochs) + 1, 3))
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "element_level_training_loss.png", dpi=300); plt.close()

    # ── Figure 3: Validation Accuracy (Train Acc Not Recorded) ──
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)
    ax.plot(epochs, va_acc, color=TEAL, linestyle="-", marker="s", markersize=4.0, lw=2.0, label="Validation Accuracy (%)")
    ax.axvline(best_ep, color=CORAL, linestyle="--", lw=1.6, label=f"Selected Best Checkpoint (Epoch {best_ep}: {va_acc[best_idx]:.2f}%)")
    ax.scatter([best_ep], [va_acc[best_idx]], color=CORAL, s=60, zorder=5)
    ax.set_title("Element-Level Manipulation Detection — Validation Accuracy\n(EfficientNetV2-S; Training Accuracy Not Recorded in Original Log)", fontweight="bold", pad=10)
    ax.set_xlabel("Epoch"); ax.set_ylabel("Accuracy (%)")
    ax.set_xticks(range(1, max(epochs) + 1, 3))
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", loc="lower right")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "element_level_validation_accuracy.png", dpi=300); plt.close()

    # ── Figure 4: Confusion Matrix (Large Bold Font) ──
    cm = np.array([[tn, fp], [fn, tp]])
    fig, ax = plt.subplots(figsize=(6.4, 5.4), dpi=300)
    im = ax.imshow(cm, cmap="Blues", interpolation="nearest")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    for i in range(2):
        for j in range(2):
            v = cm[i, j]
            ax.text(j, i, str(v), ha="center", va="center", fontsize=20, fontweight="bold",
                    color="white" if v > cm.max() * 0.45 else "#0F172A")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Unaltered (0)", "Manipulated (1)"], fontsize=11, fontweight="bold")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Unaltered (0)", "Manipulated (1)"], fontsize=11, fontweight="bold")
    ax.set_xlabel("Predicted Class", fontsize=11.5, fontweight="bold", labelpad=8)
    ax.set_ylabel("True Class", fontsize=11.5, fontweight="bold", labelpad=8)
    ax.set_title("Element-Level Manipulation Detection — Confusion Matrix\n(EfficientNetV2-S, Locked Test Set n = 288)", fontweight="bold", pad=10)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "element_level_confusion_matrix.png", dpi=300); plt.close()

    # ── Figure 5: ROC Curve ──
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    ax.plot(fpr, tpr, color=NAVY, lw=2.3, label=f"EfficientNetV2-S (ROC-AUC = {overall['roc_auc']:.4f})")
    ax.plot([0, 1], [0, 1], color="#64748B", linestyle="--", lw=1.2, label="Random Classifier (AUC = 0.5000)")
    ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
    ax.set_title("Element-Level Manipulation Detection — ROC Curve\n(EfficientNetV2-S, Locked Test Set n = 288)", fontweight="bold", pad=10)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1")
    ax.grid(True, linestyle=":", alpha=0.55)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "element_level_roc_curve.png", dpi=300); plt.close()

    # ── Figure 6: Representative Predictions (TP, TN, FN, FP) ──
    if crop_path_col:
        path_map = all_df.set_index("element_id")[crop_path_col].to_dict()
        cases = []
        for title, cond in [
            ("TP (Manipulated)", (tp_df["y_true"] == 1) & (tp_df["y_pred"] == 1)),
            ("TN (Unaltered)", (tp_df["y_true"] == 0) & (tp_df["y_pred"] == 0)),
            ("FN (Missed Manip.)", (tp_df["y_true"] == 1) & (tp_df["y_pred"] == 0)),
            ("FP (False Alarm)", (tp_df["y_true"] == 0) & (tp_df["y_pred"] == 1)),
        ]:
            sub = tp_df[cond]
            for _, r in sub.iterrows():
                p_str = path_map.get(r["element_id"])
                if p_str:
                    p_obj = Path(p_str) if Path(p_str).is_absolute() else (ROOT / p_str)
                    if p_obj.exists():
                        cases.append((title, r, p_obj))
                        break
        if cases:
            fig, axes = plt.subplots(1, len(cases), figsize=(3.6 * len(cases), 3.8), dpi=300)
            if len(cases) == 1:
                axes = [axes]
            for ax, (title, r, p_obj) in zip(axes, cases):
                ax.imshow(Image.open(p_obj).convert("RGB"))
                ax.set_title(f"{title}\n{r['unified_category']} | P={r['y_prob']:.2f}", fontsize=9, fontweight="bold")
                ax.axis("off")
            fig.suptitle("Element-Level Manipulation Detection — Representative Test Predictions", fontweight="bold", fontsize=11.5, y=0.98)
            plt.tight_layout(rect=[0, 0, 1, 0.92])
            plt.savefig(OUT_DIR / "element_level_representative_predictions.png", dpi=300); plt.close()

    # ── Markdown Report ──
    n_invalid = len(invalid_df)
    md = [
        "# Chapter 4 Verified Results — Element-Level Manipulation Detection (EfficientNetV2-S)",
        "",
        "## 1. Dataset Distribution (Resolved vs. Previously Reported 1,000 Crops)",
        f"- **Actual Total Validated Crops:** **`{total_crops:,}`** (from `STAGE_4B_V3_*_SPLIT_MANIFEST.csv`). The previously cited `1,000` figure referred to the early pilot/unfiltered crop pool before v3 semantic validation & provenance filtering.",
        f"- **Excluded / Invalid Crops:** `{n_invalid:,}` records logged in `STAGE_4B_V3_INVALID_SAMPLES.csv`.",
        "",
        "| Partition | Total | % | Unaltered | Manipulated | Signature | Seal or Stamp | Logo |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in split_df.iterrows():
        md.append(f"| {r['partition'].capitalize()} | {r['total']} | {r['pct_of_total']:.2f}% | {r['unaltered']} | {r['manipulated']} | {r['signature']} | {r['seal_or_stamp']} | {r['logo']} |")

    cfg = res["config"]
    md += [
        "",
        "## 2. Model Configuration",
        f"- **Architecture:** `efficientnet_v2_s` | **Epochs:** `{cfg['epochs']}` | **Best Epoch (by Val ROC-AUC):** **`Epoch {best_ep}`**",
        f"- **Batch Size:** `{cfg['batch_size']}` | **LR:** `{cfg['lr']}` | **Loss:** `{cfg['loss']}` | **Freeze/Warmup Epochs:** `{cfg['freeze_epochs']}/{cfg['warmup_epochs']}` | **Seed:** `{cfg['seed']}` | **Threshold:** `0.50`",
        "",
        "## 3. Overall Locked Test Performance (`n = 288`)",
        f"- **Accuracy:** **`{overall['accuracy']:.2f}%`** | **Precision:** **`{overall['precision']:.2f}%`** | **Recall:** **`{overall['recall']:.2f}%`** | **F1-Score:** **`{overall['f1_score']:.2f}%`** | **ROC-AUC:** **`{overall['roc_auc']:.4f}`**",
        f"- **Confusion Matrix:** `TN = {overall['tn']}, FP = {overall['fp']}, FN = {overall['fn']}, TP = {overall['tp']}`",
        "",
        "## 4. Per-Element Locked Test Performance (`n = 288`)",
        "",
        "| Element Category | Test `n` | Accuracy (%) | Precision (%) | Recall (%) | F1-Score (%) | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in per_el_df.iterrows():
        md.append(f"| {r['element_category']} | {r['n_test']} | {r['accuracy_pct']:.2f} | {r['precision_pct']:.2f} | {r['recall_pct']:.2f} | {r['f1_score_pct']:.2f} | {r['roc_auc']:.4f} |")

    md += [
        "",
        "## 5. Research Limitations & Deployment Status",
        f"- **Crop Contamination:** `{n_invalid:,}` invalid/contaminated crops were flagged during v3 audit (`~20.15%` contamination rate documented in `STAGE_4B_V3_FINAL_VALIDATION_AUDIT_REPORT.md`).",
        "- **Missing Log Curves:** `val_loss` and `train_acc` were not recorded in `results.json` and are reported as unavailable rather than reconstructed.",
        "- **Integration Status:** Advisory/feature-flagged component (`ENABLE_STAGE4B_EXPERIMENTAL`); not a replacement for reference signature authentication or human MSW review.",
    ]
    (OUT_DIR / "ELEMENT_LEVEL_MANIPULATION_CHAPTER4_REPORT.md").write_text("\n".join(md), encoding="utf-8")

    # Package ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(OUT_DIR))

    print("OVERALL:", json.dumps(overall))
    print("PER_ELEMENT:", per_el_df.to_dict(orient="records"))
    print("BEST_EPOCH:", best_ep, "TOTAL_CROPS:", total_crops, "INVALID:", n_invalid)
    print("PACKAGED:", ZIP_PATH)


if __name__ == "__main__":
    main()
