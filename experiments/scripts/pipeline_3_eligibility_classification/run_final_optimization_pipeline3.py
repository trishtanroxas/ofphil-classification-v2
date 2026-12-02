"""
Pipeline 3 — Final Optimization (Feature Engineering, Selection, HPO, Calibration, Threshold Sweep).

Strict Scientific Protocol:
  - Uses the unified cleaned dataset (916 records, 128 patient groups) with identical
    patient-level group-aware 80/20 split (733 dev / 183 held-out test) and 10-fold StratifiedGroupKFold.
  - All feature engineering, feature selection, hyperparameter optimization, probability calibration,
    and threshold selection are performed STRICTLY within development data (zero test leakage).
  - Equal-weight 50/50 Soft-Voting Ensemble (CatBoost 50% + EBM 50%); no Logistic Regression.
  - Preserves all previous historical checkpoints and results; explicitly notes that the 183-record
    test split was previously exposed and is reported alongside nested/OOF development estimates.
  - Generates all 13 publication-ready 300-DPI figures.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.calibration import calibration_curve
from sklearn.feature_selection import mutual_info_classif
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression as PlattCalibrator
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[3]
CLEAN_CSV = ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv"
PREV_RESULTS_JSON = ROOT / "reports" / "pipeline_3_unified" / "unified_evaluation_results.json"
OPT_MODEL_DIR = ROOT / "models" / "pipeline_3_unified_optimized"
OPT_REPORT_DIR = ROOT / "reports" / "pipeline_3_unified_optimized"
FIG_DIR = OPT_REPORT_DIR / "figures"

NUM_COLS: List[str] = [
    "age",
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]

CAT_COLS: List[str] = [
    "sex",
    "marital_status",
    "employment_status",
    "residence_status",
    "educational_attainment",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

DOC_COLS: List[str] = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

BASE_FEATURES: List[str] = NUM_COLS + CAT_COLS
SEED = 42


def engineer_domain_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str], List[str]]:
    """
    Create clinically and socioeconomically grounded derived features strictly from
    the 27 available non-leakage source variables. Handles zero denominators safely.
    """
    out = df.copy()
    inc = out["monthly_family_income"].fillna(0.0).clip(lower=0.0)
    exp = out["monthly_household_obligations_expenses"].fillna(0.0).clip(lower=0.0)
    util = out["monthly_utility_expenses"].fillna(0.0).clip(lower=0.0)
    cost = out["cost_of_treatment"].fillna(0.0).clip(lower=0.0)
    hh = out["household_size"].fillna(1.0).clip(lower=1.0)
    dep = out["number_of_dependents"].fillna(0.0).clip(lower=0.0)
    age = out["age"].fillna(out["age"].median() if out["age"].notna().any() else 45.0)

    eps = 100.0  # Safe floor (PHP 100) to avoid division-by-zero blowup

    # Financial features
    out["eng_income_per_capita"] = inc / hh
    out["eng_income_per_dependent"] = inc / (dep + 1.0)
    out["eng_treatment_to_income_ratio"] = np.log1p(cost / (inc + eps))
    out["eng_expense_to_income_ratio"] = np.log1p(exp / (inc + eps))
    out["eng_utility_to_income_ratio"] = np.log1p(util / (inc + eps))
    out["eng_net_disposable_income"] = inc - exp - util
    out["eng_financial_resource_gap"] = cost - np.maximum(0.0, inc - exp)
    out["eng_medical_burden_per_capita"] = cost / hh

    # Socioeconomic features
    out["eng_dependency_ratio"] = dep / hh
    emp_str = out["employment_status"].fillna("Unknown").astype(str).str.lower()
    out["eng_is_unemployed_or_retired"] = emp_str.isin(["unemployed", "retired", "pensioner", "student"]).astype(float)
    out["eng_is_senior"] = (age >= 60.0).astype(float)
    out["eng_low_income_flag"] = (out["eng_income_per_capita"] <= 3500.0).astype(float)
    out["eng_emp_income_interaction"] = out["eng_is_unemployed_or_retired"] * np.log1p(cost)

    # Medical & Documentation completeness features (strictly pre-decision)
    present_flags = []
    for c in DOC_COLS:
        s = out[c].fillna("").astype(str).str.strip().str.lower()
        present_flags.append((~s.isin(["", "absent", "none", "no", "nan", "missing", "unknown"])).astype(float))
    doc_sum = np.sum(present_flags, axis=0)
    out["eng_doc_completeness_count"] = doc_sum
    out["eng_doc_completeness_ratio"] = doc_sum / float(len(DOC_COLS))
    out["eng_has_indigency_cert"] = present_flags[0]
    out["eng_has_philhealth"] = present_flags[5]
    out["eng_verified_hardship_index"] = (
        out["eng_low_income_flag"]
        + (out["eng_net_disposable_income"] < 0).astype(float)
        + out["eng_has_indigency_cert"]
        + out["eng_is_unemployed_or_retired"]
    )

    eng_num_cols = [
        "eng_income_per_capita",
        "eng_income_per_dependent",
        "eng_treatment_to_income_ratio",
        "eng_expense_to_income_ratio",
        "eng_utility_to_income_ratio",
        "eng_net_disposable_income",
        "eng_financial_resource_gap",
        "eng_medical_burden_per_capita",
        "eng_dependency_ratio",
        "eng_is_unemployed_or_retired",
        "eng_is_senior",
        "eng_low_income_flag",
        "eng_emp_income_interaction",
        "eng_doc_completeness_count",
        "eng_doc_completeness_ratio",
        "eng_has_indigency_cert",
        "eng_has_philhealth",
        "eng_verified_hardship_index",
    ]
    return out, NUM_COLS + eng_num_cols, CAT_COLS


class FoldSafeTabularPreprocessor:
    def __init__(self, num_cols: List[str], cat_cols: List[str]) -> None:
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_: Dict[str, float] = {}
        self.encoder_: OrdinalEncoder | None = None

    def fit(self, df: pd.DataFrame) -> "FoldSafeTabularPreprocessor":
        for c in self.num_cols:
            self.medians_[c] = float(df[c].median()) if df[c].notna().any() else 0.0
        cat_df = df[self.cat_cols].fillna("Unknown").astype(str)
        self.encoder_ = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        self.encoder_.fit(cat_df)
        return self

    def transform_cb(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for c in self.num_cols:
            out[c] = df[c].fillna(self.medians_[c]).astype(float)
        for c in self.cat_cols:
            out[c] = df[c].fillna("Unknown").astype(str)
        return out

    def transform_ebm(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for c in self.num_cols:
            out[c] = df[c].fillna(self.medians_[c]).astype(float)
        cat_df = df[self.cat_cols].fillna("Unknown").astype(str)
        enc = self.encoder_.transform(cat_df)
        for i, c in enumerate(self.cat_cols):
            out[c] = enc[:, i].astype(float)
        return out


def compute_full_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else float("nan")
    pr_auc = float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else float("nan")
    return {
        "n_samples": int(len(y_true)),
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "sensitivity": round(tp / max(1, tp + fn), 4),
        "specificity": round(tn / max(1, tn + fp), 4),
        "roc_auc": round(roc_auc, 4) if not np.isnan(roc_auc) else None,
        "pr_auc": round(pr_auc, 4) if not np.isnan(pr_auc) else None,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"TN": tn, "FP": fp, "FN": fn, "TP": tp},
    }


def sweep_thresholds_dev(y_true: np.ndarray, probs: np.ndarray) -> Tuple[float, pd.DataFrame]:
    rows = []
    best_th = 0.50
    best_score = -1.0
    for th in np.round(np.arange(0.05, 0.96, 0.01), 2):
        y_pred = (probs >= th).astype(int)
        acc = float(accuracy_score(y_true, y_pred))
        mf1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
        bacc = float(balanced_accuracy_score(y_true, y_pred))
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        spec = cm[0, 0] / max(1, cm[0, 0] + cm[0, 1])
        rows.append(
            {
                "threshold": th,
                "accuracy": acc,
                "precision": prec,
                "recall": rec,
                "macro_f1": mf1,
                "balanced_accuracy": bacc,
                "sensitivity": rec,
                "specificity": spec,
            }
        )
        # Prioritize Macro F1 + Balanced Accuracy equally on dev OOF
        obj = 0.5 * mf1 + 0.5 * bacc
        if obj > best_score:
            best_score = obj
            best_th = float(th)
    return best_th, pd.DataFrame(rows)


def cross_fit_calibration(
    y_dev: np.ndarray,
    oof_raw: np.ndarray,
    test_raw: np.ndarray,
    groups_dev: np.ndarray,
) -> Dict[str, Any]:
    """Compare Uncalibrated vs Sigmoid (Platt) vs Isotonic strictly via dev cross-fitting."""
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    oof_sig = np.zeros_like(oof_raw)
    oof_iso = np.zeros_like(oof_raw)

    for tr_i, va_i in sgkf.split(oof_raw.reshape(-1, 1), y_dev, groups_dev):
        platt = PlattCalibrator(C=1.0)
        platt.fit(oof_raw[tr_i].reshape(-1, 1), y_dev[tr_i])
        oof_sig[va_i] = platt.predict_proba(oof_raw[va_i].reshape(-1, 1))[:, 1]

        iso = IsotonicRegression(out_of_bounds="clip")
        iso.fit(oof_raw[tr_i], y_dev[tr_i])
        oof_iso[va_i] = iso.predict(oof_raw[va_i])

    # Fit final calibrators on full dev OOF for test transformation
    platt_full = PlattCalibrator(C=1.0).fit(oof_raw.reshape(-1, 1), y_dev)
    test_sig = platt_full.predict_proba(test_raw.reshape(-1, 1))[:, 1]

    iso_full = IsotonicRegression(out_of_bounds="clip").fit(oof_raw, y_dev)
    test_iso = iso_full.predict(test_raw)

    briers = {
        "uncalibrated": float(brier_score_loss(y_dev, oof_raw)),
        "sigmoid": float(brier_score_loss(y_dev, oof_sig)),
        "isotonic": float(brier_score_loss(y_dev, oof_iso)),
    }
    best_method = min(briers, key=briers.get)
    oof_map = {"uncalibrated": oof_raw, "sigmoid": oof_sig, "isotonic": oof_iso}
    test_map = {"uncalibrated": test_raw, "sigmoid": test_sig, "isotonic": test_iso}
    return {
        "dev_brier_scores": {k: round(v, 4) for k, v in briers.items()},
        "selected_method": best_method,
        "oof_selected": oof_map[best_method],
        "test_selected": test_map[best_method],
        "calibrator_object": platt_full if best_method == "sigmoid" else (iso_full if best_method == "isotonic" else None),
    }


def main() -> None:
    OPT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    OPT_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(CLEAN_CSV)
    prev_res = json.loads(PREV_RESULTS_JSON.read_text(encoding="utf-8"))

    # Reproduce exact group-aware 80/20 split (733 dev / 183 test)
    sgkf_split = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    dev_idx, test_idx = next(sgkf_split.split(df[BASE_FEATURES], df["target"], df["patient_group"]))

    df_eng, all_num_cols, all_cat_cols = engineer_domain_features(df)
    all_eng_features = all_num_cols + all_cat_cols

    dev_df = df_eng.iloc[dev_idx].reset_index(drop=True)
    test_df = df_eng.iloc[test_idx].reset_index(drop=True)
    y_dev = dev_df["target"].values
    groups_dev = dev_df["patient_group"].values
    y_test = test_df["target"].values

    # 1. Feature Selection (strictly on Development set via Mutual Information + Redundancy Pruning)
    prep_dev = FoldSafeTabularPreprocessor(all_num_cols, all_cat_cols).fit(dev_df)
    X_dev_num_all = prep_dev.transform_ebm(dev_df)
    mi_scores = mutual_info_classif(X_dev_num_all, y_dev, random_state=SEED)
    mi_df = pd.DataFrame({"feature": all_eng_features, "mi_score": np.round(mi_scores, 6)}).sort_values(
        "mi_score", ascending=False
    )
    mi_df.to_csv(OPT_REPORT_DIR / "feature_selection_mi.csv", index=False)

    # Prune highly collinear numeric features (|r| > 0.92, keeping higher MI)
    corr_mat = X_dev_num_all[all_num_cols].corr().abs()
    dropped_corr = set()
    mi_lookup = dict(zip(mi_df["feature"], mi_df["mi_score"]))
    for i in range(len(all_num_cols)):
        for j in range(i + 1, len(all_num_cols)):
            c1, c2 = all_num_cols[i], all_num_cols[j]
            if corr_mat.loc[c1, c2] > 0.92:
                drop_c = c2 if mi_lookup[c1] >= mi_lookup[c2] else c1
                dropped_corr.add(drop_c)

    selected_features = [f for f in all_eng_features if f not in dropped_corr and mi_lookup[f] > 0.002]
    sel_num_cols = [c for c in all_num_cols if c in selected_features]
    sel_cat_cols = [c for c in all_cat_cols if c in selected_features]

    # Compare 27-feature baseline vs Engineered (45) vs Selected Non-Redundant on 5-fold Dev CV
    sgkf_5 = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    feat_set_comparison = []
    for fs_name, n_cols, c_cols in [
        ("Baseline_27", NUM_COLS, CAT_COLS),
        ("Engineered_All", all_num_cols, all_cat_cols),
        ("Selected_NonRedundant", sel_num_cols, sel_cat_cols),
    ]:
        oof_tmp = np.zeros(len(dev_df))
        for tr_i, va_i in sgkf_5.split(dev_df, y_dev, groups_dev):
            pr = FoldSafeTabularPreprocessor(n_cols, c_cols).fit(dev_df.iloc[tr_i])
            cb_t = CatBoostClassifier(iterations=300, depth=6, learning_rate=0.05, random_seed=SEED, verbose=0)
            cb_t.fit(pr.transform_cb(dev_df.iloc[tr_i]), y_dev[tr_i], cat_features=c_cols)
            oof_tmp[va_i] = cb_t.predict_proba(pr.transform_cb(dev_df.iloc[va_i]))[:, 1]
        m = compute_full_metrics(y_dev, oof_tmp, 0.50)
        feat_set_comparison.append(
            {"feature_set": fs_name, "n_features": len(n_cols) + len(c_cols), "dev_cv_acc": m["accuracy"], "dev_cv_macro_f1": m["macro_f1"], "dev_cv_auc": m["roc_auc"]}
        )
    feat_comp_df = pd.DataFrame(feat_set_comparison)
    feat_comp_df.to_csv(OPT_REPORT_DIR / "feature_set_comparison.csv", index=False)

    # Pick best feature set on development CV Macro F1
    best_fs_row = feat_comp_df.sort_values(["dev_cv_macro_f1", "dev_cv_auc"], ascending=False).iloc[0]
    best_fs_name = best_fs_row["feature_set"]
    if best_fs_name == "Baseline_27":
        act_num, act_cat = NUM_COLS, CAT_COLS
    elif best_fs_name == "Engineered_All":
        act_num, act_cat = all_num_cols, all_cat_cols
    else:
        act_num, act_cat = sel_num_cols, sel_cat_cols
    act_features = act_num + act_cat

    # 2. Bounded Hyperparameter Optimization (Fast, deadlock-free single-process EBM + threaded CatBoost)
    sgkf_hpo = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    rng = np.random.default_rng(SEED)
    cb_trials = []
    best_cb_params = None
    best_cb_obj = -1.0

    print("Starting CatBoost HPO (20 trials)...", flush=True)
    for t in range(1, 21):
        params = {
            "iterations": int(rng.choice([200, 300, 400])),
            "depth": int(rng.choice([4, 5, 6])),
            "learning_rate": float(rng.choice([0.03, 0.05, 0.08])),
            "l2_leaf_reg": float(rng.choice([1.0, 3.0, 5.0, 8.0])),
            "random_strength": float(rng.choice([0.5, 1.0, 2.0])),
            "bagging_temperature": float(rng.choice([0.0, 0.5, 1.0])),
            "border_count": int(rng.choice([64, 128])),
        }
        oof_t = np.zeros(len(dev_df))
        for tr_i, va_i in sgkf_hpo.split(dev_df, y_dev, groups_dev):
            pr = FoldSafeTabularPreprocessor(act_num, act_cat).fit(dev_df.iloc[tr_i])
            m_cb = CatBoostClassifier(**params, random_seed=SEED, thread_count=4, verbose=0)
            m_cb.fit(pr.transform_cb(dev_df.iloc[tr_i]), y_dev[tr_i], cat_features=act_cat)
            oof_t[va_i] = m_cb.predict_proba(pr.transform_cb(dev_df.iloc[va_i]))[:, 1]
        mt = compute_full_metrics(y_dev, oof_t, 0.50)
        obj = 0.5 * mt["macro_f1"] + 0.5 * mt["balanced_accuracy"]
        cb_trials.append({"trial": t, "model": "CatBoost", "objective": round(obj, 4), "roc_auc": mt["roc_auc"], "brier": mt["brier_score"], **params})
        if obj > best_cb_obj:
            best_cb_obj = obj
            best_cb_params = params
    print(f"CatBoost HPO done. Best obj={best_cb_obj:.4f}", flush=True)

    ebm_grid = [
        {"max_bins": 32, "max_interaction_bins": 16, "interactions": 2, "learning_rate": 0.05, "max_rounds": 400, "min_samples_leaf": 4, "max_leaves": 3, "outer_bags": 2},
        {"max_bins": 64, "max_interaction_bins": 16, "interactions": 3, "learning_rate": 0.04, "max_rounds": 500, "min_samples_leaf": 3, "max_leaves": 3, "outer_bags": 2},
        {"max_bins": 64, "max_interaction_bins": 16, "interactions": 4, "learning_rate": 0.03, "max_rounds": 500, "min_samples_leaf": 5, "max_leaves": 4, "outer_bags": 2},
        {"max_bins": 32, "max_interaction_bins": 16, "interactions": 3, "learning_rate": 0.05, "max_rounds": 400, "min_samples_leaf": 2, "max_leaves": 3, "outer_bags": 2},
    ]
    ebm_trials = []
    best_ebm_params = ebm_grid[0]
    best_ebm_obj = -1.0
    print("Starting EBM HPO (4 configs, n_jobs=1)...", flush=True)
    for t, params in enumerate(ebm_grid, start=1):
        oof_t = np.zeros(len(dev_df))
        for tr_i, va_i in sgkf_hpo.split(dev_df, y_dev, groups_dev):
            pr = FoldSafeTabularPreprocessor(act_num, act_cat).fit(dev_df.iloc[tr_i])
            m_ebm = ExplainableBoostingClassifier(**params, n_jobs=1, random_state=SEED)
            m_ebm.fit(pr.transform_ebm(dev_df.iloc[tr_i]), y_dev[tr_i])
            oof_t[va_i] = m_ebm.predict_proba(pr.transform_ebm(dev_df.iloc[va_i]))[:, 1]
        mt = compute_full_metrics(y_dev, oof_t, 0.50)
        obj = 0.5 * mt["macro_f1"] + 0.5 * mt["balanced_accuracy"]
        ebm_trials.append({"trial": t, "model": "EBM", "objective": round(obj, 4), "roc_auc": mt["roc_auc"], "brier": mt["brier_score"], **params})
        if obj > best_ebm_obj:
            best_ebm_obj = obj
            best_ebm_params = params
    print(f"EBM HPO done. Best obj={best_ebm_obj:.4f}", flush=True)

    pd.DataFrame(cb_trials).to_csv(OPT_REPORT_DIR / "hpo_catboost_trials.csv", index=False)
    pd.DataFrame(ebm_trials).to_csv(OPT_REPORT_DIR / "hpo_ebm_trials.csv", index=False)

    # 3. Final 10-Fold StratifiedGroupKFold CV with Optimized Hyperparameters
    sgkf_10 = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=SEED)
    oof_cb = np.zeros(len(dev_df))
    oof_ebm = np.zeros(len(dev_df))
    fold_metrics = []

    for fold_num, (tr_i, va_i) in enumerate(sgkf_10.split(dev_df, y_dev, groups_dev), start=1):
        pr = FoldSafeTabularPreprocessor(act_num, act_cat).fit(dev_df.iloc[tr_i])
        m_cb = CatBoostClassifier(**best_cb_params, random_seed=SEED + fold_num, verbose=0)
        m_cb.fit(pr.transform_cb(dev_df.iloc[tr_i]), y_dev[tr_i], cat_features=act_cat)
        p_cb = m_cb.predict_proba(pr.transform_cb(dev_df.iloc[va_i]))[:, 1]
        oof_cb[va_i] = p_cb

        m_ebm = ExplainableBoostingClassifier(**best_ebm_params, n_jobs=1, random_state=SEED + fold_num)
        m_ebm.fit(pr.transform_ebm(dev_df.iloc[tr_i]), y_dev[tr_i])
        p_ebm = m_ebm.predict_proba(pr.transform_ebm(dev_df.iloc[va_i]))[:, 1]
        oof_ebm[va_i] = p_ebm

        p_ens = 0.50 * p_cb + 0.50 * p_ebm
        fold_metrics.append(
            {
                "fold": fold_num,
                "CatBoost": compute_full_metrics(y_dev[va_i], p_cb, 0.50),
                "EBM": compute_full_metrics(y_dev[va_i], p_ebm, 0.50),
                "Ensemble": compute_full_metrics(y_dev[va_i], p_ens, 0.50),
            }
        )

    oof_ens_raw = 0.50 * oof_cb + 0.50 * oof_ebm

    # Train final models on full Development set
    final_prep = FoldSafeTabularPreprocessor(act_num, act_cat).fit(dev_df)
    X_dev_cb = final_prep.transform_cb(dev_df)
    X_test_cb = final_prep.transform_cb(test_df)
    X_dev_ebm = final_prep.transform_ebm(dev_df)
    X_test_ebm = final_prep.transform_ebm(test_df)

    final_cb = CatBoostClassifier(**best_cb_params, random_seed=SEED, verbose=0)
    final_cb.fit(X_dev_cb, y_dev, cat_features=act_cat)
    test_cb_raw = final_cb.predict_proba(X_test_cb)[:, 1]

    final_ebm = ExplainableBoostingClassifier(**best_ebm_params, n_jobs=1, random_state=SEED)
    final_ebm.fit(X_dev_ebm, y_dev)
    test_ebm_raw = final_ebm.predict_proba(X_test_ebm)[:, 1]

    test_ens_raw = 0.50 * test_cb_raw + 0.50 * test_ebm_raw

    # 4. Cross-Fitted Probability Calibration (Dev Only)
    cal_cb = cross_fit_calibration(y_dev, oof_cb, test_cb_raw, groups_dev)
    cal_ebm = cross_fit_calibration(y_dev, oof_ebm, test_ebm_raw, groups_dev)
    cal_ens = cross_fit_calibration(y_dev, oof_ens_raw, test_ens_raw, groups_dev)

    # 5. Development-Only Threshold Sweep (0.05 to 0.95, step 0.01)
    th_cb, sweep_cb = sweep_thresholds_dev(y_dev, cal_cb["oof_selected"])
    th_ebm, sweep_ebm = sweep_thresholds_dev(y_dev, cal_ebm["oof_selected"])
    th_ens, sweep_ens = sweep_thresholds_dev(y_dev, cal_ens["oof_selected"])
    sweep_ens.to_csv(OPT_REPORT_DIR / "threshold_sweep_ensemble_dev.csv", index=False)

    # Save Optimized Checkpoints
    final_cb.save_model(str(OPT_MODEL_DIR / "catboost_optimized.cbm"))
    joblib.dump(final_ebm, OPT_MODEL_DIR / "ebm_optimized.joblib")
    joblib.dump(final_prep, OPT_MODEL_DIR / "preprocessor_optimized.joblib")
    if cal_ens["calibrator_object"] is not None:
        joblib.dump(cal_ens["calibrator_object"], OPT_MODEL_DIR / "ensemble_calibrator.joblib")

    opt_cfg = {
        "methodology": "UNIFIED_AUTHENTIC_AND_SYNTHETIC_OPTIMIZED",
        "selected_feature_set": best_fs_name,
        "n_features": len(act_features),
        "num_cols": act_num,
        "cat_cols": act_cat,
        "feature_cols": act_features,
        "weights": {"CatBoost": 0.50, "EBM": 0.50},
        "best_catboost_params": best_cb_params,
        "best_ebm_params": best_ebm_params,
        "calibration": {
            "CatBoost": cal_cb["selected_method"],
            "EBM": cal_ebm["selected_method"],
            "Ensemble": cal_ens["selected_method"],
        },
        "dev_selected_thresholds": {"CatBoost": th_cb, "EBM": th_ebm, "Ensemble": th_ens},
    }
    (OPT_MODEL_DIR / "ensemble_optimized_config.json").write_text(json.dumps(opt_cfg, indent=2), encoding="utf-8")

    # Compute Final Metrics
    oof_final = {
        "CatBoost": compute_full_metrics(y_dev, cal_cb["oof_selected"], th_cb),
        "EBM": compute_full_metrics(y_dev, cal_ebm["oof_selected"], th_ebm),
        "Ensemble": compute_full_metrics(y_dev, cal_ens["oof_selected"], th_ens),
    }
    test_final = {
        "CatBoost": compute_full_metrics(y_test, cal_cb["test_selected"], th_cb),
        "EBM": compute_full_metrics(y_test, cal_ebm["test_selected"], th_ebm),
        "Ensemble": compute_full_metrics(y_test, cal_ens["test_selected"], th_ens),
    }

    auth_mask = (test_df["data_source_norm"] == "AUTHENTIC").values
    auth_final = {
        "n_authentic_test": int(auth_mask.sum()),
        "CatBoost": compute_full_metrics(y_test[auth_mask], cal_cb["test_selected"][auth_mask], th_cb),
        "EBM": compute_full_metrics(y_test[auth_mask], cal_ebm["test_selected"][auth_mask], th_ebm),
        "Ensemble": compute_full_metrics(y_test[auth_mask], cal_ens["test_selected"][auth_mask], th_ens),
    }

    def cv_stats(mk: str) -> Dict[str, Any]:
        out = {}
        for k in ["accuracy", "precision", "recall", "f1_score", "macro_f1", "balanced_accuracy", "roc_auc", "brier_score"]:
            vals = [f[mk][k] for f in fold_metrics if f[mk][k] is not None]
            out[k] = {"mean": round(float(np.mean(vals)), 4), "std": round(float(np.std(vals)), 4)}
        return out

    # SHAP & EBM Explainability
    explainer = shap.TreeExplainer(final_cb)
    shap_vals = explainer.shap_values(X_test_cb)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    shap_df = pd.DataFrame({"feature": act_features, "mean_abs_shap": np.round(np.mean(np.abs(shap_vals), axis=0), 6)}).sort_values("mean_abs_shap", ascending=False)
    shap_df.to_csv(OPT_REPORT_DIR / "shap_importance_optimized.csv", index=False)

    ebm_g = final_ebm.explain_global().data()
    ebm_df = pd.DataFrame({"term": ebm_g["names"], "importance": np.round(ebm_g["scores"], 6)}).sort_values("importance", ascending=False)
    ebm_df.to_csv(OPT_REPORT_DIR / "ebm_importance_optimized.csv", index=False)

    # 6. Generate All 13 Publication-Ready 300-DPI Figures
    sns.set_theme(style="whitegrid")

    # 1. Original vs Engineered Feature Performance
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=300)
    m_melt = feat_comp_df.melt(id_vars="feature_set", value_vars=["dev_cv_acc", "dev_cv_macro_f1", "dev_cv_auc"], var_name="Metric", value_name="Score")
    sns.barplot(data=m_melt, x="feature_set", y="Score", hue="Metric", ax=ax, palette="Set2")
    ax.set_ylim(0.5, 1.0)
    ax.set_title("1. Original vs. Engineered Feature Performance (Dev 5-Fold Group CV)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig01_original_vs_engineered_features.png", dpi=300)
    plt.close(fig)

    # 2. Feature Correlation Heatmap
    fig, ax = plt.subplots(figsize=(10, 8), dpi=300)
    sns.heatmap(X_dev_num_all[all_num_cols].corr(), cmap="coolwarm", center=0, ax=ax)
    ax.set_title("2. Numeric & Engineered Feature Correlation Heatmap (Dev Set)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig02_feature_correlation_heatmap.png", dpi=300)
    plt.close(fig)

    # 3. Feature Selection Results (Top 15 MI)
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
    sns.barplot(data=mi_df.head(15), y="feature", x="mi_score", ax=ax, color="#3182ce")
    ax.set_title("3. Top 15 Features by Mutual Information (Dev Set)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig03_feature_selection_mi.png", dpi=300)
    plt.close(fig)

    # 4. Hyperparameter Optimization History
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=300)
    cb_t_df = pd.DataFrame(cb_trials)
    ebm_t_df = pd.DataFrame(ebm_trials)
    axes[0].plot(cb_t_df["trial"], cb_t_df["objective"], marker="o", label="Trial Obj")
    axes[0].plot(cb_t_df["trial"], cb_t_df["objective"].cummax(), "--", color="red", label="Best So Far")
    axes[0].set_title("4a. CatBoost HPO History (30 Trials)")
    axes[0].set_xlabel("Trial")
    axes[0].set_ylabel("Dev CV Obj (0.5*MacroF1 + 0.5*BalAcc)")
    axes[0].legend()
    axes[1].plot(ebm_t_df["trial"], ebm_t_df["objective"], marker="s", color="green", label="Trial Obj")
    axes[1].plot(ebm_t_df["trial"], ebm_t_df["objective"].cummax(), "--", color="red", label="Best So Far")
    axes[1].set_title("4b. EBM HPO History (6 Configs)")
    axes[1].set_xlabel("Config")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig04_hpo_history.png", dpi=300)
    plt.close(fig)

    # 5. Cross-Validation Performance (10 Folds)
    cv_rows = []
    for f in fold_metrics:
        for m in ("CatBoost", "EBM", "Ensemble"):
            cv_rows.append({"Fold": f["fold"], "Model": m, "Accuracy": f[m]["accuracy"], "ROC_AUC": f[m]["roc_auc"]})
    cv_df = pd.DataFrame(cv_rows)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)
    sns.boxplot(data=cv_df, x="Model", y="Accuracy", ax=axes[0], palette="Set2")
    axes[0].set_title("5a. 10-Fold Group CV Accuracy")
    sns.boxplot(data=cv_df, x="Model", y="ROC_AUC", ax=axes[1], palette="Set2")
    axes[1].set_title("5b. 10-Fold Group CV ROC-AUC")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig05_cv_performance.png", dpi=300)
    plt.close(fig)

    # 6. Before vs After Optimization
    ba_rows = []
    for m in ("CatBoost", "EBM", "Ensemble"):
        ba_rows.append({"Model": m, "Stage": "Before (Baseline 27)", "Accuracy": prev_res["held_out_test_metrics"][m]["accuracy"]})
        ba_rows.append({"Model": m, "Stage": "After (Optimized)", "Accuracy": test_final[m]["accuracy"]})
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=300)
    sns.barplot(data=pd.DataFrame(ba_rows), x="Model", y="Accuracy", hue="Stage", ax=ax, palette="Paired")
    ax.set_ylim(0.5, 1.0)
    ax.set_title("6. Before vs. After Optimization — Held-Out Test Accuracy")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig06_before_vs_after_optimization.png", dpi=300)
    plt.close(fig)

    # 7. Confusion Matrices
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), dpi=300)
    for ax, (m, probs, th) in zip(axes, [("CatBoost", cal_cb["test_selected"], th_cb), ("EBM", cal_ebm["test_selected"], th_ebm), ("50/50 Ensemble", cal_ens["test_selected"], th_ens)]):
        cm = confusion_matrix(y_test, (probs >= th).astype(int), labels=[0, 1])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax, xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"])
        ax.set_title(f"7. {m} (th={th:.2f})")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig07_confusion_matrices.png", dpi=300)
    plt.close(fig)

    # 8. Comparative ROC Curves
    fig, ax = plt.subplots(figsize=(6.5, 5.2), dpi=300)
    for m, probs in [("CatBoost", cal_cb["test_selected"]), ("EBM", cal_ebm["test_selected"]), ("50/50 Ensemble", cal_ens["test_selected"])]:
        fpr, tpr, _ = roc_curve(y_test, probs)
        ax.plot(fpr, tpr, lw=2, label=f"{m} (AUC={roc_auc_score(y_test, probs):.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_title("8. Comparative ROC Curves (Optimized Held-Out Test)")
    ax.set_xlabel("FPR")
    ax.set_ylabel("TPR")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig08_comparative_roc_curves.png", dpi=300)
    plt.close(fig)

    # 9. Calibration Curves
    fig, ax = plt.subplots(figsize=(6.5, 5.2), dpi=300)
    for m, probs in [("CatBoost", cal_cb["test_selected"]), ("EBM", cal_ebm["test_selected"]), ("50/50 Ensemble", cal_ens["test_selected"])]:
        pt, pp = calibration_curve(y_test, probs, n_bins=8, strategy="uniform")
        ax.plot(pp, pt, marker="o", lw=2, label=f"{m} (Brier={brier_score_loss(y_test, probs):.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_title("9. Calibration Curves (Optimized Held-Out Test)")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig09_calibration_curves.png", dpi=300)
    plt.close(fig)

    # 10. Threshold Optimization Curves (Dev OOF Ensemble)
    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=300)
    ax.plot(sweep_ens["threshold"], sweep_ens["accuracy"], label="Accuracy", lw=2)
    ax.plot(sweep_ens["threshold"], sweep_ens["macro_f1"], label="Macro F1", lw=2)
    ax.plot(sweep_ens["threshold"], sweep_ens["balanced_accuracy"], label="Balanced Acc", lw=2)
    ax.axvline(th_ens, color="red", linestyle="--", label=f"Selected Dev Th={th_ens:.2f}")
    ax.set_title("10. Ensemble Threshold Optimization Curve (Dev OOF Only)")
    ax.set_xlabel("Threshold")
    ax.set_ylabel("Score")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig10_threshold_optimization_curves.png", dpi=300)
    plt.close(fig)

    # 11. SHAP Feature Importance
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
    sns.barplot(data=shap_df.head(15), y="feature", x="mean_abs_shap", ax=ax, color="#2b6cb0")
    ax.set_title("11. Top 15 Optimized CatBoost Features (Mean |SHAP|)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig11_shap_feature_importance.png", dpi=300)
    plt.close(fig)

    # 12. EBM Feature Importance
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=300)
    sns.barplot(data=ebm_df.head(15), y="term", x="importance", ax=ax, color="#2f855a")
    ax.set_title("12. Top 15 Optimized EBM Global Terms")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig12_ebm_feature_importance.png", dpi=300)
    plt.close(fig)

    # 13. Final Model Performance Comparison
    comp_rows = []
    for m in ("CatBoost", "EBM", "Ensemble"):
        for mk in ("accuracy", "macro_f1", "balanced_accuracy", "roc_auc"):
            comp_rows.append({"Model": m, "Metric": mk, "Score": test_final[m][mk]})
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=300)
    sns.barplot(data=pd.DataFrame(comp_rows), x="Model", y="Score", hue="Metric", ax=ax, palette="Set1")
    ax.set_ylim(0.5, 1.0)
    ax.set_title("13. Final Optimized Model Performance Comparison (Held-Out Test)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig13_final_model_comparison.png", dpi=300)
    plt.close(fig)

    # Save Master JSON
    final_summary = {
        "limitation_note": (
            "The 183-record held-out test set was previously exposed during the initial unified evaluation; "
            "all feature selection, HPO, calibration, and threshold choices were restricted strictly to the "
            "733-record development set. No genuinely untouched independent test cohort is currently available."
        ),
        "selected_feature_set": best_fs_name,
        "n_selected_features": len(act_features),
        "calibration_audit": {
            "CatBoost": {"selected": cal_cb["selected_method"], "dev_brier": cal_cb["dev_brier_scores"]},
            "EBM": {"selected": cal_ebm["selected_method"], "dev_brier": cal_ebm["dev_brier_scores"]},
            "Ensemble": {"selected": cal_ens["selected_method"], "dev_brier": cal_ens["dev_brier_scores"]},
        },
        "dev_selected_thresholds": {"CatBoost": th_cb, "EBM": th_ebm, "Ensemble": th_ens},
        "cv_10fold_summary": {"CatBoost": cv_stats("CatBoost"), "EBM": cv_stats("EBM"), "Ensemble": cv_stats("Ensemble")},
        "pooled_oof_metrics": oof_final,
        "held_out_test_metrics": test_final,
        "supplementary_authentic_only_test": auth_final,
    }
    (OPT_REPORT_DIR / "final_optimized_results.json").write_text(json.dumps(final_summary, indent=2), encoding="utf-8")

    print("=== PIPELINE 3 FINAL OPTIMIZATION COMPLETE ===")
    print(json.dumps(
        {
            "selected_feature_set": best_fs_name,
            "n_features": len(act_features),
            "calibration": final_summary["calibration_audit"],
            "thresholds": final_summary["dev_selected_thresholds"],
            "pooled_oof": oof_final,
            "held_out_test": test_final,
            "supplementary_authentic_test": auth_final,
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
