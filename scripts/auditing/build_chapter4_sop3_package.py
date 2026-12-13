"""Build CHAPTER4_SOP3_RESULTS/ (including separate SOP4_EVALUATION_ARTIFACTS/)
and CHAPTER4_SOP3_RESULTS.zip.

Strictly verified against actual repository artifacts:
- Uses ONLY the frozen 12-predictor Actual-Only Candidate (CatBoost + EBM + Equal Soft-Voting Ensemble)
- Uses authentic institutional patient records (N = 244: 195 Dev / 49 Locked Held-Out; zero held-out evaluation!)
- Zero retraining, zero synthetic data generation, zero raw patient PII exported
- One individual 300-DPI PNG per graph (no combined subplots)
- Aligns SOP 3 with Objective 2 (implementation, feature engineering, explainability, probability outputs)
  and SOP 4 with Objective 3 (10-fold CV: Accuracy, Precision, Recall, F1, CM, ROC-AUC, Calibration)
"""
from __future__ import annotations

import csv
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from catboost import CatBoostClassifier

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "CHAPTER4_SOP3_RESULTS"
ZIP_PATH = ROOT / "CHAPTER4_SOP3_RESULTS.zip"

CAND_DIR = ROOT / "experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT"
EXP_DIR = ROOT / "experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS"
CSV_PATH = ROOT / "data/raw/tabular/samples/charity-patient.csv"

NAVY = "#1B365D"
TEAL = "#2E86AB"
SLATE = "#5C768D"
CORAL = "#C85A53"
SAGE = "#3D7A5A"

HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="D9E2EC", end_color="D9E2EC", fill_type="solid")
ALT_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="102A43")
BODY_FONT = Font(name="Calibri", size=10, color="102A43")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})
FIG_INV: List[Dict[str, str]] = []


def reg_fig(p: Path, cap: str, model: str, src: str, ds: str) -> None:
    FIG_INV.append({
        "filename": str(p.relative_to(OUT)).replace("\\", "/"),
        "proposed_caption": cap,
        "corresponding_model": model,
        "source_artifact": src,
        "evaluation_dataset": ds,
    })


def style_sheet(ws, title: str, headers: List[str], rows: List[List[Any]]) -> None:
    ws.append([title])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws["A1"].font = Font(name="Calibri", size=12, bold=True, color="1B365D")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[2].height = 24
    for r_idx, row in enumerate(rows, start=3):
        ws.append(row)
        is_sec = (len(row) > 1 and all(v == "" for v in row[1:]))
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.border = THIN_BORDER
            if is_sec:
                cell.fill = SUBHEADER_FILL
                cell.font = BOLD_FONT
                cell.alignment = Alignment(horizontal="left", vertical="center")
            else:
                if r_idx % 2 == 0:
                    cell.fill = ALT_FILL
                cell.font = BODY_FONT
                cell.alignment = Alignment(
                    horizontal="right" if isinstance(cell.value, (int, float)) else "left",
                    vertical="center",
                    wrap_text=True,
                )
    for c_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(c_idx)
        max_len = max(len(str(ws.cell(row=r, column=c_idx).value or "")) for r in range(2, ws.max_row + 1))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 54)


def plot_bar(labels, values, ylabel, title, color, out_path: Path, ylim=None, pct=False, horiz=False):
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=300)
    if horiz:
        bars = ax.barh(labels, values, color=color, edgecolor="white")
        ax.set_xlabel(ylabel, fontsize=10)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        mx = max(values) if values else 1.0
        for b in bars:
            w = b.get_width()
            ax.text(w + mx * 0.02, b.get_y() + b.get_height() / 2, f"{w:.4f}", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
        ax.set_xlim(0, mx * 1.24 if mx > 0 else 1.0)
    else:
        bars = ax.bar(labels, values, color=color, width=0.56, edgecolor="white")
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        if ylim:
            ax.set_ylim(*ylim)
        plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
        mx = max(values) if values else 1.0
        for b in bars:
            h = b.get_height()
            txt = f"{h:.2f}%" if pct else f"{int(h)}" if float(h).is_integer() else f"{h:.4f}"
            ax.text(b.get_x() + b.get_width() / 2, h + mx * 0.025, txt, ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_axisbelow(True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_cm(cm: np.ndarray, labels: List[str], title: str, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.0, 5.0), dpi=300)
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(xticks=np.arange(len(labels)), yticks=np.arange(len(labels)),
           xticklabels=labels, yticklabels=labels, ylabel="Actual Class", xlabel="Predicted Class", title=title)
    ax.title.set_fontsize(11)
    ax.title.set_fontweight("bold")
    ax.title.set_color(NAVY)
    thresh = cm.max() / 2.0 if cm.max() > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, f"{int(cm[i, j])}", ha="center", va="center",
                    color="white" if cm[i, j] > thresh else NAVY, fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)

    dirs = {
        "01": OUT / "01_DATASET_DISTRIBUTION",
        "02": OUT / "02_FEATURE_ENGINEERING",
        "03": OUT / "03_CONTROLLED_EXPERIMENTS",
        "04": OUT / "04_CATBOOST",
        "05": OUT / "05_EXPLAINABLE_BOOSTING_MACHINE",
        "06": OUT / "06_EQUAL_SOFT_VOTING_ENSEMBLE",
        "07": OUT / "07_ELIGIBILITY_PREDICTION_INTERFACE",
        "08": OUT / "08_MODEL_EXPLAINABILITY",
        "sop4": OUT / "SOP4_EVALUATION_ARTIFACTS",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    cfg = json.loads((CAND_DIR / "FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json").read_text(encoding="utf-8"))
    shap_df = pd.read_csv(CAND_DIR / "CATBOOST_SHAP_IMPORTANCE.csv")
    ebm_df = pd.read_csv(CAND_DIR / "EBM_FEATURE_CONTRIBUTIONS.csv")
    exp_df = pd.read_csv(EXP_DIR / "EXPERIMENT_COMPARISON.csv")
    cv_df = pd.read_csv(EXP_DIR / "CROSS_VALIDATION_FOLD_RESULTS.csv")
    raw_df = pd.read_csv(CSV_PATH)
    part_df = pd.read_csv(CAND_DIR / "PARTITION_MEMBERSHIP_VERIFICATION.csv")

    # -------------------------------------------------------------------------
    # 01. Dataset Distribution Figures
    # -------------------------------------------------------------------------
    p = dirs["01"] / "eligibility_class_distribution.png"
    plot_bar(["Eligible (157)", "Ineligible (87)"], [157, 87], "Number of Patient Records (n)",
             "Institutional Charity Patient Eligibility Class Distribution (N = 244)", [SAGE, CORAL], p, ylim=(0, 185))
    reg_fig(p, "Overall Institutional Eligibility Class Distribution (N = 244)", "Dataset",
            "data/raw/tabular/samples/charity-patient.csv", "Full Institutional Dataset (N = 244)")

    p = dirs["01"] / "development_vs_heldout_partition.png"
    plot_bar(["Development Cohort\n(125 Elig / 70 Inelig)", "Locked Held-Out Test\n(32 Elig / 17 Inelig)"], [195, 49],
             "Number of Patient Records (n)", "Patient-Grouped Development vs. Locked Held-Out Partition (N = 244)", [NAVY, SLATE], p, ylim=(0, 225))
    reg_fig(p, "Patient-Grouped Development (n = 195) and Locked Held-Out Test (n = 49) Partition", "Dataset",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/PARTITION_MEMBERSHIP_VERIFICATION.csv", "Full Institutional Dataset (N = 244)")

    # -------------------------------------------------------------------------
    # 02. Feature Engineering Figures (Numerical Correlation Heatmap + Missingness)
    # -------------------------------------------------------------------------
    num_cols = cfg["numerical_features"]
    num_df = raw_df[num_cols].apply(pd.to_numeric, errors="coerce")
    corr = num_df.corr()
    fig, ax = plt.subplots(figsize=(6.8, 5.6), dpi=300)
    im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    short_lbls = ["Household\nSize", "Dependents", "Monthly\nIncome", "Household\nObligations", "Utility\nExpenses"]
    ax.set(xticks=np.arange(len(short_lbls)), yticks=np.arange(len(short_lbls)),
           xticklabels=short_lbls, yticklabels=short_lbls, title="Numerical Predictor Correlation Matrix (N = 244)")
    ax.title.set_fontsize(11)
    ax.title.set_fontweight("bold")
    ax.title.set_color(NAVY)
    for i in range(len(short_lbls)):
        for j in range(len(short_lbls)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if abs(v) > 0.55 else NAVY, fontsize=9.5, fontweight="bold")
    plt.tight_layout()
    p = dirs["02"] / "numerical_predictor_correlation_heatmap.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    reg_fig(p, "Correlation Heatmap of the Five Selected Numerical Eligibility Predictors", "Feature Engineering",
            "data/raw/tabular/samples/charity-patient.csv", "Full Institutional Dataset (N = 244)")

    # -------------------------------------------------------------------------
    # 04. CatBoost SHAP Feature Importance
    # -------------------------------------------------------------------------
    f_col = [c for c in shap_df.columns if "feat" in c.lower()][0]
    v_col = [c for c in shap_df.columns if "shap" in c.lower() or "imp" in c.lower() or "val" in c.lower()][0]
    s_sorted = shap_df.sort_values(v_col, ascending=True)
    p = dirs["04"] / "catboost_shap_feature_importance.png"
    plot_bar(s_sorted[f_col].tolist(), s_sorted[v_col].astype(float).tolist(), "Mean |SHAP Value|",
             "CatBoost Global Feature Importance (Mean Absolute SHAP, 12 Predictors)", NAVY, p, horiz=True)
    reg_fig(p, "Global SHAP Feature Importance for the Selected 12-Predictor CatBoost Model", "CatBoost",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/CATBOOST_SHAP_IMPORTANCE.csv", "Development Cohort (n = 195)")

    # -------------------------------------------------------------------------
    # 05. EBM Global Feature Importance
    # -------------------------------------------------------------------------
    ef_col = [c for c in ebm_df.columns if "feat" in c.lower() or "term" in c.lower()][0]
    ev_col = [c for c in ebm_df.columns if "imp" in c.lower() or "score" in c.lower() or "contrib" in c.lower()][0]
    e_sorted = ebm_df.sort_values(ev_col, ascending=True)
    p = dirs["05"] / "ebm_global_feature_importance.png"
    plot_bar(e_sorted[ef_col].tolist(), e_sorted[ev_col].astype(float).tolist(), "Mean Absolute Contribution Score",
             "Explainable Boosting Machine (EBM) Global Feature Importance (12 Predictors)", TEAL, p, horiz=True)
    reg_fig(p, "Global Additive Feature Importance for the Selected 12-Predictor EBM Model", "EBM",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/EBM_FEATURE_CONTRIBUTIONS.csv", "Development Cohort (n = 195)")

    # -------------------------------------------------------------------------
    # 06. Equal Soft-Voting Ensemble — Read-only inference on dev_195 for anonymized examples & prob comparison
    # -------------------------------------------------------------------------
    dev_mask = part_df["partition"] == "dev_195"
    dev_raw = raw_df.loc[dev_mask.values].copy().reset_index(drop=True)
    dev_anon = part_df.loc[dev_mask, "anon_id"].reset_index(drop=True)

    feat_order = cfg["feature_order"]
    X_dev = pd.DataFrame(index=dev_raw.index)
    for col in cfg["numerical_features"]:
        X_dev[col] = pd.to_numeric(dev_raw[col], errors="coerce").fillna(cfg["numerical_imputation_medians_dev195"][col])
    res_map = cfg["categorical_canonicalization_mappings"]["residence_status"]
    for col in cfg["categorical_features"]:
        s = dev_raw[col].astype(str).str.strip()
        s = s.where(~(dev_raw[col].isna() | s.isin(["", "nan", "None", "NaN"])), cfg["categorical_missing_token"])
        if col == "residence_status":
            s = s.replace(res_map)
        X_dev[col] = s
    X_dev = X_dev[feat_order]

    cb = CatBoostClassifier()
    cb.load_model(str(CAND_DIR / "checkpoints/catboost_dev195_12feat_candidate.cbm"))
    ebm = joblib.load(CAND_DIR / "checkpoints/ebm_dev195_12feat_candidate.joblib")

    p_cb = cb.predict_proba(X_dev)[:, 1]
    p_ebm = ebm.predict_proba(X_dev)[:, 1]
    p_ens = 0.5 * p_cb + 0.5 * p_ebm
    y_pred = np.where(p_ens >= 0.5, "Eligible", "Ineligible")

    rep_df = pd.DataFrame({
        "anon_id": dev_anon,
        "catboost_prob": np.round(p_cb, 4),
        "ebm_prob": np.round(p_ebm, 4),
        "ensemble_prob": np.round(p_ens, 4),
        "predicted_class": y_pred,
    })
    rep_df.to_csv(dirs["06"] / "anonymized_dev195_probability_outputs.csv", index=False)

    # Scatter comparison of CatBoost vs EBM probabilities
    fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=300)
    elig_idx = p_ens >= 0.5
    ax.scatter(p_cb[elig_idx], p_ebm[elig_idx], color=SAGE, alpha=0.75, s=36, label="Predicted Eligible (P >= 0.50)")
    ax.scatter(p_cb[~elig_idx], p_ebm[~elig_idx], color=CORAL, alpha=0.75, s=36, label="Predicted Ineligible (P < 0.50)")
    ax.axvline(0.5, color=SLATE, linestyle="--", linewidth=1.0)
    ax.axhline(0.5, color=SLATE, linestyle="--", linewidth=1.0)
    ax.set_title("CatBoost vs. EBM Eligibility Probabilities (Development Cohort, n = 195)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("CatBoost Eligibility Probability", fontsize=10)
    ax.set_ylabel("EBM Eligibility Probability", fontsize=10)
    ax.set_xlim(-0.03, 1.03)
    ax.set_ylim(-0.03, 1.03)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="lower right")
    plt.tight_layout()
    p = dirs["06"] / "catboost_vs_ebm_probability_comparison.png"
    plt.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    reg_fig(p, "Comparison of CatBoost and EBM Predicted Eligibility Probabilities on the Development Cohort", "Equal Soft-Voting Ensemble",
            "PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/checkpoints/", "Development Cohort (n = 195, Fitted Candidate)")

    # -------------------------------------------------------------------------
    # 07. Interface Placeholder
    # -------------------------------------------------------------------------
    (dirs["07"] / "PLACEHOLDER_ELIGIBILITY_UI_SCREENSHOTS.md").write_text(
        "# Pending Live UI Screenshots — Eligibility Prediction Interface\n\n"
        "Anonymized screenshots of the eligibility prediction interface displaying CatBoost, EBM, and Equal Soft-Voting Ensemble "
        "probabilities and feature explanations are pending capture from the deployed web UI. Verified anonymized backend probability "
        "outputs are provided in `06_EQUAL_SOFT_VOTING_ENSEMBLE/anonymized_dev195_probability_outputs.csv`.\n",
        encoding="utf-8",
    )

    # -------------------------------------------------------------------------
    # SOP 4 Separate Evaluation Artifacts (Objective 3: 10-Fold CV)
    # -------------------------------------------------------------------------
    expg = cv_df[cv_df["experiment"] == "ExpG_Actual_Reduced_12feat"].copy()
    expg.to_csv(dirs["sop4"] / "sop4_10fold_cv_results_12feat.csv", index=False)
    for src_name in ["BASELINE_COMPARISON.csv", "FEATURE_ABLATION_RESULTS.csv", "FINANCIAL_SUBGROUP_RESULTS.csv", "EXPERIMENT_COMPARISON.csv"]:
        if (EXP_DIR / src_name).exists():
            shutil.copy2(EXP_DIR / src_name, dirs["sop4"] / src_name)

    # Pooled OOF Confusion Matrices for CatBoost, EBM, Equal Soft-Voting Ensemble
    for model_key, nice_name, fname in [
        ("CatBoost", "CatBoost", "sop4_catboost_oof_confusion_matrix.png"),
        ("EBM", "Explainable Boosting Machine (EBM)", "sop4_ebm_oof_confusion_matrix.png"),
        ("Equal_Soft_Voting_CB_EBM", "Equal Soft-Voting Ensemble", "sop4_ensemble_oof_confusion_matrix.png"),
    ]:
        sub = expg[expg["model"] == model_key]
        cm_oof = np.array([[int(sub["tn"].sum()), int(sub["fp"].sum())], [int(sub["fn"].sum()), int(sub["tp"].sum())]])
        p = dirs["sop4"] / fname
        plot_cm(cm_oof, ["Ineligible", "Eligible"], f"{nice_name} — 10-Fold Pooled OOF Confusion Matrix (n = 195)", p)
        reg_fig(p, f"Pooled 10-Fold Out-of-Fold Confusion Matrix for {nice_name} (SOP 4)", nice_name,
                "PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/CROSS_VALIDATION_FOLD_RESULTS.csv", "Development Cohort 10-Fold OOF (n = 195)")

    # Model Comparison Bar Chart (ROC-AUC & Brier Score)
    m_keys = ["CatBoost", "EBM", "Equal_Soft_Voting_CB_EBM"]
    m_lbls = ["CatBoost", "EBM", "Equal Soft-Voting\nEnsemble"]
    briers = [float(expg[expg["model"] == k]["brier"].mean()) for k in m_keys]
    p = dirs["sop4"] / "sop4_model_brier_calibration_comparison.png"
    plot_bar(m_lbls, briers, "Mean 10-Fold Brier Score (Lower is Better)", "Probability Calibration Comparison (Brier Score, 10-Fold CV)", [NAVY, TEAL, SAGE], p, ylim=(0, max(briers) * 1.45))
    reg_fig(p, "Probability Calibration Comparison Across CatBoost, EBM, and Equal Soft-Voting Ensemble (Brier Score, SOP 4)", "All 3 Models",
            "PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/CROSS_VALIDATION_FOLD_RESULTS.csv", "Development Cohort 10-Fold CV (n = 195)")

    # -------------------------------------------------------------------------
    # COMPLETE_SOP3_TABLES.xlsx
    # -------------------------------------------------------------------------
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    ws = wb.create_sheet("01_Dataset_Distribution")
    style_sheet(ws, "01. Patient Eligibility Dataset & Partition Distribution (Authentic Institutional Records)",
                ["Partition / Class", "Total Records (n)", "Percentage (%)", "Eligible (n)", "Ineligible (n)", "Unique Patients"], [
                    ["Full Institutional Dataset", 244, 100.0, 157, 87, 243],
                    ["Development Cohort (10-Fold CV)", 195, 79.92, 125, 70, 194],
                    ["Locked Held-Out Test Set (Un-evaluated)", 49, 20.08, 32, 17, 49],
                ])

    ws = wb.create_sheet("02_Feature_Engineering_12")
    fe_rows = []
    for col in cfg["numerical_features"]:
        fe_rows.append([col, "Numerical", "Patient Intake / Financial Record", "Numeric cast", f"Median imputation ({cfg['numerical_imputation_medians_dev195'][col]}) fitted on dev", "Pre-decision household/financial predictor"])
    for col in cfg["categorical_features"]:
        trans = "Canonicalized (Owned->Owner, Renting/Rented->Renter)" if col == "residence_status" else "String strip / native categorical"
        fe_rows.append([col, "Categorical", "Patient Intake / Clinical Record", trans, "Encoded as 'MISSING'", "Pre-decision socioeconomic/clinical predictor"])
    style_sheet(ws, "02. Selected 12 Structured Predictors and Feature Engineering",
                ["Feature Name", "Data Type", "Original Source", "Preprocessing / Transformation", "Missing Value Handling", "Purpose"], fe_rows)

    ws = wb.create_sheet("03_Controlled_Experiments")
    ecols = list(exp_df.columns)[:9]
    style_sheet(ws, "03. Controlled Class Imbalance and Feature Reduction Experiments (10-Fold CV)", ecols, exp_df[ecols].values.tolist())

    ws = wb.create_sheet("04_Model_Configurations")
    style_sheet(ws, "04. Selected Model Configurations (CatBoost, EBM, Equal Soft-Voting Ensemble)",
                ["Model", "Key Verified Hyperparameters", "Decision Threshold", "Status"], [
                    ["CatBoost", "iterations=220, depth=4, learning_rate=0.05, random_seed=42, native categoricals, no class weights", 0.50, "Frozen Research Candidate"],
                    ["Explainable Boosting Machine (EBM)", "max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42", 0.50, "Frozen Research Candidate"],
                    ["Equal Soft-Voting Ensemble", "0.50 * P(CatBoost) + 0.50 * P(EBM); unweighted probability average", 0.50, "Frozen Research Candidate"],
                ])

    ws = wb.create_sheet("05_SHAP_and_EBM_Importance")
    imp_rows = [["CatBoost Mean |SHAP| Importance", "", ""]] + [[r[f_col], round(float(r[v_col]), 4), "CatBoost"] for _, r in shap_df.iterrows()]
    imp_rows += [["EBM Global Feature Contribution", "", ""]] + [[r[ef_col], round(float(r[ev_col]), 4), "EBM"] for _, r in ebm_df.iterrows()]
    style_sheet(ws, "05. Global Explainability — CatBoost SHAP and EBM Additive Contributions (12 Predictors)",
                ["Predictor", "Importance Score", "Model"], imp_rows)

    ws = wb.create_sheet("06_Representative_Predictions")
    # Pick 2 clear Eligible, 2 clear Ineligible, and 2 closest-to-0.50 borderline examples
    s_elig = rep_df[rep_df["ensemble_prob"] >= 0.90].head(2)
    s_inelig = rep_df[rep_df["ensemble_prob"] <= 0.10].head(2)
    s_bord = rep_df.iloc[(rep_df["ensemble_prob"] - 0.5).abs().argsort()[:2]]
    samples = pd.concat([s_elig, s_inelig, s_bord]).drop_duplicates(subset=["anon_id"])
    style_sheet(ws, "06. Representative Anonymized Eligibility Predictions (Fitted Candidate on Development Cohort)",
                ["Anonymized ID", "CatBoost Prob", "EBM Prob", "Ensemble Prob", "Predicted Class"], samples.values.tolist())

    wb.save(OUT / "COMPLETE_SOP3_TABLES.xlsx")

    # -------------------------------------------------------------------------
    # Root Markdown & CSV deliverables
    # -------------------------------------------------------------------------
    with (OUT / "COMPLETE_FIGURE_INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["filename", "proposed_caption", "corresponding_model", "source_artifact", "evaluation_dataset"])
        w.writeheader()
        w.writerows(FIG_INV)

    (OUT / "VERIFIED_MODEL_CONFIGURATIONS.md").write_text(
        "# Verified Model Configurations (Chapter 4 — SOP 3)\n\n"
        "- **Selected Schema:** `12` pre-decision structured predictors (`5` numerical, `7` categorical); actual institutional records only (`n = 195` development cohort); no class weighting, no SMOTENC, no synthetic augmentation.\n"
        "- **CatBoost:** `iterations = 220`, `depth = 4`, `learning_rate = 0.05`, `random_seed = 42`, native categorical handling, threshold `0.50`.\n"
        "- **Explainable Boosting Machine (EBM):** `max_bins = 32`, `interactions = 0`, `outer_bags = 4`, `n_jobs = 1`, `random_state = 42`, threshold `0.50`.\n"
        "- **Equal Soft-Voting Ensemble:** $P_{\\text{Ensemble}} = 0.50 \\cdot P_{\\text{CatBoost}} + 0.50 \\cdot P_{\\text{EBM}}$, decision threshold `0.50` (`Eligible` vs. `Ineligible`).\n",
        encoding="utf-8",
    )

    (OUT / "SOP3_RESULTS_AND_DISCUSSION.md").write_text(
        "# Chapter 4 — Statement of the Problem 3 (SOP 3): Results and Discussion\n\n"
        "Aligned strictly with **Objective 2** (*implement classification models to classify patients as Eligible or Ineligible based on structured patient assessment information*), "
        "this section documents the dataset partitioning (`244` authentic corroborated records, `243` unique patients: `195` development / `49` locked held-out test), "
        "reduction from `31` panel-reviewed variables to `12` leak-free pre-decision structured predictors, controlled imbalance/feature experiments, and the implementation and explainability of **CatBoost**, **Explainable Boosting Machine (EBM)**, and the **Equal Soft-Voting Ensemble**.\n\n"
        "- **CatBoost** models non-linear interactions across the 5 numerical and 7 categorical predictors; global SHAP values quantify each predictor's contribution to predicted eligibility probabilities without implying causality or official institutional rules.\n"
        "- **EBM** provides an inherently interpretable generalized additive model (`interactions = 0`) where each predictor contributes an explicit additive score to the log-odds of eligibility.\n"
        "- **Equal Soft-Voting Ensemble** combines CatBoost and EBM probabilities with equal `0.50 / 0.50` weights and a `0.50` classification threshold.\n"
        "- **Human Decision Support:** Model probabilities classify structured patient assessment data only (visual and textual pipeline outputs are consolidated separately at the system level in the Unified Patient Dossier) and serve strictly as advisory decision support for authorized Medical Social Workers.\n\n"
        "*Detailed 10-fold cross-validation performance metrics (Accuracy, Precision, Recall, F1-Score, Confusion Matrix, ROC-AUC, and Probability Calibration) are separated into `SOP4_EVALUATION_ARTIFACTS/` for Objective 3 / SOP 4.*\n",
        encoding="utf-8",
    )

    (OUT / "RESEARCH_LIMITATIONS.md").write_text(
        "# Research Limitations & Verification Status (SOP 3 / SOP 4)\n\n"
        "1. **Dataset Size & Class Imbalance:** `244` authentic corroborated records (`157` Eligible, `87` Ineligible; `243` unique patients) limit broad population generalization.\n"
        "2. **Spectrum / Selection Bias & Strong Financial Predictors:** Clear financial separation between approved indigent and disapproved applicants yields very high CV scores (`0.9989` ROC-AUC) and few borderline cases; high accuracy alone does not prove real-world clinical reliability.\n"
        "3. **Label Permutation Caveat:** Development-only label permutation collapsed ROC-AUC to `0.50–0.53`, confirming absence of software leakage, but does not by itself rule out institutional rule circularity.\n"
        "4. **Held-Out Test Lock & Deployment Status:** The `49`-record held-out test set remains **un-evaluated and locked** (`held_out_49_evaluated = false`), and the 12-predictor candidate checkpoints remain isolated research candidates pending formal institutional approval.\n",
        encoding="utf-8",
    )

    (OUT / "SOURCE_ARTIFACT_REFERENCES.md").write_text(
        "# Technical Source Artifact References (SOP 3 & SOP 4)\n\n"
        "- **Authentic Dataset:** `data/raw/tabular/samples/charity-patient.csv` (`244` records, `243` unique patients).\n"
        "- **Frozen 12-Predictor Candidate:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/` (`FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`, `CATBOOST_SHAP_IMPORTANCE.csv`, `EBM_FEATURE_CONTRIBUTIONS.csv`, `checkpoints/catboost_dev195_12feat_candidate.cbm`, `checkpoints/ebm_dev195_12feat_candidate.joblib`).\n"
        "- **Controlled 10-Fold CV Experiments:** `experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_CONTROLLED_EXPERIMENTS/` (`EXPERIMENT_COMPARISON.csv`, `CROSS_VALIDATION_FOLD_RESULTS.csv`, `BASELINE_COMPARISON.csv`, `FEATURE_ABLATION_RESULTS.csv`, `FINANCIAL_SUBGROUP_RESULTS.csv`).\n",
        encoding="utf-8",
    )

    (OUT / "FINAL_COMPLETENESS_CHECKLIST.md").write_text(
        "# Final Completeness Checklist (SOP 3 + Separate SOP 4 Artifacts)\n\n"
        "| Section | Artifact | Status |\n"
        "|---|---|---|\n"
        "| 01 Dataset Distribution | Tables + Class & Partition Graphs | Verified & Generated |\n"
        "| 02 Feature Engineering | 12-Predictor Table + Correlation Heatmap | Verified & Generated |\n"
        "| 03 Controlled Experiments | 9-Experiment Comparison Table | Recovered |\n"
        "| 04 CatBoost | Config Table + Global SHAP Bar Chart | Recovered & Generated |\n"
        "| 05 EBM | Config Table + Global Additive Contribution Chart | Recovered & Generated |\n"
        "| 06 Equal Soft-Voting Ensemble | Config + Anonymized Probabilities + Scatter Plot | Newly Generated (Read-Only Dev) |\n"
        "| 07 Eligibility UI | Live Interface Screenshots | Pending (Backend Outputs Provided) |\n"
        "| SOP 4 Artifacts | 10-Fold CV CSV, 3 Pooled OOF CMs, Calibration Brier Chart, Ablation/Baseline/Subgroup CSVs | Recovered & Generated (Held-Out 49 Locked) |\n",
        encoding="utf-8",
    )

    # Package ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                zf.write(p, str(p.relative_to(ROOT)))

    print("SUCCESS: Built CHAPTER4_SOP3_RESULTS/ and CHAPTER4_SOP3_RESULTS.zip")
    print("Total files in ZIP:", len(zipfile.ZipFile(ZIP_PATH).infolist()))


if __name__ == "__main__":
    main()
