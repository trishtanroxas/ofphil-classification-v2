"""
OFPHIL Pipeline 2 Part B — SMOTENC Development-Only 10-Fold CV Benchmark.

Compares three imbalance strategies strictly on development data (eligibility_dev_10fold.csv):
  1. unbalanced: Original authentic folds, no class weighting
  2. class_weighted: Original authentic folds, balanced class weights
  3. smotenc_1to1: SMOTENC (1:1 ratio, 17 categorical predictors) strictly inside each training fold,
                   no automatic class weighting, with post-synthesis validity verification.

Locked test set is NEVER touched during this benchmark.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.utils.class_weight import compute_sample_weight

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility"
OUT_DIR = PROJECT_ROOT / "reports/pipeline_2/final_pretraining_verification"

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
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]
FEATURE_COLS = NUM_COLS + CAT_COLS
CAT_INDICES = list(range(len(NUM_COLS), len(FEATURE_COLS)))


def fit_transform_fold(tr_df: pd.DataFrame, va_df: pd.DataFrame):
    medians = {c: float(tr_df[c].median()) if tr_df[c].notna().any() else 0.0 for c in NUM_COLS}
    X_tr = tr_df[FEATURE_COLS].copy()
    X_va = va_df[FEATURE_COLS].copy()
    for c in NUM_COLS:
        X_tr[c] = X_tr[c].fillna(medians[c]).astype(float)
        X_va[c] = X_va[c].fillna(medians[c]).astype(float)
    for c in CAT_COLS:
        X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
        X_va[c] = X_va[c].fillna("MISSING").astype(str)
    return X_tr, X_va, medians


def apply_smotenc_fold(X_tr: pd.DataFrame, y_tr: np.ndarray, seed: int = 42):
    """Apply SMOTENC strictly on a training fold and validate synthetic rows."""
    n_auth = len(X_tr)
    smote = SMOTENC(
        categorical_features=CAT_INDICES,
        sampling_strategy=1.0,
        k_neighbors=5,
        random_state=seed,
    )
    X_res, y_res = smote.fit_resample(X_tr, y_tr)
    X_res = pd.DataFrame(X_res, columns=FEATURE_COLS)

    # Enforce realistic numerical constraints on synthetic rows
    for c in NUM_COLS:
        X_res[c] = pd.to_numeric(X_res[c], errors="coerce").clip(lower=0.0)
    X_res["household_size"] = np.round(X_res["household_size"]).clip(lower=1.0)
    X_res["number_of_dependents"] = np.round(X_res["number_of_dependents"]).clip(lower=0.0)
    # Cross-feature constraint: dependents cannot exceed household_size
    X_res["number_of_dependents"] = np.minimum(X_res["number_of_dependents"], X_res["household_size"])
    for c in CAT_COLS:
        X_res[c] = X_res[c].astype(str)

    # Verify categorical validity & numerical realism on synthetic rows
    X_syn = X_res.iloc[n_auth:]
    invalid_cat_count = 0
    for c in CAT_COLS:
        valid_vals = set(X_tr[c].unique())
        invalid_cat_count += int((~X_syn[c].isin(valid_vals)).sum())
    neg_num_count = int((X_syn[NUM_COLS] < 0).sum().sum())
    dep_gt_hh_count = int((X_syn["number_of_dependents"] > X_syn["household_size"]).sum())

    meta = {
        "auth_total": int(n_auth),
        "auth_eligible": int((y_tr == 1).sum()),
        "auth_ineligible": int((y_tr == 0).sum()),
        "syn_added": int(len(X_res) - n_auth),
        "after_total": int(len(X_res)),
        "after_eligible": int((y_res == 1).sum()),
        "after_ineligible": int((y_res == 0).sum()),
        "invalid_cat_values": invalid_cat_count,
        "negative_num_values": neg_num_count,
        "dep_gt_hh_violations": dep_gt_hh_count,
    }
    return X_res, y_res, meta


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    y_pred = (y_prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
    }


def run_strategy(dev_df: pd.DataFrame, strategy: str, seed: int = 42) -> dict:
    t0 = time.perf_counter()
    folds = sorted(dev_df["cv_fold"].unique())
    oof_cb = np.zeros(len(dev_df), dtype=float)
    oof_ebm = np.zeros(len(dev_df), dtype=float)
    oof_ens = np.zeros(len(dev_df), dtype=float)
    y_all = dev_df["target"].to_numpy()
    fold_logs = []

    for fold in folds:
        tr_idx = dev_df.index[dev_df["cv_fold"] != fold].to_numpy()
        va_idx = dev_df.index[dev_df["cv_fold"] == fold].to_numpy()
        tr = dev_df.loc[tr_idx].reset_index(drop=True)
        va = dev_df.loc[va_idx].reset_index(drop=True)

        X_tr, X_va, _ = fit_transform_fold(tr, va)
        y_tr = tr["target"].to_numpy()
        y_va = va["target"].to_numpy()

        fold_meta = {
            "fold": int(fold),
            "val_total": int(len(va)),
            "val_eligible": int((y_va == 1).sum()),
            "val_ineligible": int((y_va == 0).sum()),
        }

        if strategy == "smotenc_1to1":
            X_fit, y_fit, sm_meta = apply_smotenc_fold(X_tr, y_tr, seed=seed + int(fold))
            fold_meta.update(sm_meta)
            cb_weights = None
            ebm_sw = None
        elif strategy == "class_weighted":
            X_fit, y_fit = X_tr, y_tr
            cb_weights = "Balanced"
            ebm_sw = compute_sample_weight("balanced", y_fit)
        else:  # unbalanced
            X_fit, y_fit = X_tr, y_tr
            cb_weights = None
            ebm_sw = None

        cb = CatBoostClassifier(
            iterations=600,
            learning_rate=0.05,
            depth=6,
            l2_leaf_reg=3.0,
            loss_function="Logloss",
            eval_metric="AUC",
            auto_class_weights=cb_weights,
            random_seed=seed,
            verbose=0,
        )
        cb.fit(X_fit, y_fit, cat_features=CAT_COLS, eval_set=(X_va, y_va), early_stopping_rounds=50, verbose=False)

        ebm = ExplainableBoostingClassifier(
            interactions=5,
            max_rounds=2000,
            learning_rate=0.02,
            random_state=seed,
            n_jobs=1,
        )
        ebm.fit(X_fit, y_fit, sample_weight=ebm_sw)

        p_cb = cb.predict_proba(X_va)[:, 1]
        p_ebm = ebm.predict_proba(X_va)[:, 1]
        p_ens = 0.5 * p_cb + 0.5 * p_ebm

        oof_cb[va_idx] = p_cb
        oof_ebm[va_idx] = p_ebm
        oof_ens[va_idx] = p_ens
        fold_logs.append(fold_meta)

    return {
        "strategy": strategy,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "oof_catboost": compute_metrics(y_all, oof_cb),
        "oof_ebm": compute_metrics(y_all, oof_ebm),
        "oof_ensemble": compute_metrics(y_all, oof_ens),
        "fold_logs": fold_logs,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev_df = pd.read_csv(DATA_DIR / "eligibility_dev_10fold.csv")

    results = {}
    for strat in ["unbalanced", "class_weighted", "smotenc_1to1"]:
        print(f"Running 10-fold dev CV for strategy: {strat} ...", flush=True)
        results[strat] = run_strategy(dev_df, strat, seed=42)
        print(f"  Done {strat} in {results[strat]['elapsed_sec']}s", flush=True)

    out_path = OUT_DIR / "smotenc_dev_benchmark.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Save per-fold SMOTENC table as CSV for easy reporting
    pd.DataFrame(results["smotenc_1to1"]["fold_logs"]).to_csv(
        OUT_DIR / "smotenc_fold_distributions.csv", index=False
    )

    summary = {
        k: {
            "elapsed_sec": v["elapsed_sec"],
            "catboost": v["oof_catboost"],
            "ebm": v["oof_ebm"],
            "ensemble": v["oof_ensemble"],
        }
        for k, v in results.items()
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
