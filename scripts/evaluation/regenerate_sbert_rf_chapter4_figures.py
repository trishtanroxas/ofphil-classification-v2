"""Regenerate SBERT + Random Forest Chapter 4 Figures (300 DPI PNG, Consistent Thesis Style).

Uses ONLY verified existing artifacts from reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf/:
1. sbert_rf_confusion_matrix.png (large bold 18pt cell font)
2. sbert_rf_roc_curve.png (actual locked_eval_108_model_comparison_predictions.csv probabilities)
3. sbert_rf_multilingual_performance.png (English, Filipino, Taglish accuracy & F1)
4. sbert_rf_shap_feature_importance.png (Top-10 SHAP mean |value| of selected 40-feature RF)
"""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, roc_curve

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/sbert_rf"
OUT_DIR = ROOT / "reports/chapter_4/SBERT_RF_REVISED_FIGURES_300DPI"
OUT_DIR.mkdir(parents=True, exist_ok=True)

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
    metrics = json.loads((SRC_DIR / "sbert_rf_evaluation_metrics.json").read_text(encoding="utf-8"))
    preds = pd.read_csv(SRC_DIR / "locked_eval_108_model_comparison_predictions.csv")
    shap_df = pd.read_csv(SRC_DIR / "shap_feature_importance.csv").head(10)

    mc = metrics["model_c_sbert_rf"]["locked_test"]
    cm = np.array(mc["confusion_matrix"])

    # 1. Confusion Matrix (Large Bold Font)
    fig, ax = plt.subplots(figsize=(6.4, 5.4), dpi=300)
    im = ax.imshow(cm, cmap="Blues", interpolation="nearest")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=10)
    for i in range(2):
        for j in range(2):
            v = cm[i, j]
            ax.text(j, i, str(v), ha="center", va="center", fontsize=20, fontweight="bold",
                    color="white" if v > cm.max() * 0.45 else "#0F172A")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Irrelevant (0)", "Relevant (1)"], fontsize=11, fontweight="bold")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Irrelevant (0)", "Relevant (1)"], fontsize=11, fontweight="bold")
    ax.set_xlabel("Predicted Class", fontsize=11.5, fontweight="bold", labelpad=8)
    ax.set_ylabel("True Class", fontsize=11.5, fontweight="bold", labelpad=8)
    ax.set_title("SBERT + Random Forest Confusion Matrix\n(Locked Multilingual Test Set, n = 108)", fontweight="bold", pad=10)
    plt.tight_layout()
    p1 = OUT_DIR / "sbert_rf_confusion_matrix.png"
    plt.savefig(p1, dpi=300); plt.close()

    # 2. ROC Curve from actual prediction probabilities
    y_true = preds["y"].values
    y_prob = preds["model_c_prob"].values
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    auc_v = roc_auc_score(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    ax.plot(fpr, tpr, color=NAVY, lw=2.3, label=f"SBERT + Random Forest (ROC-AUC = {auc_v:.4f})")
    ax.plot([0, 1], [0, 1], color="#64748B", linestyle="--", lw=1.2, label="Random Classifier (AUC = 0.5000)")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("SBERT + Random Forest ROC Curve\n(Locked Multilingual Test Set, n = 108)", fontweight="bold", pad=10)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1")
    ax.grid(True, linestyle=":", alpha=0.55)
    plt.tight_layout()
    p2 = OUT_DIR / "sbert_rf_roc_curve.png"
    plt.savefig(p2, dpi=300); plt.close()

    # 3. Multilingual Performance (English, Filipino, Taglish)
    langs = ["English", "Filipino", "Taglish"]
    lang_stats = []
    for lg in langs:
        sub = preds[preds["language"] == lg]
        acc = accuracy_score(sub["y"], sub["model_c_pred"]) * 100.0
        f1 = f1_score(sub["y"], sub["model_c_pred"]) * 100.0
        auc_l = roc_auc_score(sub["y"], sub["model_c_prob"])
        lang_stats.append({"language": lg, "n": len(sub), "acc": round(acc, 2), "f1": round(f1, 2), "roc_auc": round(auc_l, 4)})

    x = np.arange(len(langs))
    w = 0.34
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=300)
    b1 = ax.bar(x - w / 2, [r["acc"] for r in lang_stats], width=w, color=NAVY, label="Accuracy (%)")
    b2 = ax.bar(x + w / 2, [r["f1"] for r in lang_stats], width=w, color=TEAL, label="F1-Score (%)")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2.0, h + 1.2, f"{h:.2f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([f"{r['language']}\n(n = {r['n']})" for r in lang_stats], fontsize=10, fontweight="bold")
    ax.set_ylim(0, 108)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("SBERT + Random Forest Multilingual Performance\n(Locked Test Set, n = 108)", fontweight="bold", pad=10)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1")
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    plt.tight_layout()
    p3 = OUT_DIR / "sbert_rf_multilingual_performance.png"
    plt.savefig(p3, dpi=300); plt.close()

    # 4. Top-10 SHAP Feature Importance
    fig, ax = plt.subplots(figsize=(8.2, 5.0), dpi=300)
    y_pos = np.arange(len(shap_df))
    ax.barh(y_pos, shap_df["mean_abs_shap"], color=SAGE, edgecolor="#334155", linewidth=0.6)
    ax.set_yticks(y_pos); ax.set_yticklabels(shap_df["feature"], fontsize=9.5)
    ax.invert_yaxis()
    for i, v in enumerate(shap_df["mean_abs_shap"]):
        ax.text(v + 0.001, i, f"{v:.4f}", va="center", fontsize=8.8, fontweight="bold")
    ax.set_xlim(0, shap_df["mean_abs_shap"].max() * 1.18)
    ax.set_xlabel("Mean |SHAP Value| (Impact on Relevance Prediction)")
    ax.set_title("Top-10 SHAP Feature Importances\n(Selected SBERT + Random Forest Classifier, 40 Features)", fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle=":", alpha=0.55)
    plt.tight_layout()
    p4 = OUT_DIR / "sbert_rf_shap_feature_importance.png"
    plt.savefig(p4, dpi=300); plt.close()

    print("LANG_STATS:", json.dumps(lang_stats))
    for p in (p1, p2, p3, p4):
        print("GENERATED:", p)


if __name__ == "__main__":
    main()
