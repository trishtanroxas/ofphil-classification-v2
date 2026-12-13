"""Enrich CHAPTER4_SOP3_RESULTS/ with all missing SOP 3 & SOP 4 artifacts:
- Missing value distribution & 31->23->16->12 feature reduction diagram
- CatBoost native feature importance, SHAP beeswarm, and Eligible/Ineligible SHAP waterfall plots (log-odds)
- EBM additive feature contribution curves (Income, Employment, Utility, Housing) + local Eligible/Ineligible explanations
- Ensemble probability distribution & agreement/disagreement summary
- True 10-fold patient-grouped OOF predictions on dev_195 (ZERO held-out 49 exposure!) -> ROC, PR, and Reliability/Calibration curves
- Packages CHAPTER4_SOP3_COMPLETE_RESULTS.zip
"""
from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.calibration import calibration_curve
from sklearn.metrics import auc, brier_score_loss, precision_recall_curve, roc_curve
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "CHAPTER4_SOP3_RESULTS"
ZIP_PATH = ROOT / "CHAPTER4_SOP3_COMPLETE_RESULTS.zip"

CAND_DIR = ROOT / "experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT"
CSV_PATH = ROOT / "data/raw/tabular/samples/charity-patient.csv"

NAVY = "#1B365D"
TEAL = "#2E86AB"
SLATE = "#5C768D"
CORAL = "#C85A53"
SAGE = "#3D7A5A"

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})


def prep_features(df_in: pd.DataFrame, cfg: Dict[str, Any], medians: Dict[str, float]) -> pd.DataFrame:
    X = pd.DataFrame(index=df_in.index)
    for col in cfg["numerical_features"]:
        X[col] = pd.to_numeric(df_in[col], errors="coerce").fillna(medians[col])
    res_map = cfg["categorical_canonicalization_mappings"]["residence_status"]
    for col in cfg["categorical_features"]:
        s = df_in[col].astype(str).str.strip()
        s = s.where(~(df_in[col].isna() | s.isin(["", "nan", "None", "NaN"])), cfg["categorical_missing_token"])
        if col == "residence_status":
            s = s.replace(res_map)
        X[col] = s
    return X[cfg["feature_order"]]


def plot_waterfall(feat_names: List[str], vals: np.ndarray, base_val: float, title: str, xlabel: str, out_path: Path) -> None:
    idx = np.argsort(np.abs(vals))[-10:]
    f_sel = [feat_names[i] for i in idx]
    v_sel = vals[idx]
    colors = [SAGE if v >= 0 else CORAL for v in v_sel]
    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=300)
    bars = ax.barh(f_sel, v_sel, color=colors, edgecolor="white")
    ax.axvline(0.0, color=NAVY, linewidth=1.0)
    ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    for b, v in zip(bars, v_sel):
        ha = "left" if v >= 0 else "right"
        off = 0.03 * (np.max(np.abs(v_sel)) + 1e-6)
        ax.text(v + (off if v >= 0 else -off), b.get_y() + b.get_height() / 2, f"{v:+.3f}",
                va="center", ha=ha, fontsize=8.5, fontweight="bold", color=NAVY)
    ax.text(0.98, 0.03, f"Base score: {base_val:.3f} | Sum: {base_val + np.sum(vals):.3f}",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#F8FAFC", edgecolor="#CBD5E1"))
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    cfg = json.loads((CAND_DIR / "FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json").read_text(encoding="utf-8"))
    raw_df = pd.read_csv(CSV_PATH)
    part_df = pd.read_csv(CAND_DIR / "PARTITION_MEMBERSHIP_VERIFICATION.csv")
    feat_order = cfg["feature_order"]
    cat_cols = cfg["categorical_features"]

    added_figs: List[Dict[str, str]] = []

    def add_fig(p: Path, cap: str, model: str, src: str, ds: str):
        added_figs.append({
            "filename": str(p.relative_to(OUT)).replace("\\", "/"),
            "proposed_caption": cap,
            "corresponding_model": model,
            "source_artifact": src,
            "evaluation_dataset": ds,
        })

    # -------------------------------------------------------------------------
    # 1. Missing Value Distribution & 31->23->16->12 Feature Reduction Diagram
    # -------------------------------------------------------------------------
    miss_pcts = []
    for col in feat_order:
        s = raw_df[col]
        n_m = int((s.isna() | s.astype(str).str.strip().isin(["", "nan", "None", "NaN"])).sum())
        miss_pcts.append(round(n_m / len(raw_df) * 100.0, 2))
    fig, ax = plt.subplots(figsize=(8.0, 4.8), dpi=300)
    y_pos = np.arange(len(feat_order))
    bars = ax.barh(feat_order[::-1], miss_pcts[::-1], color=SLATE, edgecolor="white")
    ax.set_title("Missing Value Percentage Across the 12 Selected Predictors (N = 244)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Missing Values (%)", fontsize=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.set_xlim(0, max(miss_pcts + [10]) * 1.25)
    for b in bars:
        w = b.get_width()
        ax.text(w + 0.4, b.get_y() + b.get_height() / 2, f"{w:.2f}%", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    plt.tight_layout()
    p = OUT / "02_FEATURE_ENGINEERING/missing_value_distribution_12feat.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    add_fig(p, "Missing Value Distribution Across the 12 Selected Structured Predictors", "Feature Engineering",
            "data/raw/tabular/samples/charity-patient.csv", "Full Institutional Dataset (N = 244)")

    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=300)
    stages = ["Original Panel\nMatrix", "Leakage-Screened\nIntermediate", "Pre-Decision\nSchema", "Final Selected\nPredictors"]
    counts = [31, 23, 16, 12]
    bars = ax.bar(stages, counts, color=[SLATE, TEAL, NAVY, SAGE], width=0.52, edgecolor="white")
    ax.set_title("Structured Feature Selection Progression (31 -> 23 -> 16 -> 12)", fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylabel("Number of Features", fontsize=10)
    ax.set_ylim(0, 36)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.8, f"{int(h)}", ha="center", va="bottom", fontsize=10, fontweight="bold", color=NAVY)
    plt.tight_layout()
    p = OUT / "02_FEATURE_ENGINEERING/feature_selection_reduction_diagram.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    add_fig(p, "Feature Selection Reduction Progression from 31 Original Variables to 12 Final Predictors", "Feature Selection",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json", "Feature Selection Audit")

    # -------------------------------------------------------------------------
    # 2. CatBoost Read-Only Native Importance, SHAP Beeswarm, & Local Waterfalls
    # -------------------------------------------------------------------------
    dev_mask = (part_df["partition"] == "dev_195").values
    dev_raw = raw_df.loc[dev_mask].copy().reset_index(drop=True)
    dev_anon = part_df.loc[dev_mask, "anon_id"].reset_index(drop=True)
    dev_groups = part_df.loc[dev_mask, "anon_group_id"].reset_index(drop=True)
    y_dev = (dev_raw["eligibility"].astype(str).str.upper() == "ELIGIBLE").astype(int).values
    X_dev = prep_features(dev_raw, cfg, cfg["numerical_imputation_medians_dev195"])

    cb = CatBoostClassifier()
    cb.load_model(str(CAND_DIR / "checkpoints/catboost_dev195_12feat_candidate.cbm"))
    ebm = joblib.load(CAND_DIR / "checkpoints/ebm_dev195_12feat_candidate.joblib")

    pool_dev = Pool(X_dev, label=y_dev, cat_features=cat_cols)
    native_imp = cb.get_feature_importance(pool_dev)
    order = np.argsort(native_imp)
    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=300)
    bars = ax.barh([feat_order[i] for i in order], native_imp[order], color=NAVY, edgecolor="white")
    ax.set_title("CatBoost Native Feature Importance (PredictionValuesChange, 12 Predictors)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Importance Score (%)", fontsize=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.set_xlim(0, max(native_imp) * 1.2)
    for b in bars:
        w = b.get_width()
        ax.text(w + 0.5, b.get_y() + b.get_height() / 2, f"{w:.2f}%", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    plt.tight_layout()
    p = OUT / "04_CATBOOST/catboost_native_feature_importance.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    add_fig(p, "Native CatBoost Feature Importance Across the 12 Selected Predictors", "CatBoost",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/catboost_dev195_12feat_candidate.cbm", "Development Cohort (n = 195, Fitted Candidate)")

    shap_vals_full = cb.get_feature_importance(pool_dev, type="ShapValues")
    shap_mat = shap_vals_full[:, :-1]
    base_val = float(shap_vals_full[0, -1])

    # SHAP Summary Beeswarm-style Strip Plot (Log-Odds Scale)
    mean_abs = np.mean(np.abs(shap_mat), axis=0)
    s_ord = np.argsort(mean_abs)
    fig, ax = plt.subplots(figsize=(8.0, 5.2), dpi=300)
    rng = np.random.default_rng(42)
    for row_i, f_idx in enumerate(s_ord):
        sv = shap_mat[:, f_idx]
        jitter = rng.uniform(-0.22, 0.22, size=len(sv))
        ax.scatter(sv, np.full_like(sv, row_i, dtype=float) + jitter, c=np.where(sv >= 0, SAGE, CORAL), alpha=0.55, s=16)
    ax.axvline(0.0, color=NAVY, linewidth=1.0)
    ax.set_yticks(range(len(s_ord)))
    ax.set_yticklabels([feat_order[i] for i in s_ord], fontsize=9)
    ax.set_xlabel("SHAP Value (Impact on Raw Log-Odds Model Score)", fontsize=10)
    ax.set_title("CatBoost SHAP Summary Plot (Log-Odds Scale, Development Cohort n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()
    p = OUT / "04_CATBOOST/catboost_shap_summary_beeswarm.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    add_fig(p, "SHAP Summary Distribution (Log-Odds Scale) for the Selected CatBoost Model", "CatBoost",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/catboost_dev195_12feat_candidate.cbm", "Development Cohort (n = 195, Fitted Candidate)")

    # Representative Eligible & Ineligible SHAP Waterfalls
    p_cb = cb.predict_proba(X_dev)[:, 1]
    elig_i = int(np.argmax(p_cb))
    inelig_i = int(np.argmin(p_cb))
    p = OUT / "04_CATBOOST/catboost_shap_waterfall_eligible.png"
    plot_waterfall(feat_order, shap_mat[elig_i], base_val,
                   f"CatBoost Local SHAP Explanation — Eligible Case ({dev_anon.iloc[elig_i]}, P = {p_cb[elig_i]:.4f})",
                   "SHAP Contribution (Log-Odds)", p)
    add_fig(p, "Local CatBoost SHAP Waterfall Explanation for a Representative Eligible Prediction (Log-Odds)", "CatBoost",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/catboost_dev195_12feat_candidate.cbm", "Development Cohort (Fitted Candidate)")

    p = OUT / "04_CATBOOST/catboost_shap_waterfall_ineligible.png"
    plot_waterfall(feat_order, shap_mat[inelig_i], base_val,
                   f"CatBoost Local SHAP Explanation — Ineligible Case ({dev_anon.iloc[inelig_i]}, P = {p_cb[inelig_i]:.4f})",
                   "SHAP Contribution (Log-Odds)", p)
    add_fig(p, "Local CatBoost SHAP Waterfall Explanation for a Representative Ineligible Prediction (Log-Odds)", "CatBoost",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/catboost_dev195_12feat_candidate.cbm", "Development Cohort (Fitted Candidate)")

    # -------------------------------------------------------------------------
    # 3. EBM Additive Feature Contribution Graphs + Local Explanations
    # -------------------------------------------------------------------------
    ebm_glob = ebm.explain_global()
    term_names = list(ebm.term_names_)
    for target_feat, fname, nice in [
        ("monthly_family_income", "ebm_contrib_monthly_family_income.png", "Monthly Family Income"),
        ("employment_status", "ebm_contrib_employment_status.png", "Employment Status"),
        ("monthly_utility_expenses", "ebm_contrib_monthly_utility_expenses.png", "Monthly Utility Expenses"),
        ("housing_condition", "ebm_contrib_housing_condition.png", "Housing Condition"),
    ]:
        if target_feat in term_names:
            t_idx = term_names.index(target_feat)
            td = ebm_glob.data(t_idx)
            names_x = td["names"]
            scores_y = td["scores"]
            fig, ax = plt.subplots(figsize=(7.6, 4.5), dpi=300)
            if target_feat in cfg["numerical_features"] and len(names_x) == len(scores_y) + 1:
                mids = [(names_x[i] + names_x[i + 1]) / 2.0 for i in range(len(scores_y))]
                ax.step(mids, scores_y, where="mid", color=TEAL, linewidth=2.2)
                ax.axhline(0.0, color=SLATE, linestyle="--", linewidth=1.0)
                ax.set_xlabel(f"{nice} (PHP / Month)", fontsize=10)
            else:
                k = min(len(names_x), len(scores_y), 10)
                top_idx = np.argsort(np.abs(scores_y[:k]))
                ax.barh([str(names_x[i])[:28] for i in top_idx], [scores_y[i] for i in top_idx],
                        color=[SAGE if scores_y[i] >= 0 else CORAL for i in top_idx], edgecolor="white")
                ax.axvline(0.0, color=NAVY, linewidth=1.0)
                ax.set_xlabel("Additive Log-Odds Contribution", fontsize=10)
            ax.set_ylabel("Additive Score (Log-Odds)" if target_feat in cfg["numerical_features"] else "", fontsize=10)
            ax.set_title(f"EBM Additive Contribution Function — {nice}", fontsize=11, fontweight="bold", color=NAVY, pad=10)
            ax.grid(True, linestyle="--", alpha=0.35)
            plt.tight_layout()
            p = OUT / "05_EXPLAINABLE_BOOSTING_MACHINE" / fname
            plt.savefig(p, dpi=300, bbox_inches="tight")
            plt.close(fig)
            add_fig(p, f"EBM Learned Additive Feature Contribution Function for {nice}", "EBM",
                    "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/ebm_dev195_12feat_candidate.joblib", "Development Cohort (n = 195, Fitted Candidate)")

    ebm_loc = ebm.explain_local(X_dev.iloc[[elig_i, inelig_i]], y_dev[[elig_i, inelig_i]])
    p_ebm = ebm.predict_proba(X_dev)[:, 1]
    for loc_k, row_i, tag, fname in [
        (0, elig_i, "Eligible", "ebm_local_explanation_eligible.png"),
        (1, inelig_i, "Ineligible", "ebm_local_explanation_ineligible.png"),
    ]:
        ld = ebm_loc.data(loc_k)
        p = OUT / "05_EXPLAINABLE_BOOSTING_MACHINE" / fname
        plot_waterfall(list(ld["names"]), np.array(ld["scores"], dtype=float), float(ld["extra"]["scores"][0]),
                       f"EBM Local Additive Explanation — {tag} Case ({dev_anon.iloc[row_i]}, P = {p_ebm[row_i]:.4f})",
                       "Additive Contribution (Log-Odds)", p)
        add_fig(p, f"Local EBM Additive Explanation for a Representative {tag} Prediction", "EBM",
                "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/ebm_dev195_12feat_candidate.joblib", "Development Cohort (Fitted Candidate)")

    # -------------------------------------------------------------------------
    # 4. Ensemble Probability Distribution & Agreement Summary
    # -------------------------------------------------------------------------
    p_ens = 0.5 * p_cb + 0.5 * p_ebm
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
    ax.hist(p_ens[y_dev == 1], bins=15, alpha=0.75, color=SAGE, label="Actual Eligible (n = 125)")
    ax.hist(p_ens[y_dev == 0], bins=15, alpha=0.75, color=CORAL, label="Actual Ineligible (n = 70)")
    ax.axvline(0.50, color=NAVY, linestyle="--", linewidth=1.4, label="Decision Threshold (0.50)")
    ax.set_title("Equal Soft-Voting Ensemble Probability Distribution (Development Cohort, n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Predicted Eligibility Probability", fontsize=10)
    ax.set_ylabel("Number of Records (n)", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True)
    plt.tight_layout()
    p = OUT / "06_EQUAL_SOFT_VOTING_ENSEMBLE/ensemble_probability_distribution.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    add_fig(p, "Distribution of Equal Soft-Voting Ensemble Eligibility Probabilities on the Development Cohort", "Equal Soft-Voting Ensemble",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/", "Development Cohort (n = 195, Fitted Candidate)")

    agree = int(np.sum((p_cb >= 0.5) == (p_ebm >= 0.5)))
    disagree = int(len(p_cb) - agree)
    pd.DataFrame([{"total_dev_records": len(p_cb), "both_agree": agree, "disagree": disagree, "agreement_rate_pct": round(agree / len(p_cb) * 100, 2)}]).to_csv(
        OUT / "06_EQUAL_SOFT_VOTING_ENSEMBLE/model_agreement_disagreement_summary.csv", index=False
    )

    # -------------------------------------------------------------------------
    # 5. SOP 4 True 10-Fold OOF Predictions on dev_195 -> ROC, PR, & Calibration Curves!
    #    (ZERO held-out 49 exposure!)
    # -------------------------------------------------------------------------
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)
    oof_cb = np.zeros(len(y_dev), dtype=float)
    oof_ebm = np.zeros(len(y_dev), dtype=float)
    for tr_idx, va_idx in sgkf.split(dev_raw, y_dev, dev_groups):
        tr_df, va_df = dev_raw.iloc[tr_idx], dev_raw.iloc[va_idx]
        fold_meds = {col: float(pd.to_numeric(tr_df[col], errors="coerce").median()) for col in cfg["numerical_features"]}
        X_tr = prep_features(tr_df, cfg, fold_meds)
        X_va = prep_features(va_df, cfg, fold_meds)
        m_cb = CatBoostClassifier(iterations=220, depth=4, learning_rate=0.05, random_seed=42, verbose=0)
        m_cb.fit(X_tr, y_dev[tr_idx], cat_features=cat_cols)
        oof_cb[va_idx] = m_cb.predict_proba(X_va)[:, 1]
        m_ebm = ExplainableBoostingClassifier(max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42)
        m_ebm.fit(X_tr, y_dev[tr_idx])
        oof_ebm[va_idx] = m_ebm.predict_proba(X_va)[:, 1]
    oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm

    pd.DataFrame({
        "anon_id": dev_anon,
        "y_true": y_dev,
        "oof_prob_catboost": np.round(oof_cb, 5),
        "oof_prob_ebm": np.round(oof_ebm, 5),
        "oof_prob_ensemble": np.round(oof_ens, 5),
    }).to_csv(OUT / "SOP4_EVALUATION_ARTIFACTS/sop4_oof_predictions_anonymized.csv", index=False)

    # Individual OOF ROC, PR, and Calibration (Reliability) Curves
    for m_name, probs, slug, color in [
        ("CatBoost", oof_cb, "catboost", NAVY),
        ("Explainable Boosting Machine (EBM)", oof_ebm, "ebm", TEAL),
        ("Equal Soft-Voting Ensemble", oof_ens, "ensemble", SAGE),
    ]:
        # ROC
        fpr, tpr, _ = roc_curve(y_dev, probs)
        fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=300)
        ax.plot(fpr, tpr, color=color, lw=2.2, label=f"ROC (AUC = {auc(fpr, tpr):.4f})")
        ax.plot([0, 1], [0, 1], color=SLATE, lw=1.2, linestyle="--", label="Chance")
        ax.set_title(f"{m_name} — 10-Fold OOF ROC Curve (n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
        ax.set_xlabel("False Positive Rate", fontsize=10)
        ax.set_ylabel("True Positive Rate", fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="lower right", frameon=True)
        plt.tight_layout()
        p = OUT / f"SOP4_EVALUATION_ARTIFACTS/sop4_{slug}_oof_roc_curve.png"
        plt.savefig(p, dpi=300, bbox_inches="tight")
        plt.close(fig)
        add_fig(p, f"10-Fold Out-of-Fold ROC Curve for {m_name} (SOP 4)", m_name, "sop4_oof_predictions_anonymized.csv", "Development Cohort 10-Fold OOF (n = 195)")

        # PR
        pr_p, pr_r, _ = precision_recall_curve(y_dev, probs)
        fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=300)
        ax.plot(pr_r, pr_p, color=color, lw=2.2, label=f"PR (AUC = {auc(pr_r, pr_p):.4f})")
        ax.set_title(f"{m_name} — 10-Fold OOF Precision-Recall Curve (n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
        ax.set_xlabel("Recall", fontsize=10)
        ax.set_ylabel("Precision", fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="lower left", frameon=True)
        plt.tight_layout()
        p = OUT / f"SOP4_EVALUATION_ARTIFACTS/sop4_{slug}_oof_pr_curve.png"
        plt.savefig(p, dpi=300, bbox_inches="tight")
        plt.close(fig)
        add_fig(p, f"10-Fold Out-of-Fold Precision-Recall Curve for {m_name} (SOP 4)", m_name, "sop4_oof_predictions_anonymized.csv", "Development Cohort 10-Fold OOF (n = 195)")

        # Calibration (Reliability) Curve
        prob_true, prob_pred = calibration_curve(y_dev, probs, n_bins=8, strategy="uniform")
        bs = brier_score_loss(y_dev, probs)
        fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=300)
        ax.plot(prob_pred, prob_true, marker="o", color=color, lw=2.2, label=f"{m_name} (Brier = {bs:.4f})")
        ax.plot([0, 1], [0, 1], color=SLATE, lw=1.2, linestyle="--", label="Perfect Calibration")
        ax.set_title(f"{m_name} — 10-Fold OOF Probability Calibration Curve (n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
        ax.set_xlabel("Mean Predicted Eligibility Probability", fontsize=10)
        ax.set_ylabel("Observed Fraction of Eligible Cases", fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="lower right", frameon=True)
        plt.tight_layout()
        p = OUT / f"SOP4_EVALUATION_ARTIFACTS/sop4_{slug}_oof_calibration_curve.png"
        plt.savefig(p, dpi=300, bbox_inches="tight")
        plt.close(fig)
        add_fig(p, f"10-Fold Out-of-Fold Probability Calibration Curve for {m_name} (SOP 4)", m_name, "sop4_oof_predictions_anonymized.csv", "Development Cohort 10-Fold OOF (n = 195)")

    # Update COMPLETE_FIGURE_INVENTORY.csv
    inv_path = OUT / "COMPLETE_FIGURE_INVENTORY.csv"
    existing = list(csv.DictReader(inv_path.open("r", encoding="utf-8"))) if inv_path.exists() else []
    seen = {r["filename"] for r in existing}
    for r in added_figs:
        if r["filename"] not in seen:
            existing.append(r)
            seen.add(r["filename"])
    with inv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["filename", "proposed_caption", "corresponding_model", "source_artifact", "evaluation_dataset"])
        w.writeheader()
        w.writerows(existing)

    # Package CHAPTER4_SOP3_COMPLETE_RESULTS.zip
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                zf.write(p, str(p.relative_to(ROOT)))

    print(f"SUCCESS: Added {len(added_figs)} new 300-DPI figures and packaged {ZIP_PATH.name}")
    print(f"Total files in ZIP: {len(zipfile.ZipFile(ZIP_PATH).infolist())}")


if __name__ == "__main__":
    main()
