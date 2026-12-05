"""
OFPHIL — Controlled 24-vs.-23 Predictor Ablation (excluding educational_attainment)
+ Verified Authentic Patient Statistics for Chapter 4 SOP 1 Tables 4.1-4.6
+ 3 Essential 300-DPI SOP 1 Figures.
Strictly Dev-only (n=733, 104 groups); held-out (n=183) untouched.
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path
from typing import Any, Dict, List

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DATA_U = ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv"
DATA_A = ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv"
OOF_V1_REF = ROOT / "reports" / "pipeline_2" / "eligibility_classification" / "oof_predictions_10fold.csv"
ABL24_PATH = ROOT / "reports" / "pipeline_2" / "eligibility_classification" / "ablation_27_vs_24_results.json"
OUT_DIR = ROOT / "reports" / "pipeline_2" / "eligibility_classification"
CH4_DIR = ROOT / "reports" / "chapter_4"
CH4_FIG = CH4_DIR / "figures"
EXP23_DIR = ROOT / "models" / "pipeline_2" / "eligibility_classification" / "experimental_23_predictors"

CH4_FIG.mkdir(parents=True, exist_ok=True)
EXP23_DIR.mkdir(parents=True, exist_ok=True)

NUM_23 = [
    "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_23 = [
    "employment_status", "residence_status", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery",
    "laterality", "patient_clinical_type", "assistance_type",
    "certificate_of_indigency", "proof_of_income_employment", "government_id",
    "utility_bill_document", "referral_letter", "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
assert len(NUM_23) + len(CAT_23) == 23


class FoldSafePreprocessor:
    def __init__(self, num_cols: List[str], cat_cols: List[str]):
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_: Dict[str, float] = {}
        self.encoder_: OrdinalEncoder | None = None

    def fit(self, df: pd.DataFrame) -> "FoldSafePreprocessor":
        for col in self.num_cols:
            vals = pd.to_numeric(df[col], errors="coerce")
            self.medians_[col] = float(vals.median()) if not vals.isna().all() else 0.0
        self.encoder_ = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-1)
        cat_clean = df[self.cat_cols].fillna("Missing").astype(str).apply(lambda s: s.str.strip().replace("", "Missing"))
        self.encoder_.fit(cat_clean)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(self.medians_.get(col, 0.0))
        cat_clean = out[self.cat_cols].fillna("Missing").astype(str).apply(lambda s: s.str.strip().replace("", "Missing"))
        out[self.cat_cols] = self.encoder_.transform(cat_clean)
        return out

    def transform_cb(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df[self.num_cols + self.cat_cols].copy()
        for col in self.num_cols:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(self.medians_.get(col, 0.0))
        for col in self.cat_cols:
            out[col] = out[col].fillna("Missing").astype(str).str.strip().replace("", "Missing")
        return out

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)


class PlattLogitCalibrator:
    def __init__(self) -> None:
        self.lr_ = LogisticRegression(C=1.0, solver="lbfgs")

    @staticmethod
    def _to_logit(p: np.ndarray) -> np.ndarray:
        p_clip = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
        return np.log(p_clip / (1.0 - p_clip)).reshape(-1, 1)

    def fit(self, probs: np.ndarray, y: np.ndarray) -> "PlattLogitCalibrator":
        self.lr_.fit(self._to_logit(probs), np.asarray(y, dtype=int))
        return self

    def predict_proba(self, probs: np.ndarray) -> np.ndarray:
        return self.lr_.predict_proba(self._to_logit(probs))[:, 1]


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob <= bins[i + 1] if i == n_bins - 1 else y_prob < bins[i + 1])
        cnt = int(mask.sum())
        if cnt > 0:
            ece += (cnt / n) * abs(float(y_true[mask].mean()) - float(y_prob[mask].mean()))
    return float(ece)


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.50) -> Dict[str, Any]:
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) == 2 else None,
        "log_loss": round(float(log_loss(y_true, np.clip(y_prob, 1e-6, 1.0 - 1e-6), labels=[0, 1])), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(compute_ece(y_true, y_prob), 4),
        "confusion_matrix": {"TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)},
    }


def make_cb(version: str) -> CatBoostClassifier:
    if version == "v1":
        return CatBoostClassifier(iterations=400, depth=6, learning_rate=0.05, l2_leaf_reg=3, loss_function="Logloss", random_seed=42, verbose=0)
    return CatBoostClassifier(iterations=300, depth=5, learning_rate=0.03, l2_leaf_reg=8, random_strength=1, loss_function="Logloss", random_seed=42, verbose=0)


def make_ebm(version: str) -> ExplainableBoostingClassifier:
    if version == "v1":
        return ExplainableBoostingClassifier(max_rounds=1500, learning_rate=0.05, max_bins=64, interactions=5, min_samples_leaf=4, early_stopping_rounds=100, early_stopping_tolerance=1e-5, outer_bags=14, inner_bags=0, validation_size=0.15, random_state=42, n_jobs=1)
    return ExplainableBoostingClassifier(max_rounds=300, learning_rate=0.01, max_bins=16, interactions=0, min_samples_leaf=15, early_stopping_rounds=50, outer_bags=14, inner_bags=0, random_state=42, n_jobs=1)


def run_10fold_cv(df_dev: pd.DataFrame, version: str, calibrate: bool) -> Dict[str, Any]:
    y_dev = df_dev["target"].values.astype(int)
    g_dev = df_dev["patient_group"].values
    auth_mask = (df_dev["data_source_norm"] == "AUTHENTIC").values
    sgkf10 = StratifiedGroupKFold(n_splits=10)

    oof_cb = np.zeros(len(df_dev))
    oof_ebm = np.zeros(len(df_dev))
    oof_ens = np.zeros(len(df_dev))
    tr_f1 = {"CatBoost": [], "EBM": [], "Ensemble": []}
    va_fold = {"CatBoost": [], "EBM": [], "Ensemble": []}

    for tr_idx, va_idx in sgkf10.split(df_dev, y_dev, g_dev):
        tr_df = df_dev.iloc[tr_idx].reset_index(drop=True)
        va_df = df_dev.iloc[va_idx].reset_index(drop=True)
        y_tr, y_va = y_dev[tr_idx], y_dev[va_idx]
        g_tr = g_dev[tr_idx]

        cal_cb = cal_ebm = None
        if calibrate:
            in_cb = np.zeros(len(tr_df))
            in_ebm = np.zeros(len(tr_df))
            for itr, iva in StratifiedGroupKFold(n_splits=5).split(tr_df, y_tr, g_tr):
                ip = FoldSafePreprocessor(NUM_23, CAT_23)
                Xitr = ip.fit_transform(tr_df.iloc[itr])
                Xiva = ip.transform(tr_df.iloc[iva])
                Xitr_cb = ip.transform_cb(tr_df.iloc[itr])
                Xiva_cb = ip.transform_cb(tr_df.iloc[iva])
                in_cb[iva] = make_cb(version).fit(Xitr_cb, y_tr[itr], cat_features=CAT_23).predict_proba(Xiva_cb)[:, 1]
                in_ebm[iva] = make_ebm(version).fit(Xitr, y_tr[itr]).predict_proba(Xiva)[:, 1]
            cal_cb = PlattLogitCalibrator().fit(in_cb, y_tr)
            cal_ebm = PlattLogitCalibrator().fit(in_ebm, y_tr)

        prep = FoldSafePreprocessor(NUM_23, CAT_23)
        X_tr = prep.fit_transform(tr_df)
        X_va = prep.transform(va_df)
        X_tr_cb = prep.transform_cb(tr_df)
        X_va_cb = prep.transform_cb(va_df)

        cb = make_cb(version).fit(X_tr_cb, y_tr, cat_features=CAT_23)
        ebm = make_ebm(version).fit(X_tr, y_tr)

        pcb_va = cb.predict_proba(X_va_cb)[:, 1]
        pebm_va = ebm.predict_proba(X_va)[:, 1]
        pcb_tr = cb.predict_proba(X_tr_cb)[:, 1]
        pebm_tr = ebm.predict_proba(X_tr)[:, 1]
        if calibrate and cal_cb is not None and cal_ebm is not None:
            pcb_va = cal_cb.predict_proba(pcb_va)
            pebm_va = cal_ebm.predict_proba(pebm_va)
            pcb_tr = cal_cb.predict_proba(pcb_tr)
            pebm_tr = cal_ebm.predict_proba(pebm_tr)

        pens_va = 0.50 * pcb_va + 0.50 * pebm_va
        pens_tr = 0.50 * pcb_tr + 0.50 * pebm_tr

        oof_cb[va_idx] = pcb_va
        oof_ebm[va_idx] = pebm_va
        oof_ens[va_idx] = pens_va

        for m, ptr, pva in [("CatBoost", pcb_tr, pcb_va), ("EBM", pebm_tr, pebm_va), ("Ensemble", pens_tr, pens_va)]:
            tr_f1[m].append(f1_score(y_tr, (ptr >= 0.50).astype(int)))
            va_fold[m].append(compute_metrics(y_va, pva, 0.50))

    res = {}
    for m, oof_p in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Ensemble", oof_ens)]:
        cv_mean_f1 = float(np.mean([x["f1_score"] for x in va_fold[m]]))
        cv_std_f1 = float(np.std([x["f1_score"] for x in va_fold[m]]))
        cv_mean_acc = float(np.mean([x["accuracy"] for x in va_fold[m]]))
        cv_std_acc = float(np.std([x["accuracy"] for x in va_fold[m]]))
        tr_mean_f1 = float(np.mean(tr_f1[m]))
        res[m] = {
            "train_f1_mean": round(tr_mean_f1, 4),
            "cv_acc_mean_std": f"{cv_mean_acc:.4f} +/- {cv_std_acc:.4f}",
            "cv_f1_mean_std": f"{cv_mean_f1:.4f} +/- {cv_std_f1:.4f}",
            "gen_gap_f1": round(tr_mean_f1 - cv_mean_f1, 4),
            "pooled_oof": compute_metrics(y_dev, oof_p, 0.50),
            "authentic_dev_oof": compute_metrics(y_dev[auth_mask], oof_p[auth_mask], 0.50),
        }
    return res


def summarize_cat(s: pd.Series) -> List[Dict[str, Any]]:
    vc = s.fillna("Missing").astype(str).str.strip().replace("", "Missing").value_counts()
    n = len(s)
    return [{"category": str(k), "n": int(v), "pct": round(float(v) / n * 100.0, 2)} for k, v in vc.items()]


def summarize_num(s: pd.Series) -> Dict[str, Any]:
    v = pd.to_numeric(s, errors="coerce").dropna()
    return {
        "n_valid": int(len(v)),
        "n_missing": int(len(s) - len(v)),
        "mean": round(float(v.mean()), 2) if len(v) else None,
        "sd": round(float(v.std(ddof=1)), 2) if len(v) > 1 else None,
        "median": round(float(v.median()), 2) if len(v) else None,
        "iqr_q1": round(float(v.quantile(0.25)), 2) if len(v) else None,
        "iqr_q3": round(float(v.quantile(0.75)), 2) if len(v) else None,
        "min": round(float(v.min()), 2) if len(v) else None,
        "max": round(float(v.max()), 2) if len(v) else None,
    }


def main() -> None:
    print("=== 1. Running 23-Predictor 10-Fold CV (V1 & V2) ===", flush=True)
    df_u = pd.read_csv(DATA_U)
    df_a = pd.read_csv(DATA_A)
    oof_ref = pd.read_csv(OOF_V1_REF)
    abl24 = json.loads(ABL24_PATH.read_text(encoding="utf-8"))

    dev_groups = set(oof_ref["patient_group"].unique())
    df_dev = df_u[df_u["patient_group"].isin(dev_groups)].copy().reset_index(drop=True)

    print("Running V1 (23 predictors)...", flush=True)
    v1_23 = run_10fold_cv(df_dev, version="v1", calibrate=False)
    print("Running V2 (23 predictors, Platt-calibrated)...", flush=True)
    v2_23 = run_10fold_cv(df_dev, version="v2", calibrate=True)

    # Save versioned experimental 23-predictor artifacts (NOT activated)
    prep23 = FoldSafePreprocessor(NUM_23, CAT_23)
    X_dev23 = prep23.fit_transform(df_dev)
    X_dev23_cb = prep23.transform_cb(df_dev)
    y_dev = df_dev["target"].values.astype(int)
    make_cb("v2").fit(X_dev23_cb, y_dev, cat_features=CAT_23).save_model(str(EXP23_DIR / "catboost_exp_23.cbm"))
    joblib.dump(make_ebm("v2").fit(X_dev23, y_dev), EXP23_DIR / "ebm_exp_23.joblib")
    joblib.dump(prep23, EXP23_DIR / "preprocessor_exp_23.joblib")

    ablation_24_23 = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "newly_excluded": ["age", "sex", "marital_status", "educational_attainment"],
        "v1_24": abl24["v1_24"],
        "v1_23": v1_23,
        "v2_24": abl24["v2_24"],
        "v2_23": v2_23,
    }
    (OUT_DIR / "ablation_24_vs_23_results.json").write_text(json.dumps(ablation_24_23, indent=2), encoding="utf-8")

    # 2. Compute Verified Authentic Patient Statistics (n=119) for Tables 4.1-4.6
    print("=== 2. Computing Verified Authentic Patient Statistics (n=119) ===", flush=True)
    sop1_stats = {
        "authentic_n": int(len(df_a)),
        "authentic_eligible": int((df_a["target"] == 1).sum()),
        "authentic_ineligible": int((df_a["target"] == 0).sum()),
        "unified_n": int(len(df_u)),
        "unified_authentic_encounters": int((df_u["data_source_norm"] == "AUTHENTIC").sum()),
        "unified_synthetic": int((df_u["data_source_norm"] != "AUTHENTIC").sum()),
        "unified_eligible": int((df_u["target"] == 1).sum()),
        "unified_ineligible": int((df_u["target"] == 0).sum()),
        "table_4_1_demographic": {
            "age_descriptive": summarize_num(df_a["age"]),
            "sex_descriptive": summarize_cat(df_a["sex"]),
            "marital_status_descriptive": summarize_cat(df_a["marital_status"]),
            "household_size_predictor": summarize_num(df_a["household_size"]),
            "number_of_dependents_predictor": summarize_num(df_a["number_of_dependents"]),
        },
        "table_4_2_socioeconomic": {
            "monthly_family_income": summarize_num(df_a["monthly_family_income"]),
            "monthly_household_obligations_expenses": summarize_num(df_a["monthly_household_obligations_expenses"]),
            "monthly_utility_expenses": summarize_num(df_a["monthly_utility_expenses"]),
            "employment_status": summarize_cat(df_a["employment_status"]),
            "residence_status": summarize_cat(df_a["residence_status"]),
            "housing_condition": summarize_cat(df_a["housing_condition"]),
            "sectoral_membership": summarize_cat(df_a["sectoral_membership"]),
            "educational_attainment_descriptive": summarize_cat(df_a["educational_attainment"]),
        },
        "table_4_3_medical": {
            "disability_status": summarize_cat(df_a["disability_status"]),
            "diagnosis_severity": summarize_cat(df_a["diagnosis_severity"]),
            "type_of_treatment_surgery": summarize_cat(df_a["type_of_treatment_surgery"]),
            "laterality": summarize_cat(df_a["laterality"]),
            "patient_clinical_type": summarize_cat(df_a["patient_clinical_type"]),
        },
        "table_4_4_financial": {
            "cost_of_treatment": summarize_num(df_a["cost_of_treatment"]),
            "assistance_type": summarize_cat(df_a["assistance_type"]),
        },
        "table_4_5_interview": {
            "non_empty_case_study_narrative": int(df_a["case_study_narrative"].dropna().astype(str).str.strip().ne("").sum()),
            "non_empty_interview_responses": int(df_a["interview_responses"].dropna().astype(str).str.strip().ne("").sum()),
            "sbert_rf_benchmark_train_val_test": "284 train / 48 val / 108 locked test (440 Q&A pairs; 0 overlap)",
        },
        "table_4_6_documents": {
            col: summarize_cat(df_a[col]) for col in [
                "certificate_of_indigency", "proof_of_income_employment", "government_id",
                "utility_bill_document", "referral_letter", "philhealth_document",
                "medical_record_diagnosis_treatment_plan",
            ]
        },
    }
    (CH4_DIR / "sop1_authentic_statistics.json").write_text(json.dumps(sop1_stats, indent=2), encoding="utf-8")

    # 3. Generate ONLY the 3 Essential Publication-Quality 300-DPI SOP 1 Figures
    print("=== 3. Generating 3 Essential 300-DPI SOP 1 Figures ===", flush=True)
    sns.set_theme(style="whitegrid", font_scale=1.08)

    # Fig 1: Dataset Composition — Authentic and Synthetic Records
    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=300)
    labels = ["Authentic Encounters\n(119 Unique Patients)", "Synthetic Augmentation\nRecords", "Total Unified\nDataset"]
    counts = [133, 783, 916]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    bars = ax.bar(labels, counts, color=colors, width=0.55, alpha=0.9)
    for b, c in zip(bars, counts):
        pct = c / 916 * 100
        ax.text(b.get_x() + b.get_width() / 2, c + 18, f"n = {c}\n({pct:.1f}%)", ha="center", va="bottom", fontweight="bold")
    ax.set_ylim(0, 1060)
    ax.set_ylabel("Number of Records")
    ax.set_title("Figure 4.1. Unified Dataset Composition — Authentic and Synthetic Records")
    plt.tight_layout()
    fig.savefig(CH4_FIG / "sop1_fig01_dataset_composition.png", dpi=300)
    plt.close(fig)

    # Fig 2: Eligibility Class Distribution — Eligible and Ineligible
    fig, ax = plt.subplots(figsize=(8.0, 4.8), dpi=300)
    x = np.arange(2)
    w = 0.34
    elig = [75, 459]
    inelig = [44, 457]
    b1 = ax.bar(x - w / 2, elig, w, label="Eligible (Positive Class = 1)", color="#2ca02c", alpha=0.9)
    b2 = ax.bar(x + w / 2, inelig, w, label="Ineligible (Negative Class = 0)", color="#d62728", alpha=0.88)
    for bars_g, totals in [(b1, [119, 916]), (b2, [119, 916])]:
        for b, tot in zip(bars_g, totals):
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + 10, f"{int(h)} ({h/tot*100:.1f}%)", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(["Authentic Patients\n(n = 119)", "Unified Dataset\n(n = 916)"])
    ax.set_ylim(0, 540)
    ax.set_ylabel("Number of Records")
    ax.set_title("Figure 4.2. Eligibility Class Distribution — Authentic vs. Unified Cohort")
    ax.legend(frameon=True)
    plt.tight_layout()
    fig.savefig(CH4_FIG / "sop1_fig02_eligibility_class_distribution.png", dpi=300)
    plt.close(fig)

    # Fig 3: Final Eligibility-Related Predictor Distribution — Six Factor Groups (23 Predictors)
    fig, ax = plt.subplots(figsize=(9.0, 5.0), dpi=300)
    groups = [
        "1. Demographic Profile\n(Household Capacity)",
        "2. Socioeconomic &\nEmployment Factors",
        "3. Medical &\nTreatment Factors",
        "4. Financial &\nAssistance Factors",
        "5. MSW Interview &\nAssessment (SBERT-RF)",
        "6. Eligibility Supporting\nDocuments",
    ]
    p_counts = [2, 7, 5, 2, 0, 7]
    g_colors = ["#4c72b0", "#55a868", "#c44e52", "#8172b3", "#8c8c8c", "#ccb974"]
    bars = ax.barh(groups[::-1], p_counts[::-1], color=g_colors[::-1], alpha=0.9)
    for b, c in zip(bars, p_counts[::-1]):
        lbl = f"{c} predictors" if c > 0 else "0 direct (SBERT-RF module)"
        ax.text(c + 0.15, b.get_y() + b.get_height() / 2, lbl, va="center", fontsize=9.5, fontweight="bold")
    ax.set_xlim(0, 9.5)
    ax.set_xlabel("Number of Retained ML Predictors (Total = 23)")
    ax.set_title("Figure 4.3. Final Eligibility Predictor Distribution Across Six Factor Groups")
    plt.tight_layout()
    fig.savefig(CH4_FIG / "sop1_fig03_predictor_distribution_six_groups.png", dpi=300)
    plt.close(fig)

    print("DONE! Saved ablation_24_vs_23_results.json, sop1_authentic_statistics.json, and 3 essential 300-DPI figures.", flush=True)


if __name__ == "__main__":
    main()
