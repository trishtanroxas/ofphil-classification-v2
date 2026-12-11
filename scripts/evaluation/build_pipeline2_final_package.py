"""
OFPHIL Pipeline 2 — Complete SOP 1 Evaluation, 300 DPI Academic Graph Generator,
SHAP / EBM Explainability, Chapter 4 Tables, and Consolidated Package Builder.

Assembles: reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS/
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from catboost import CatBoostClassifier, Pool
from scipy.stats import chi2_contingency, spearmanr
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PART_A_DATA = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup"
PART_B_DATA = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat"
PART_A_MODEL = PROJECT_ROOT / "models/pipeline_2/staging/part_a_sbert_rf_v2"
PART_B_MODEL = PROJECT_ROOT / "models/pipeline_2/staging/part_b_eligibility_16feat"
PKG_DIR = PROJECT_ROOT / "reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS"
FIG_DIR = PKG_DIR / "figures_300dpi"
MET_DIR = PKG_DIR / "metrics"
PRED_DIR = PKG_DIR / "predictions"
REP_DIR = PKG_DIR / "reports"
NB_DIR = PKG_DIR / "notebooks"

NUM_COLS = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
CAT_COLS = [
    "employment_status",
    "residence_status",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
]
ALL_COLS = NUM_COLS + CAT_COLS

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#333333",
})


def cramers_v(x: pd.Series, y: pd.Series) -> float:
    ct = pd.crosstab(x.fillna("MISSING").astype(str), y.fillna("MISSING").astype(str))
    n = ct.to_numpy().sum()
    if n == 0 or ct.shape[0] < 2 or ct.shape[1] < 2:
        return 0.0
    chi2 = chi2_contingency(ct, correction=False)[0]
    phi2 = chi2 / n
    r, k = ct.shape
    phi2_c = max(0.0, phi2 - ((k - 1) * (r - 1)) / max(1, n - 1))
    r_c = r - ((r - 1) ** 2) / max(1, n - 1)
    k_c = k - ((k - 1) ** 2) / max(1, n - 1)
    denom = min(k_c - 1, r_c - 1)
    return float(np.sqrt(phi2_c / denom)) if denom > 0 else 0.0


def corr_ratio_eta(cat: pd.Series, val: pd.Series) -> float:
    tmp = pd.DataFrame({"c": cat.fillna("MISSING").astype(str), "v": pd.to_numeric(val, errors="coerce")}).dropna()
    if len(tmp) < 2 or tmp["v"].var() == 0:
        return 0.0
    gm = tmp["v"].mean()
    sst = ((tmp["v"] - gm) ** 2).sum()
    if sst == 0:
        return 0.0
    ssb = sum(len(g) * ((g["v"].mean() - gm) ** 2) for _, g in tmp.groupby("c"))
    return float(np.sqrt(np.clip(ssb / sst, 0.0, 1.0)))


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, metric_fn, n_boot: int = 1000, seed: int = 42):
    rng = np.random.default_rng(seed)
    n = len(y_true)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        vals.append(metric_fn(y_true[idx], y_pred[idx]))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


def generate_dataset_and_feature_figures(dev_b: pd.DataFrame, test_b: pd.DataFrame, smote_df: pd.DataFrame, dev_a: pd.DataFrame, test_a: pd.DataFrame):
    # 01. Original Class Distribution
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)
    a_counts = pd.concat([dev_a, test_a])["label_binary"].value_counts().sort_index()
    b_counts = pd.concat([dev_b, test_b])["target"].value_counts().sort_index()
    axes[0].bar(["Irrelevant (0)", "Relevant (1)"], [a_counts[0], a_counts[1]], color=["#d95f02", "#1b9e77"])
    axes[0].set_title("Part A: Deduplicated Interview Benchmark (N=1,266)")
    axes[0].set_ylabel("Record Count")
    for i, v in enumerate([a_counts[0], a_counts[1]]):
        axes[0].text(i, v + 12, str(v), ha="center", fontweight="bold")
    axes[1].bar(["Ineligible (0)", "Eligible (1)"], [b_counts[0], b_counts[1]], color=["#7570b3", "#2b5c8f"])
    axes[1].set_title("Part B: Authentic Patient Eligibility (N=415)")
    for i, v in enumerate([b_counts[0], b_counts[1]]):
        axes[1].text(i, v + 5, str(v), ha="center", fontweight="bold")
    plt.suptitle("OFPHIL Pipeline 2 — Original Supervised Class Distributions", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "01_original_class_distribution_300dpi.png", dpi=300)
    plt.close()

    # 02. Before-and-After SMOTENC Class Distribution (per fold)
    fig, ax = plt.subplots(figsize=(11, 5), dpi=300)
    x = np.arange(len(smote_df))
    w = 0.25
    ax.bar(x - w, smote_df["auth_eligible"], w, label="Authentic Eligible (Train)", color="#2b5c8f")
    ax.bar(x, smote_df["auth_ineligible"], w, label="Authentic Ineligible (Before SMOTENC)", color="#7570b3")
    ax.bar(x + w, smote_df["after_ineligible"], w, label="Ineligible After SMOTENC (1:1)", color="#1b9e77")
    ax.set_xticks(x)
    ax.set_xticklabels([f"Fold {f}" for f in smote_df["fold"]])
    ax.set_ylabel("Training Fold Record Count")
    ax.set_title("Part B: Before-and-After SMOTENC (1:1) Class Distribution per Training Fold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "02_smotenc_before_after_distribution_300dpi.png", dpi=300)
    plt.close()

    # 03. Dataset Partition Distribution
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
    labels = ["Part A (Interview v2)", "Part B (Authentic Eligibility)"]
    dev_n = [len(dev_a), len(dev_b)]
    test_n = [len(test_a), len(test_b)]
    x = np.arange(len(labels))
    ax.bar(x - 0.18, dev_n, 0.35, label="Development (10-Fold CV)", color="#2b5c8f")
    ax.bar(x + 0.18, test_n, 0.35, label="Locked Test Set", color="#d95f02")
    for i in range(len(labels)):
        ax.text(i - 0.18, dev_n[i] + 15, str(dev_n[i]), ha="center", fontweight="bold")
        ax.text(i + 0.18, test_n[i] + 15, str(test_n[i]), ha="center", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Records")
    ax.set_title("OFPHIL Pipeline 2 — Development vs. Locked Test Partitions")
    ax.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / "03_dataset_partition_distribution_300dpi.png", dpi=300)
    plt.close()

    # 04. Missing-Value Analysis (16 features, dev pre-SMOTENC)
    miss_rows = []
    for c in ALL_COLS:
        nm = int(dev_b[c].isna().sum()) if c in NUM_COLS else int((dev_b[c].isna() | (dev_b[c].astype(str) == "MISSING")).sum())
        miss_rows.append({"feature": c, "missing_pct": round(100.0 * nm / len(dev_b), 2), "missing_count": nm})
    mdf = pd.DataFrame(miss_rows).sort_values("missing_pct", ascending=False)
    mdf.to_csv(MET_DIR / "part_b_16feat_missing_values.csv", index=False)
    plt.figure(figsize=(9.5, 6), dpi=300)
    plt.barh(mdf["feature"][::-1], mdf["missing_pct"][::-1], color="#6a51a3")
    plt.xlabel("Missing Percentage (%) in Authentic Dev Set (N=332)")
    plt.title("Part B (16 Predictors): Missing-Value Analysis (Pre-Imputation)")
    plt.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "04_missing_value_analysis_16feat_300dpi.png", dpi=300)
    plt.close()

    # 05. Feature-to-Target Association (16 features, dev pre-SMOTENC)
    trows = []
    y = dev_b["target"].astype(int)
    for c in NUM_COLS:
        v = dev_b[[c, "target"]].dropna()
        rho, p = spearmanr(v[c], v["target"])
        trows.append({"feature": c, "type": "numerical", "association": round(abs(float(rho)), 4), "signed": round(float(rho), 4), "p_value": round(float(p), 6)})
    for c in CAT_COLS:
        cv = cramers_v(dev_b[c], y)
        trows.append({"feature": c, "type": "categorical", "association": round(cv, 4), "signed": round(cv, 4), "p_value": None})
    tdf = pd.DataFrame(trows).sort_values("association", ascending=False)
    tdf.to_csv(MET_DIR / "part_b_16feat_target_association.csv", index=False)
    plt.figure(figsize=(9.5, 6), dpi=300)
    cols = ["#2b5c8f" if t == "categorical" else "#d95f02" for t in tdf["type"]]
    plt.barh(tdf["feature"][::-1], tdf["association"][::-1], color=cols[::-1])
    plt.xlabel("Association Strength with Eligibility Target [0, 1] (Cramer's V / |Spearman rho|)")
    plt.title("Part B (16 Predictors): Feature-to-Target Association (Authentic Dev N=332)")
    plt.xlim(0, 1.0)
    plt.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "05_feature_to_target_association_16feat_300dpi.png", dpi=300)
    plt.close()

    # 06. 6x6 Numerical Correlation Matrix (Spearman)
    num_corr = dev_b[NUM_COLS].apply(pd.to_numeric, errors="coerce").corr(method="spearman")
    num_corr.to_csv(MET_DIR / "numerical_6x6_spearman.csv")
    plt.figure(figsize=(8.5, 7), dpi=300)
    sns.heatmap(num_corr, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, center=0, square=True, linewidths=0.5, cbar_kws={"label": "Spearman rho"})
    plt.title("Part B: 6x6 Numerical Feature Correlation Matrix (Spearman, Dev N=332)")
    plt.xticks(rotation=35, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "06_numerical_6x6_spearman_300dpi.png", dpi=300)
    plt.close()

    # 07. 10x10 Categorical Association Matrix (Bias-Corrected Cramer's V)
    cat_mat = pd.DataFrame(np.eye(len(CAT_COLS)), index=CAT_COLS, columns=CAT_COLS)
    for i, c1 in enumerate(CAT_COLS):
        for j in range(i + 1, len(CAT_COLS)):
            c2 = CAT_COLS[j]
            val = cramers_v(dev_b[c1], dev_b[c2])
            cat_mat.loc[c1, c2] = val
            cat_mat.loc[c2, c1] = val
    cat_mat.to_csv(MET_DIR / "categorical_10x10_cramers_v.csv")
    plt.figure(figsize=(10.5, 9), dpi=300)
    sns.heatmap(cat_mat, annot=True, fmt=".2f", cmap="YlGnBu", vmin=0, vmax=1, square=True, linewidths=0.5, cbar_kws={"label": "Bias-Corrected Cramer's V"})
    plt.title("Part B: 10x10 Categorical Feature Association Matrix (Cramer's V, Dev N=332)")
    plt.xticks(rotation=40, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "07_categorical_10x10_cramers_v_300dpi.png", dpi=300)
    plt.close()

    # 08. 16x16 Mixed-Type Feature Association Matrix
    mix_mat = pd.DataFrame(np.eye(len(ALL_COLS)), index=ALL_COLS, columns=ALL_COLS)
    for i, c1 in enumerate(ALL_COLS):
        for j in range(i + 1, len(ALL_COLS)):
            c2 = ALL_COLS[j]
            if c1 in NUM_COLS and c2 in NUM_COLS:
                val = abs(float(num_corr.loc[c1, c2]))
            elif c1 in CAT_COLS and c2 in CAT_COLS:
                val = float(cat_mat.loc[c1, c2])
            elif c1 in CAT_COLS and c2 in NUM_COLS:
                val = corr_ratio_eta(dev_b[c1], dev_b[c2])
            else:
                val = corr_ratio_eta(dev_b[c2], dev_b[c1])
            mix_mat.loc[c1, c2] = val
            mix_mat.loc[c2, c1] = val
    mix_mat.to_csv(MET_DIR / "mixed_16x16_association.csv")
    plt.figure(figsize=(13.5, 11.5), dpi=300)
    sns.heatmap(mix_mat, annot=True, fmt=".2f", annot_kws={"size": 7.5}, cmap="viridis", vmin=0, vmax=1, square=True, linewidths=0.4, cbar_kws={"label": "Association [0,1] (|Spearman| / Cramer's V / Eta)"})
    plt.title("Part B: 16x16 Mixed-Type Feature Association Matrix (Non-Pearson, Authentic Dev N=332)")
    plt.xticks(rotation=45, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "08_mixed_16x16_association_300dpi.png", dpi=300)
    plt.close()


def generate_part_a_figures(a_sum: dict, a_test: pd.DataFrame, a_loss: pd.DataFrame):
    # 10. Training and validation loss
    ep_agg = a_loss.groupby("epoch")[["train_loss", "val_loss"]].agg(["mean", "std"])
    plt.figure(figsize=(7.5, 5), dpi=300)
    eps = ep_agg.index.to_numpy()
    plt.errorbar(eps, ep_agg[("train_loss", "mean")], yerr=ep_agg[("train_loss", "std")], marker="o", label="Train Loss (10-fold mean ± SD)", lw=2)
    plt.errorbar(eps, ep_agg[("val_loss", "mean")], yerr=ep_agg[("val_loss", "std")], marker="s", label="Val Loss (10-fold mean ± SD)", lw=2)
    plt.xticks(eps)
    plt.xlabel("Epoch")
    plt.ylabel("Cosine Similarity MSE Loss")
    plt.title("Part A (SBERT): Training & Validation Loss Across 10 CV Folds")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "10_part_a_sbert_train_val_loss_300dpi.png", dpi=300)
    plt.close()

    # 11. Overall Confusion Matrix
    cm = confusion_matrix(a_test["y_true"], a_test["y_pred"], labels=[0, 1])
    plt.figure(figsize=(5.5, 4.8), dpi=300)
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=["Irrelevant", "Relevant"], yticklabels=["Irrelevant", "Relevant"])
    plt.xlabel("Predicted Label")
    plt.ylabel("True Label")
    plt.title("Part A (SBERT+RF): Overall Confusion Matrix (Locked Test N=253)")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "11_part_a_confusion_matrix_overall_300dpi.png", dpi=300)
    plt.close()

    # 12. Individual Confusion Matrices for the 5 Approved Interview Indicators
    indicators = sorted(a_test["indicator_group"].unique())
    fig, axes = plt.subplots(1, len(indicators), figsize=(3.6 * len(indicators), 3.6), dpi=300)
    if len(indicators) == 1:
        axes = [axes]
    for ax, ind in zip(axes, indicators):
        sub = a_test[a_test["indicator_group"] == ind]
        cmi = confusion_matrix(sub["y_true"], sub["y_pred"], labels=[0, 1])
        sns.heatmap(cmi, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax, xticklabels=["Irrel", "Rel"], yticklabels=["Irrel", "Rel"])
        ax.set_title(f"{ind}\n(n={len(sub)}, acc={accuracy_score(sub['y_true'], sub['y_pred']):.2f})", fontsize=8.5)
        ax.set_xlabel("Pred")
        ax.set_ylabel("True")
    plt.suptitle("Part A (SBERT+RF): Confusion Matrices by Approved Interview Indicator", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "12_part_a_confusion_matrices_5_indicators_300dpi.png", dpi=300)
    plt.close()

    # 13. ROC Curve
    fpr, tpr, _ = roc_curve(a_test["y_true"], a_test["y_prob"])
    plt.figure(figsize=(6, 5), dpi=300)
    plt.plot(fpr, tpr, lw=2, color="#1b9e77", label=f"SBERT+RF (AUC = {roc_auc_score(a_test['y_true'], a_test['y_prob']):.4f})")
    plt.plot([0, 1], [0, 1], "k--", lw=1)
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("Part A (SBERT+RF): ROC Curve (Leakage-Corrected Locked Test)")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "13_part_a_roc_curve_300dpi.png", dpi=300)
    plt.close()

    # 14. PR Curve
    prec, rec, _ = precision_recall_curve(a_test["y_true"], a_test["y_prob"])
    plt.figure(figsize=(6, 5), dpi=300)
    plt.plot(rec, prec, lw=2, color="#2b5c8f", label=f"SBERT+RF (PR-AUC = {average_precision_score(a_test['y_true'], a_test['y_prob']):.4f})")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Part A (SBERT+RF): Precision-Recall Curve (Locked Test)")
    plt.legend(loc="lower left")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "14_part_a_pr_curve_300dpi.png", dpi=300)
    plt.close()

    # 15. Cross-validation performance
    fdf = pd.DataFrame(a_sum["cv_folds"])
    plt.figure(figsize=(8.5, 4.8), dpi=300)
    plt.plot(fdf["fold"], fdf["accuracy"], "o-", label="Accuracy", lw=2)
    plt.plot(fdf["fold"], fdf["f1_binary"], "s-", label="F1-Score", lw=2)
    plt.plot(fdf["fold"], fdf["roc_auc"], "^-", label="ROC-AUC", lw=2)
    plt.xticks(fdf["fold"])
    plt.ylim(0.5, 1.03)
    plt.xlabel("CV Fold")
    plt.ylabel("Score")
    plt.title("Part A (SBERT+RF): 10-Fold Stratified Group CV Performance")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "15_part_a_cv_performance_300dpi.png", dpi=300)
    plt.close()

    # 16. Language-level performance
    lang_rows = []
    for lang, g in a_test.groupby("language"):
        lang_rows.append({
            "language": lang, "n": len(g),
            "accuracy": round(float(accuracy_score(g["y_true"], g["y_pred"])), 4),
            "f1": round(float(f1_score(g["y_true"], g["y_pred"], zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(g["y_true"], g["y_prob"])), 4) if g["y_true"].nunique() > 1 else None,
        })
    ldf = pd.DataFrame(lang_rows)
    ldf.to_csv(MET_DIR / "part_a_language_performance.csv", index=False)
    x = np.arange(len(ldf))
    w = 0.25
    plt.figure(figsize=(7.5, 4.8), dpi=300)
    plt.bar(x - w, ldf["accuracy"], w, label="Accuracy", color="#2b5c8f")
    plt.bar(x, ldf["f1"], w, label="F1-Score", color="#1b9e77")
    plt.bar(x + w, ldf["roc_auc"].fillna(0), w, label="ROC-AUC", color="#d95f02")
    plt.xticks(x, [f"{r['language']}\n(n={r['n']})" for _, r in ldf.iterrows()])
    plt.ylim(0, 1.08)
    plt.ylabel("Score")
    plt.title("Part A (SBERT+RF): Language-Level Performance (Locked Test)")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "16_part_a_language_performance_300dpi.png", dpi=300)
    plt.close()


def generate_part_b_figures(b_sum: dict, b_test: pd.DataFrame, dev_b: pd.DataFrame, test_b: pd.DataFrame):
    models = [("CatBoost", "p_catboost", "pred_catboost"), ("EBM", "p_ebm", "pred_ebm"), ("Soft-Voting Ensemble", "p_ensemble", "pred_ensemble")]

    # 17. Individual Confusion Matrices
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), dpi=300)
    for ax, (name, _, pred_c) in zip(axes, models):
        cm = confusion_matrix(b_test["y_true"], b_test[pred_c], labels=[0, 1])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax, xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"])
        ax.set_title(f"{name}\n(Acc={accuracy_score(b_test['y_true'], b_test[pred_c]):.4f})")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
    plt.suptitle("Part B (16 Predictors, SMOTENC): Confusion Matrices (Locked Test N=83)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "17_part_b_confusion_matrices_all3_300dpi.png", dpi=300)
    plt.close()

    # 18. Normalized Confusion Matrices
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), dpi=300)
    for ax, (name, _, pred_c) in zip(axes, models):
        cm = confusion_matrix(b_test["y_true"], b_test[pred_c], labels=[0, 1], normalize="true")
        sns.heatmap(cm, annot=True, fmt=".2%", cmap="Greens", cbar=False, ax=ax, vmin=0, vmax=1, xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"])
        ax.set_title(f"{name} (Normalized)")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
    plt.suptitle("Part B: Row-Normalized Confusion Matrices (Locked Test N=83)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "18_part_b_normalized_confusion_matrices_all3_300dpi.png", dpi=300)
    plt.close()

    # 19. ROC Curves
    plt.figure(figsize=(6.5, 5.2), dpi=300)
    for name, prob_c, _ in models:
        fpr, tpr, _ = roc_curve(b_test["y_true"], b_test[prob_c])
        plt.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {roc_auc_score(b_test['y_true'], b_test[prob_c]):.4f})")
    plt.plot([0, 1], [0, 1], "k--", lw=1)
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("Part B (16 Predictors): ROC Curves (Locked Test N=83)")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "19_part_b_roc_curves_300dpi.png", dpi=300)
    plt.close()

    # 20. PR Curves
    plt.figure(figsize=(6.5, 5.2), dpi=300)
    for name, prob_c, _ in models:
        prec, rec, _ = precision_recall_curve(b_test["y_true"], b_test[prob_c])
        plt.plot(rec, prec, lw=2, label=f"{name} (PR-AUC = {average_precision_score(b_test['y_true'], b_test[prob_c]):.4f})")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("Part B (16 Predictors): Precision-Recall Curves (Locked Test N=83)")
    plt.legend(loc="lower left")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "20_part_b_pr_curves_300dpi.png", dpi=300)
    plt.close()

    # 21. Cross-Validation Performance
    folds = [f["fold"] for f in b_sum["cv_folds"]]
    plt.figure(figsize=(8.5, 5), dpi=300)
    plt.plot(folds, [f["catboost"]["roc_auc"] for f in b_sum["cv_folds"]], "o-", label="CatBoost ROC-AUC", lw=2)
    plt.plot(folds, [f["ebm"]["roc_auc"] for f in b_sum["cv_folds"]], "s-", label="EBM ROC-AUC", lw=2)
    plt.plot(folds, [f["ensemble"]["roc_auc"] for f in b_sum["cv_folds"]], "^-", label="Ensemble ROC-AUC", lw=2.5)
    plt.xticks(folds)
    plt.ylim(0.7, 1.03)
    plt.xlabel("CV Fold")
    plt.ylabel("ROC-AUC")
    plt.title("Part B (16 Predictors, SMOTENC): 10-Fold Group CV ROC-AUC")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "21_part_b_cv_performance_300dpi.png", dpi=300)
    plt.close()

    # 22. Model Performance Comparison
    metrics_list = ["accuracy", "balanced_accuracy", "f1_binary", "sensitivity", "specificity", "roc_auc"]
    x = np.arange(len(metrics_list))
    w = 0.25
    plt.figure(figsize=(10, 5), dpi=300)
    for idx, (mkey, label) in enumerate([("catboost", "CatBoost"), ("ebm", "EBM"), ("ensemble", "Soft-Voting Ensemble")]):
        vals = [b_sum["locked_test"][mkey][k] for k in metrics_list]
        plt.bar(x + (idx - 1) * w, vals, w, label=label)
    plt.xticks(x, ["Accuracy", "Bal. Acc", "F1", "Sensitivity", "Specificity", "ROC-AUC"])
    plt.ylim(0.5, 1.05)
    plt.ylabel("Locked Test Score")
    plt.title("Part B (16 Predictors): Locked Test Model Performance Comparison")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "22_part_b_model_comparison_300dpi.png", dpi=300)
    plt.close()

    # 23. Learning Curves (Dev subsets 25%, 50%, 75%, 100% -> Evaluated on Dev Fold 0)
    tr0 = dev_b[dev_b["cv_fold"] != 0].reset_index(drop=True)
    va0 = dev_b[dev_b["cv_fold"] == 0].reset_index(drop=True)
    prep = joblib.load(PART_B_MODEL / "preprocessor_official.joblib")
    meds = prep["medians"]
    def prep_df(d):
        X = d[ALL_COLS].copy()
        for c in NUM_COLS:
            X[c] = pd.to_numeric(X[c], errors="coerce").fillna(meds[c]).astype(float)
        for c in CAT_COLS:
            X[c] = X[c].fillna("MISSING").astype(str)
        return X
    X_tr0, y_tr0 = prep_df(tr0), tr0["target"].to_numpy()
    X_va0, y_va0 = prep_df(va0), va0["target"].to_numpy()
    fracs = [0.25, 0.5, 0.75, 1.0]
    lc_tr, lc_va = [], []
    for fr in fracs:
        n_sub = max(30, int(len(X_tr0) * fr))
        cb_lc = CatBoostClassifier(iterations=200, learning_rate=0.05, depth=6, random_seed=42, verbose=0)
        cb_lc.fit(X_tr0.iloc[:n_sub], y_tr0[:n_sub], cat_features=CAT_COLS)
        lc_tr.append(roc_auc_score(y_tr0[:n_sub], cb_lc.predict_proba(X_tr0.iloc[:n_sub])[:, 1]))
        lc_va.append(roc_auc_score(y_va0, cb_lc.predict_proba(X_va0)[:, 1]))
    plt.figure(figsize=(7, 4.8), dpi=300)
    plt.plot([int(len(X_tr0) * f) for f in fracs], lc_tr, "o-", label="Training ROC-AUC", lw=2)
    plt.plot([int(len(X_tr0) * f) for f in fracs], lc_va, "s-", label="Validation ROC-AUC", lw=2)
    plt.xlabel("Training Sample Size")
    plt.ylabel("ROC-AUC")
    plt.title("Part B (CatBoost, 16 Predictors): Learning Curve (Dev Fold 0)")
    plt.ylim(0.7, 1.03)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "23_part_b_learning_curves_300dpi.png", dpi=300)
    plt.close()

    # 24. Calibration Curves
    plt.figure(figsize=(6.5, 5.2), dpi=300)
    for name, prob_c, _ in models:
        pt, pp = calibration_curve(b_test["y_true"], b_test[prob_c], n_bins=6, strategy="quantile")
        plt.plot(pp, pt, "s-", lw=2, label=name)
    plt.plot([0, 1], [0, 1], "k--", label="Perfectly calibrated")
    plt.xlabel("Mean Predicted Probability")
    plt.ylabel("Fraction of Positives")
    plt.title("Part B: Calibration Curves (Locked Test N=83)")
    plt.legend(loc="upper left")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "24_part_b_calibration_curves_300dpi.png", dpi=300)
    plt.close()

    # Load final CatBoost & EBM for SHAP, Feature Importance (09, 25, 26, 27, 28)
    cb_model = CatBoostClassifier()
    cb_model.load_model(str(PART_B_MODEL / "catboost_official.cbm"))
    ebm_model = joblib.load(PART_B_MODEL / "ebm_official.joblib")
    X_test_prep = prep_df(test_b)

    # 09. Individual feature importance covering all 16 predictors (CatBoost + EBM normalized side-by-side)
    cb_imp = cb_model.get_feature_importance()
    cb_imp_norm = cb_imp / (cb_imp.sum() + 1e-9)
    ebm_exp = ebm_model.explain_global()
    ebm_data = ebm_exp.data()
    ebm_map = {n: float(s) for n, s in zip(ebm_data["names"], ebm_data["scores"]) if n in ALL_COLS}
    ebm_raw = np.array([ebm_map.get(c, 0.0) for c in ALL_COLS])
    ebm_norm = ebm_raw / (ebm_raw.sum() + 1e-9)
    imp_df = pd.DataFrame({"feature": ALL_COLS, "catboost_norm": cb_imp_norm, "ebm_norm": ebm_norm})
    imp_df["mean_imp"] = 0.5 * (imp_df["catboost_norm"] + imp_df["ebm_norm"])
    imp_df = imp_df.sort_values("mean_imp", ascending=True)
    imp_df.to_csv(MET_DIR / "part_b_16feat_feature_importance.csv", index=False)

    y_pos = np.arange(len(imp_df))
    plt.figure(figsize=(10, 6.8), dpi=300)
    plt.barh(y_pos - 0.18, imp_df["catboost_norm"], 0.35, label="CatBoost (Normalized)", color="#2b5c8f")
    plt.barh(y_pos + 0.18, imp_df["ebm_norm"], 0.35, label="EBM (Normalized)", color="#1b9e77")
    plt.yticks(y_pos, imp_df["feature"])
    plt.xlabel("Normalized Relative Feature Importance")
    plt.title("Part B: Individual Feature Importance Across All 16 Predictors")
    plt.legend()
    plt.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "09_individual_feature_importance_16feat_300dpi.png", dpi=300)
    plt.close()

    # 25 & 26. CatBoost SHAP feature importance & SHAP summary plot
    pool_test = Pool(X_test_prep, cat_features=CAT_COLS)
    shap_vals = cb_model.get_feature_importance(pool_test, type="ShapValues")[:, :-1]
    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    sdf = pd.DataFrame({"feature": ALL_COLS, "mean_abs_shap": mean_abs_shap}).sort_values("mean_abs_shap", ascending=True)
    plt.figure(figsize=(9.5, 6.2), dpi=300)
    plt.barh(sdf["feature"], sdf["mean_abs_shap"], color="#d95f02")
    plt.xlabel("Mean |SHAP Value| (Impact on Log-Odds)")
    plt.title("Part B (CatBoost): SHAP Feature Importance (All 16 Predictors)")
    plt.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "25_part_b_catboost_shap_importance_300dpi.png", dpi=300)
    plt.close()

    # SHAP beeswarm / summary (encode categoricals as ordinal codes for color display)
    X_disp = X_test_prep.copy()
    for c in CAT_COLS:
        X_disp[c] = X_disp[c].astype("category").cat.codes
    plt.figure(figsize=(10, 6.5), dpi=300)
    shap.summary_plot(shap_vals, X_disp, feature_names=ALL_COLS, show=False, max_display=16)
    plt.title("Part B (CatBoost): SHAP Summary Plot (Locked Test N=83)")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "26_part_b_catboost_shap_summary_300dpi.png", dpi=300)
    plt.close()

    # 27. EBM Feature Importance
    ebm_df = pd.DataFrame({"feature": ALL_COLS, "ebm_score": ebm_raw}).sort_values("ebm_score", ascending=True)
    plt.figure(figsize=(9.5, 6.2), dpi=300)
    plt.barh(ebm_df["feature"], ebm_df["ebm_score"], color="#1b9e77")
    plt.xlabel("EBM Mean Absolute Score (Log-Odds Contribution)")
    plt.title("Part B (EBM): Global Feature Importance (All 16 Predictors)")
    plt.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "27_part_b_ebm_feature_importance_300dpi.png", dpi=300)
    plt.close()

    # 28. EBM Individual Feature Effect Plots (Top 6 predictors)
    top6 = ebm_df.tail(6)["feature"].tolist()[::-1]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), dpi=300)
    for ax, feat in zip(axes.ravel(), top6):
        idx = ebm_data["names"].index(feat)
        fdata = ebm_exp.data(idx)
        names_x = fdata["names"]
        scores_y = fdata["scores"]
        if feat in NUM_COLS:
            # Bin edges -> midpoints
            xs = [0.5 * (names_x[i] + names_x[i + 1]) for i in range(len(scores_y))]
            ax.step(xs, scores_y, where="mid", color="#2b5c8f", lw=2)
            ax.axhline(0, color="gray", linestyle="--", lw=0.8)
            ax.set_xlabel(feat)
        else:
            xs = [str(n)[:16] for n in names_x[:len(scores_y)]]
            ax.barh(xs, scores_y[:len(xs)], color="#1b9e77")
            ax.axvline(0, color="gray", linestyle="--", lw=0.8)
            ax.tick_params(axis="y", labelsize=7)
        ax.set_title(f"EBM Effect: {feat}", fontsize=9.5)
        ax.set_ylabel("Log-Odds Effect")
    plt.suptitle("Part B (EBM): Top 6 Individual Feature Effect Plots", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "28_part_b_ebm_feature_effects_300dpi.png", dpi=300)
    plt.close()

    # 29. Subgroup Error & Fairness Analysis (by employment_status, assistance_type, sex if available)
    sub_df = test_b.copy()
    sub_df["y_true"] = b_test["y_true"].values
    sub_df["y_pred"] = b_test["pred_ensemble"].values
    sg_rows = []
    for col in ["employment_status", "assistance_type", "diagnosis_severity"]:
        if col not in sub_df.columns:
            continue
        for val, g in sub_df.groupby(sub_df[col].fillna("MISSING")):
            if len(g) < 3:
                continue
            sg_rows.append({
                "subgroup_col": col, "subgroup_val": str(val), "n": int(len(g)),
                "accuracy": round(float(accuracy_score(g["y_true"], g["y_pred"])), 4),
                "error_rate": round(float(1.0 - accuracy_score(g["y_true"], g["y_pred"])), 4),
            })
    sg_out = pd.DataFrame(sg_rows)
    sg_out.to_csv(MET_DIR / "part_b_subgroup_fairness.csv", index=False)
    if len(sg_out) > 0:
        plt.figure(figsize=(10, 5.5), dpi=300)
        labels = [f"{r['subgroup_col']}={r['subgroup_val']} (n={r['n']})" for _, r in sg_out.iterrows()]
        plt.barh(labels[::-1], sg_out["accuracy"][::-1], color="#2b5c8f")
        plt.axvline(0.90, color="#d95f02", linestyle="--", label="90% Target")
        plt.xlabel("Ensemble Accuracy on Locked Test Subgroup")
        plt.title("Part B (Soft-Voting Ensemble): Subgroup Fairness & Accuracy Analysis")
        plt.xlim(0, 1.05)
        plt.legend()
        plt.grid(axis="x", alpha=0.3)
        plt.tight_layout()
        plt.savefig(FIG_DIR / "29_part_b_subgroup_fairness_300dpi.png", dpi=300)
        plt.close()


def main() -> None:
    for d in [FIG_DIR, MET_DIR, PRED_DIR, REP_DIR, NB_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    dev_a = pd.read_csv(PART_A_DATA / "interview_dev_10fold_v2.csv")
    test_a = pd.read_csv(PART_A_DATA / "interview_locked_test_v2.csv")
    dev_b = pd.read_csv(PART_B_DATA / "eligibility_dev_10fold_16feat.csv")
    test_b = pd.read_csv(PART_B_DATA / "eligibility_locked_test_16feat.csv")

    a_sum = json.loads((PART_A_MODEL / "training_summary.json").read_text(encoding="utf-8"))
    b_sum = json.loads((PART_B_MODEL / "training_summary.json").read_text(encoding="utf-8"))
    a_test_pred = pd.read_csv(PART_A_MODEL / "locked_test_predictions.csv")
    b_test_pred = pd.read_csv(PART_B_MODEL / "locked_test_predictions.csv")
    a_loss = pd.read_csv(PART_A_MODEL / "sbert_cv_loss_history.csv")
    smote_df = pd.read_csv(PART_B_MODEL / "smotenc_fold_distributions.csv")

    # Copy raw predictions & summaries into consolidated package
    for src, dst in [
        (PART_A_MODEL / "locked_test_predictions.csv", PRED_DIR / "part_a_locked_test_predictions.csv"),
        (PART_A_MODEL / "cv_oof_predictions.csv", PRED_DIR / "part_a_cv_oof_predictions.csv"),
        (PART_B_MODEL / "locked_test_predictions.csv", PRED_DIR / "part_b_locked_test_predictions.csv"),
        (PART_B_MODEL / "cv_oof_predictions.csv", PRED_DIR / "part_b_cv_oof_predictions.csv"),
        (PART_B_MODEL / "smotenc_fold_distributions.csv", REP_DIR / "smotenc_fold_distributions_16feat.csv"),
        (PART_A_MODEL / "training_summary.json", MET_DIR / "part_a_training_summary.json"),
        (PART_B_MODEL / "training_summary.json", MET_DIR / "part_b_training_summary.json"),
    ]:
        shutil.copy2(src, dst)

    # Compute 95% Bootstrap CIs for Locked Test Accuracy & ROC-AUC
    cis = {
        "part_a_sbert_rf": {
            "accuracy_95ci": bootstrap_ci(a_test_pred["y_true"].to_numpy(), a_test_pred["y_pred"].to_numpy(), accuracy_score),
            "roc_auc_95ci": bootstrap_ci(a_test_pred["y_true"].to_numpy(), a_test_pred["y_prob"].to_numpy(), roc_auc_score),
        },
        "part_b_catboost": {
            "accuracy_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["pred_catboost"].to_numpy(), accuracy_score),
            "roc_auc_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["p_catboost"].to_numpy(), roc_auc_score),
        },
        "part_b_ebm": {
            "accuracy_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["pred_ebm"].to_numpy(), accuracy_score),
            "roc_auc_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["p_ebm"].to_numpy(), roc_auc_score),
        },
        "part_b_ensemble": {
            "accuracy_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["pred_ensemble"].to_numpy(), accuracy_score),
            "roc_auc_95ci": bootstrap_ci(b_test_pred["y_true"].to_numpy(), b_test_pred["p_ensemble"].to_numpy(), roc_auc_score),
        },
    }
    (MET_DIR / "locked_test_95ci.json").write_text(json.dumps(cis, indent=2), encoding="utf-8")

    # Generate all 29 300-DPI figures
    generate_dataset_and_feature_figures(dev_b, test_b, smote_df, dev_a, test_a)
    generate_part_a_figures(a_sum, a_test_pred, a_loss)
    generate_part_b_figures(b_sum, b_test_pred, dev_b, test_b)

    # Save consolidated SOP 1 summary CSV table
    rows = []
    rows.append({"model": "Part A: SBERT + Random Forest (Synthetic v2)", "eval_split": "Locked Test (N=253)", **a_sum["locked_test"]})
    for k, label in [("catboost", "Part B: CatBoost (16-feat, SMOTENC)"), ("ebm", "Part B: EBM (16-feat, SMOTENC)"), ("ensemble", "Part B: Soft-Voting Ensemble (16-feat, SMOTENC)")]:
        rows.append({"model": label, "eval_split": "Locked Test (N=83)", **b_sum["locked_test"][k]})
    pd.DataFrame(rows).to_csv(MET_DIR / "chapter4_sop1_locked_test_table.csv", index=False)

    print(f"All 300 DPI figures and metrics saved to {PKG_DIR}", flush=True)


if __name__ == "__main__":
    main()
