"""
Pipeline 3 — Research-Quality Visualization Suite (22 Figures: 300 DPI PNG + Vector PDF).
All plots are generated from verified datasets, OOF predictions, and held-out test predictions.
Zero fabricated metrics. Zero Track A / Track B terminology.
"""
import json
from pathlib import Path
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve, auc, average_precision_score

from common import PROJECT_ROOT, REPORT_DIR, VIZ_DIR, encode_eligibility, get_logger, load_config, timed_stage

logger = get_logger("pipeline_3.generate_graphs")
VIZ_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "legend.fontsize": 9,
    "figure.dpi": 150,
})

PALETTE = {"CatBoost": "#1f77b4", "EBM": "#2ca02c", "Equal Soft Voting Ensemble": "#d62728"}
CAPTIONS = []


def save_fig(fig, stem: str, title: str, caption: str):
    png = VIZ_DIR / f"{stem}.png"
    pdf = VIZ_DIR / f"{stem}.pdf"
    fig.savefig(png, dpi=300, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    plt.close(fig)
    CAPTIONS.append((stem, title, caption))


def main():
    cfg = load_config()
    auth = pd.read_csv(PROJECT_ROOT / cfg["data"]["authentic_patients_csv"])
    syn_dedup = pd.read_csv(PROJECT_ROOT / cfg["data"]["synthetic_train_eligible_dedup_csv"])
    meta = json.loads((PROJECT_ROOT / cfg["data"]["split_and_schema_json"]).read_text(encoding="utf-8"))
    eval_json = json.loads((REPORT_DIR / "synthetic_augmented_ml_evaluation.json").read_text(encoding="utf-8"))
    fold_df = pd.read_csv(REPORT_DIR / "fold_level_performance_summary.csv")

    fcols, num_cols, cat_cols = meta["feature_cols"], meta["num_cols"], meta["cat_cols"]
    auth_train = auth.iloc[meta["auth_train_indices"]].copy()
    auth_test = auth.iloc[meta["auth_test_indices"]].copy()
    y_train = encode_eligibility(auth_train["eligibility"])
    y_test = encode_eligibility(auth_test["eligibility"])

    cb_oof = np.load(PROJECT_ROOT / cfg["active_models"]["catboost"]["oof_probs"])
    ebm_oof = np.load(PROJECT_ROOT / cfg["active_models"]["ebm"]["oof_probs"])
    ens_oof = 0.5 * cb_oof + 0.5 * ebm_oof

    cb_pipe = joblib.load(PROJECT_ROOT / cfg["active_models"]["catboost"]["checkpoint"])
    ebm_pipe = joblib.load(PROJECT_ROOT / cfg["active_models"]["ebm"]["checkpoint"])
    X_test = auth_test[fcols].copy()
    cb_test = cb_pipe.predict_proba(X_test)[:, 1]
    ebm_test = ebm_pipe.predict_proba(X_test)[:, 1]
    ens_test = 0.5 * cb_test + 0.5 * ebm_test

    with timed_stage(logger, "A. Dataset Visualizations (01-04)"):
        # 01 Authentic vs Synthetic Class Distribution
        fig, ax = plt.subplots(figsize=(7, 4.5))
        a_cnt = auth["eligibility"].value_counts()
        s_cnt = syn_dedup["eligibility"].value_counts()
        x = np.arange(2)
        w = 0.35
        ax.bar(x - w/2, [a_cnt.get("ELIGIBLE", 0), a_cnt.get("INELIGIBLE", 0)], w, label="Authentic (n=119)", color="#1f77b4")
        ax.bar(x + w/2, [s_cnt.get("ELIGIBLE", 0), s_cnt.get("INELIGIBLE", 0)], w, label="Deduplicated Synthetic Train-Eligible (n=658)", color="#ff7f0e")
        ax.set_xticks(x); ax.set_xticklabels(["ELIGIBLE", "INELIGIBLE"])
        ax.set_ylabel("Number of Records"); ax.set_title("Authentic vs. Synthetic Class Distribution")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "01_class_distribution_auth_vs_syn", "Authentic vs. Synthetic Class Distribution",
                 "Comparison of ELIGIBLE and INELIGIBLE counts across authentic patients (n=119) and deduplicated training-eligible synthetic records (n=658).")

        # 02 Training / Validation / Test Composition
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        labels = ["Synthetic-Augmented\nTraining Pool", "Authentic-Only\nValidation (10-Fold CV)", "Authentic-Only\nHeld-Out Test"]
        auth_vals = [95, 95, 24]
        syn_vals = [658, 0, 0]
        ax.bar(labels, auth_vals, label="Authentic Records", color="#1f77b4")
        ax.bar(labels, syn_vals, bottom=auth_vals, label="Deduplicated Synthetic Records", color="#ff7f0e")
        ax.set_ylabel("Records"); ax.set_title("Dataset Composition Across Experiment Roles")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "02_training_dataset_composition", "Dataset Composition Across Experiment Roles",
                 "Synthetic records are strictly confined to training folds; validation and held-out test sets remain 100% authentic.")

        # 03 Numerical Feature Distributions (top 4 numerical features)
        top_nums = [c for c in num_cols if c in auth.columns][:4]
        fig, axes = plt.subplots(2, 2, figsize=(10, 7))
        for ax, col in zip(axes.flat, top_nums):
            sns.kdeplot(pd.to_numeric(auth[col], errors="coerce").dropna(), ax=ax, label="Authentic", fill=True, alpha=0.35)
            sns.kdeplot(pd.to_numeric(syn_dedup[col], errors="coerce").dropna(), ax=ax, label="Synthetic (Dedup)", fill=True, alpha=0.35)
            ax.set_title(col); ax.legend(fontsize=8); ax.grid(alpha=0.25)
        fig.suptitle("Numerical Feature Distributions: Authentic vs. Synthetic", fontweight="bold")
        fig.tight_layout()
        save_fig(fig, "03_numerical_feature_distributions", "Numerical Feature Distributions",
                 "Kernel density estimates comparing key numerical predictors between authentic and deduplicated synthetic training records.")

        # 04 Categorical Feature Distributions (top 2 meaningful categoricals)
        top_cats = [c for c in cat_cols if c in auth.columns and 2 <= auth[c].nunique() <= 8][:2]
        fig, axes = plt.subplots(1, len(top_cats), figsize=(11, 4.2))
        if len(top_cats) == 1:
            axes = [axes]
        for ax, col in zip(axes, top_cats):
            vc_a = auth[col].fillna("Missing").value_counts(normalize=True)
            vc_s = syn_dedup[col].fillna("Missing").value_counts(normalize=True)
            cats = sorted(set(vc_a.index) | set(vc_s.index))[:6]
            xi = np.arange(len(cats))
            ax.bar(xi - 0.18, [vc_a.get(k, 0) for k in cats], 0.35, label="Authentic")
            ax.bar(xi + 0.18, [vc_s.get(k, 0) for k in cats], 0.35, label="Synthetic")
            ax.set_xticks(xi); ax.set_xticklabels([str(k)[:14] for k in cats], rotation=25, ha="right")
            ax.set_ylabel("Proportion"); ax.set_title(col); ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.25)
        fig.suptitle("Selected Categorical Feature Distributions", fontweight="bold")
        fig.tight_layout()
        save_fig(fig, "04_categorical_feature_distributions", "Selected Categorical Feature Distributions",
                 "Normalized category proportions comparing authentic patients and deduplicated synthetic training records.")

    with timed_stage(logger, "B. Model Performance Visualizations (05-10)"):
        models_map = [("CatBoost", "CatBoost"), ("EBM", "EBM"), ("Equal_Soft_Voting_Ensemble", "Equal Soft Voting Ensemble")]
        names = [m[1] for m in models_map]
        cv_ms = eval_json["stratified_group_cv_mean_std"]
        oof = eval_json["stratified_group_cv_oof"]
        tst = eval_json["authentic_only_held_out_test"]

        # 05 CV Macro-F1 Comparison
        fig, ax = plt.subplots(figsize=(7, 4.5))
        means = [cv_ms[k]["macro_f1"]["mean"] for k, _ in models_map]
        stds = [cv_ms[k]["macro_f1"]["std"] for k, _ in models_map]
        ax.bar(names, means, yerr=stds, capsize=6, color=[PALETTE[n] for n in names], alpha=0.85)
        ax.set_ylim(0.7, 1.05); ax.set_ylabel("Macro-F1"); ax.set_title("10-Fold Stratified Group CV Macro-F1 (Mean ± Std)")
        ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "05_cv_macro_f1_comparison", "Cross-Validation Macro-F1 Comparison",
                 "Mean and standard deviation of Macro-F1 across 10 authentic-only validation folds.")

        # 06 CV Accuracy Comparison
        fig, ax = plt.subplots(figsize=(7, 4.5))
        means = [cv_ms[k]["accuracy"]["mean"] for k, _ in models_map]
        stds = [cv_ms[k]["accuracy"]["std"] for k, _ in models_map]
        ax.bar(names, means, yerr=stds, capsize=6, color=[PALETTE[n] for n in names], alpha=0.85)
        ax.set_ylim(0.7, 1.05); ax.set_ylabel("Accuracy"); ax.set_title("10-Fold Stratified Group CV Accuracy (Mean ± Std)")
        ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "06_cv_accuracy_comparison", "Cross-Validation Accuracy Comparison",
                 "Mean and standard deviation of accuracy across 10 authentic-only validation folds.")

        # 07 ROC-AUC Comparison (OOF vs Held-Out Test, clearly separated)
        fig, ax = plt.subplots(figsize=(8, 4.5))
        x = np.arange(len(names)); w = 0.35
        ax.bar(x - w/2, [oof[k]["roc_auc"] for k, _ in models_map], w, label="OOF Validation (n=95)", color="#1f77b4")
        ax.bar(x + w/2, [tst[k]["roc_auc"] for k, _ in models_map], w, label="Authentic-Only Held-Out Test (n=24)", color="#2ca02c")
        ax.set_xticks(x); ax.set_xticklabels(names); ax.set_ylim(0.85, 1.03)
        ax.set_ylabel("ROC-AUC"); ax.set_title("ROC-AUC Comparison: OOF Validation vs. Held-Out Test")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "07_roc_auc_comparison", "ROC-AUC Comparison (OOF vs. Held-Out Test)",
                 "Side-by-side ROC-AUC showing Out-of-Fold authentic validation (n=95) separately from Authentic-Only Held-Out Test (n=24).")

        # 08 Per-Model Metric Comparison (OOF)
        fig, ax = plt.subplots(figsize=(8.5, 4.5))
        metrics = ["accuracy", "macro_f1", "roc_auc", "pr_auc"]
        x = np.arange(len(metrics)); w = 0.25
        for i, (k, n) in enumerate(models_map):
            ax.bar(x + (i - 1) * w, [oof[k][m] for m in metrics], w, label=n, color=PALETTE[n])
        ax.set_xticks(x); ax.set_xticklabels(["Accuracy", "Macro-F1", "ROC-AUC", "PR-AUC"])
        ax.set_ylim(0.8, 1.02); ax.set_ylabel("Score"); ax.set_title("Out-of-Fold Multi-Metric Comparison (n=95)")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "08_per_model_metric_comparison", "Per-Model OOF Multi-Metric Comparison",
                 "Out-of-fold Accuracy, Macro-F1, ROC-AUC, and PR-AUC across all three active models.")

        # 09 Fold-Level Macro-F1 Distribution
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        plot_df = fold_df.copy()
        plot_df["model"] = plot_df["model"].replace({"Equal_Soft_Voting_Ensemble": "Equal Soft Voting Ensemble"})
        sns.boxplot(data=plot_df, x="model", y="macro_f1", ax=ax, palette=PALETTE)
        sns.stripplot(data=plot_df, x="model", y="macro_f1", ax=ax, color="black", size=5, alpha=0.6)
        ax.set_ylim(0.6, 1.05); ax.set_xlabel(""); ax.set_ylabel("Macro-F1")
        ax.set_title("Fold-Level Macro-F1 Distribution (10-Fold Stratified Group CV)")
        ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "09_fold_level_macro_f1_distribution", "Fold-Level Macro-F1 Distribution",
                 "Distribution of fold-level Macro-F1 scores across the 10 authentic-only validation folds.")

        # 10 Fold-Level Performance Variability
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for k, n in models_map:
            sub = fold_df[fold_df["model"] == k].sort_values("fold")
            ax.plot(sub["fold"], sub["macro_f1"], marker="o", label=n, color=PALETTE[n])
        ax.set_xticks(range(1, 11)); ax.set_ylim(0.6, 1.05)
        ax.set_xlabel("Fold"); ax.set_ylabel("Macro-F1")
        ax.set_title("Fold-by-Fold Macro-F1 Variability Across 10 Folds")
        ax.legend(); ax.grid(alpha=0.3)
        save_fig(fig, "10_fold_level_performance_variability", "Fold-by-Fold Performance Variability",
                 "Per-fold Macro-F1 trajectories across all 10 StratifiedGroupKFold splits.")

    with timed_stage(logger, "C. Confusion Matrices (11-13)"):
        for idx, (k, n, stem) in enumerate([
            ("CatBoost", "CatBoost", "11_catboost_confusion_matrices_oof_and_test"),
            ("EBM", "EBM", "12_ebm_confusion_matrices_oof_and_test"),
            ("Equal_Soft_Voting_Ensemble", "Equal Soft Voting Ensemble", "13_ensemble_confusion_matrices_oof_and_test"),
        ]):
            fig, axes = plt.subplots(1, 2, figsize=(9.5, 4))
            for ax, cm_data, subtitle in [
                (axes[0], np.array(oof[k]["confusion_matrix"]), "OOF Validation (n=95)"),
                (axes[1], np.array(tst[k]["confusion_matrix"]), "Authentic-Only Held-Out Test (n=24)"),
            ]:
                sns.heatmap(cm_data, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                            xticklabels=["INELIGIBLE", "ELIGIBLE"], yticklabels=["INELIGIBLE", "ELIGIBLE"])
                ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(subtitle)
            fig.suptitle(f"{n} — Confusion Matrices", fontweight="bold")
            fig.tight_layout()
            save_fig(fig, stem, f"{n} Confusion Matrices (OOF & Held-Out Test)",
                     f"Separate confusion matrices for {n} on Out-of-Fold authentic validation (n=95) and Authentic-Only Held-Out Test (n=24).")

    with timed_stage(logger, "D. Discrimination Curves (14-15)"):
        # 14 Held-Out ROC Curves
        fig, ax = plt.subplots(figsize=(6.8, 5.2))
        for n, p in [("CatBoost", cb_test), ("EBM", ebm_test), ("Equal Soft Voting Ensemble", ens_test)]:
            fpr, tpr, _ = roc_curve(y_test, p)
            ax.plot(fpr, tpr, lw=2, label=f"{n} (AUC = {auc(fpr, tpr):.4f})", color=PALETTE[n])
        ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
        ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
        ax.set_title("ROC Curves — Authentic-Only Held-Out Test (n=24)")
        ax.legend(loc="lower right"); ax.grid(alpha=0.3)
        save_fig(fig, "14_held_out_roc_curves", "Held-Out Test ROC Curves",
                 "Receiver Operating Characteristic curves on the untouched Authentic-Only Held-Out Test Dataset (n=24).")

        # 15 Held-Out PR Curves
        fig, ax = plt.subplots(figsize=(6.8, 5.2))
        for n, p in [("CatBoost", cb_test), ("EBM", ebm_test), ("Equal Soft Voting Ensemble", ens_test)]:
            prec, rec, _ = precision_recall_curve(y_test, p)
            ap = average_precision_score(y_test, p)
            ax.plot(rec, prec, lw=2, label=f"{n} (AP = {ap:.4f})", color=PALETTE[n])
        ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
        ax.set_title("Precision-Recall Curves — Authentic-Only Held-Out Test (n=24)")
        ax.legend(loc="lower left"); ax.grid(alpha=0.3)
        save_fig(fig, "15_held_out_pr_curves", "Held-Out Test Precision-Recall Curves",
                 "Precision-Recall curves on the untouched Authentic-Only Held-Out Test Dataset (n=24).")

    with timed_stage(logger, "E. Calibration Visualizations (16-18)"):
        # 16 Calibration Reliability Diagrams (OOF n=95)
        fig, ax = plt.subplots(figsize=(6.8, 5.2))
        for n, p in [("CatBoost", cb_oof), ("EBM", ebm_oof), ("Equal Soft Voting Ensemble", ens_oof)]:
            prob_true, prob_pred = calibration_curve(y_train, p, n_bins=8, strategy="uniform")
            ax.plot(prob_pred, prob_true, marker="o", lw=2, label=n, color=PALETTE[n])
        ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Perfectly Calibrated")
        ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Fraction of Positives (ELIGIBLE)")
        ax.set_title("Calibration Reliability Diagram — OOF Validation (n=95)")
        ax.legend(); ax.grid(alpha=0.3)
        save_fig(fig, "16_calibration_reliability_diagrams", "Calibration Reliability Diagram (OOF)",
                 "Reliability curves comparing predicted probabilities against observed ELIGIBLE frequencies on OOF authentic validation (n=95).")

        # 17 Brier Score Comparison
        fig, ax = plt.subplots(figsize=(8, 4.5))
        x = np.arange(len(names)); w = 0.35
        ax.bar(x - w/2, [oof[k]["brier_score"] for k, _ in models_map], w, label="OOF Validation (n=95)", color="#1f77b4")
        ax.bar(x + w/2, [tst[k]["brier_score"] for k, _ in models_map], w, label="Authentic-Only Held-Out Test (n=24)", color="#2ca02c")
        ax.set_xticks(x); ax.set_xticklabels(names)
        ax.set_ylabel("Brier Score (Lower is Better)"); ax.set_title("Brier Score Comparison")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "17_brier_score_comparison", "Brier Score Comparison",
                 "Probability calibration quality (Brier Score) reported separately for OOF validation and held-out testing.")

        # 18 ECE Comparison
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(x - w/2, [oof[k]["ece_10bin"] for k, _ in models_map], w, label="OOF Validation (n=95)", color="#1f77b4")
        ax.bar(x + w/2, [tst[k]["ece_10bin"] for k, _ in models_map], w, label="Authentic-Only Held-Out Test (n=24)", color="#2ca02c")
        ax.set_xticks(x); ax.set_xticklabels(names)
        ax.set_ylabel("Expected Calibration Error (Lower is Better)"); ax.set_title("Expected Calibration Error (10-Bin ECE)")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        save_fig(fig, "18_ece_comparison", "Expected Calibration Error Comparison",
                 "10-bin Expected Calibration Error (ECE) reported separately for OOF validation and held-out testing.")

    with timed_stage(logger, "F. Explainability Visualizations (19-22)"):
        # 19 CatBoost Feature Importance
        cb_imp = pd.read_csv(REPORT_DIR / "catboost_feature_importance.csv").head(12).iloc[::-1]
        fig, ax = plt.subplots(figsize=(8.5, 5))
        ax.barh(cb_imp["feature"], cb_imp["importance"], color="#1f77b4")
        ax.set_xlabel("Importance"); ax.set_title("CatBoost Top-12 Feature Importances")
        ax.grid(axis="x", alpha=0.3)
        save_fig(fig, "19_catboost_feature_importance", "CatBoost Top-12 Feature Importances",
                 "Top transformed predictors ranked by CatBoost built-in feature importance.")

        # 20 EBM Global Feature Importance
        ebm_imp = pd.read_csv(REPORT_DIR / "ebm_global_feature_importance.csv").head(12).iloc[::-1]
        fig, ax = plt.subplots(figsize=(8.5, 5))
        ax.barh(ebm_imp["feature"], ebm_imp["importance"], color="#2ca02c")
        ax.set_xlabel("Mean Absolute Score"); ax.set_title("EBM Top-12 Global Feature Importances")
        ax.grid(axis="x", alpha=0.3)
        save_fig(fig, "20_ebm_global_feature_importance", "EBM Top-12 Global Feature Importances",
                 "Top terms ranked by Explainable Boosting Machine (EBM) global mean absolute score.")

        # 21 SHAP Summary Plot & 22 SHAP Dependence Plots
        shap_path = REPORT_DIR / "catboost_test_shap_values.npy"
        if shap_path.exists():
            import shap
            sv = np.load(shap_path)
            xt = np.load(REPORT_DIR / "catboost_test_transformed.npy")
            tnames = json.loads((REPORT_DIR / "catboost_transformed_feature_names.json").read_text(encoding="utf-8"))

            plt.figure(figsize=(8.5, 5.5))
            shap.summary_plot(sv, xt, feature_names=tnames, max_display=12, show=False)
            plt.title("CatBoost SHAP Summary Plot — Authentic-Only Held-Out Test (n=24)", fontweight="bold")
            save_fig(plt.gcf(), "21_shap_summary_plot", "CatBoost SHAP Summary Plot",
                     "SHAP beeswarm summary computed on the transformed Authentic-Only Held-Out Test Dataset (n=24).")

            top2 = np.argsort(np.abs(sv).mean(axis=0))[::-1][:2]
            fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
            for ax, fi in zip(axes, top2):
                ax.scatter(xt[:, fi], sv[:, fi], alpha=0.8, color="#1f77b4", edgecolors="k", linewidth=0.4)
                ax.axhline(0, color="gray", linestyle="--", alpha=0.5)
                ax.set_xlabel(tnames[fi]); ax.set_ylabel("SHAP Value")
                ax.set_title(f"SHAP Dependence: {tnames[fi]}")
                ax.grid(alpha=0.3)
            fig.tight_layout()
            save_fig(fig, "22_shap_dependence_plots", "CatBoost SHAP Feature Dependence Plots",
                     "SHAP dependence plots for the top two CatBoost predictors on the Authentic-Only Held-Out Test Dataset (n=24).")

    # Write Graph Index & Captions
    lines = ["# Pipeline 3 — Graph Index and Captions", "", "| # | File Stem | Title | Caption |", "| :---: | :--- | :--- | :--- |"]
    for i, (stem, title, cap) in enumerate(CAPTIONS, 1):
        lines.append(f"| {i:02d} | `{stem}.png` / `.pdf` | {title} | {cap} |")
    (REPORT_DIR / "GRAPH_INDEX_AND_CAPTIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info(f"Generated {len(CAPTIONS)} figures (PNG + PDF) and GRAPH_INDEX_AND_CAPTIONS.md")


if __name__ == "__main__":
    main()
