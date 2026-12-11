"""
OFPHIL Pipeline 2 Part B — Focused Overfitting, Leakage, Ablation & Shuffled-Label Diagnostics.

Runs STRICTLY on authentic development data (N=332, 16 predictors, 10-fold CV):
1. Single-feature 10-fold CV ROC-AUC & Accuracy for all 16 predictors
2. Targeted leave-one-out / group ablation on top predictors
3. Shuffled-label sanity test (verifies pipeline drops to ~0.50 AUC when labels are permuted)
4. Regularized CatBoost (depth 3-5, lr 0.01-0.03, l2 5-20) & simpler EBM (interactions=0/2, max_bins=32/64)
   comparing authentic-only vs SMOTENC inside training folds, logging Train vs Val gap!
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat"
OUT_DIR = PROJECT_ROOT / "reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS/diagnostics"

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


def prep_fold(tr: pd.DataFrame, va: pd.DataFrame, cols: list[str]):
    num_c = [c for c in cols if c in NUM_COLS]
    cat_c = [c for c in cols if c in CAT_COLS]
    meds = {c: float(tr[c].median()) if tr[c].notna().any() else 0.0 for c in num_c}
    X_tr = tr[cols].copy()
    X_va = va[cols].copy()
    for c in num_c:
        X_tr[c] = pd.to_numeric(X_tr[c], errors="coerce").fillna(meds[c]).astype(float)
        X_va[c] = pd.to_numeric(X_va[c], errors="coerce").fillna(meds[c]).astype(float)
    for c in cat_c:
        X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
        X_va[c] = X_va[c].fillna("MISSING").astype(str)
    return X_tr, X_va, cat_c


def eval_cb_cv(dev: pd.DataFrame, cols: list[str], y_override: np.ndarray | None = None,
               depth: int = 4, lr: float = 0.02, l2: float = 10.0, iters: int = 400, use_smote: bool = False):
    y_all = y_override if y_override is not None else dev["target"].to_numpy()
    oof = np.zeros(len(dev))
    tr_accs, va_accs = [], []
    cat_idx = [i for i, c in enumerate(cols) if c in CAT_COLS]
    for fold in sorted(dev["cv_fold"].unique()):
        tr_i = dev.index[dev["cv_fold"] != fold].to_numpy()
        va_i = dev.index[dev["cv_fold"] == fold].to_numpy()
        X_tr, X_va, cat_c = prep_fold(dev.loc[tr_i], dev.loc[va_i], cols)
        y_tr, y_va = y_all[tr_i], y_all[va_i]
        if use_smote and len(cat_idx) > 0:
            sm = SMOTENC(categorical_features=cat_idx, sampling_strategy=1.0, k_neighbors=5, random_state=42 + int(fold))
            X_fit, y_fit = sm.fit_resample(X_tr, y_tr)
            X_fit = pd.DataFrame(X_fit, columns=cols)
            for c in cols:
                if c in NUM_COLS:
                    X_fit[c] = pd.to_numeric(X_fit[c], errors="coerce").clip(lower=0.0)
                else:
                    X_fit[c] = X_fit[c].astype(str)
        else:
            X_fit, y_fit = X_tr, y_tr
        cb = CatBoostClassifier(
            iterations=iters, learning_rate=lr, depth=depth, l2_leaf_reg=l2,
            loss_function="Logloss", eval_metric="AUC", random_seed=42, verbose=0,
        )
        cb.fit(X_fit, y_fit, cat_features=cat_c, eval_set=(X_va, y_va), early_stopping_rounds=40, verbose=False)
        p_tr = cb.predict_proba(X_tr)[:, 1]
        p_va = cb.predict_proba(X_va)[:, 1]
        oof[va_i] = p_va
        tr_accs.append(accuracy_score(y_tr, (p_tr >= 0.5).astype(int)))
        va_accs.append(accuracy_score(y_va, (p_va >= 0.5).astype(int)))
    return {
        "train_acc_mean": round(float(np.mean(tr_accs)), 4),
        "val_acc_mean": round(float(np.mean(va_accs)), 4),
        "train_val_gap": round(float(np.mean(tr_accs) - np.mean(va_accs)), 4),
        "oof_acc": round(float(accuracy_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_bal_acc": round(float(balanced_accuracy_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_f1": round(float(f1_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_auc": round(float(roc_auc_score(y_all, oof)), 4),
    }


def eval_ebm_cv(dev: pd.DataFrame, cols: list[str], interactions: int = 0, max_bins: int = 32,
                max_rounds: int = 1000, lr: float = 0.01, use_smote: bool = False):
    y_all = dev["target"].to_numpy()
    oof = np.zeros(len(dev))
    tr_accs, va_accs = [], []
    cat_idx = [i for i, c in enumerate(cols) if c in CAT_COLS]
    for fold in sorted(dev["cv_fold"].unique()):
        tr_i = dev.index[dev["cv_fold"] != fold].to_numpy()
        va_i = dev.index[dev["cv_fold"] == fold].to_numpy()
        X_tr, X_va, _ = prep_fold(dev.loc[tr_i], dev.loc[va_i], cols)
        y_tr, y_va = y_all[tr_i], y_all[va_i]
        if use_smote and len(cat_idx) > 0:
            sm = SMOTENC(categorical_features=cat_idx, sampling_strategy=1.0, k_neighbors=5, random_state=42 + int(fold))
            X_fit, y_fit = sm.fit_resample(X_tr, y_tr)
            X_fit = pd.DataFrame(X_fit, columns=cols)
            for c in cols:
                if c in NUM_COLS:
                    X_fit[c] = pd.to_numeric(X_fit[c], errors="coerce").clip(lower=0.0)
                else:
                    X_fit[c] = X_fit[c].astype(str)
        else:
            X_fit, y_fit = X_tr, y_tr
        ebm = ExplainableBoostingClassifier(
            interactions=interactions, max_bins=max_bins, max_rounds=max_rounds,
            learning_rate=lr, min_samples_leaf=5, random_state=42, n_jobs=1,
        )
        ebm.fit(X_fit, y_fit)
        p_tr = ebm.predict_proba(X_tr)[:, 1]
        p_va = ebm.predict_proba(X_va)[:, 1]
        oof[va_i] = p_va
        tr_accs.append(accuracy_score(y_tr, (p_tr >= 0.5).astype(int)))
        va_accs.append(accuracy_score(y_va, (p_va >= 0.5).astype(int)))
    return {
        "train_acc_mean": round(float(np.mean(tr_accs)), 4),
        "val_acc_mean": round(float(np.mean(va_accs)), 4),
        "train_val_gap": round(float(np.mean(tr_accs) - np.mean(va_accs)), 4),
        "oof_acc": round(float(accuracy_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_bal_acc": round(float(balanced_accuracy_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_f1": round(float(f1_score(y_all, (oof >= 0.5).astype(int))), 4),
        "oof_auc": round(float(roc_auc_score(y_all, oof)), 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev = pd.read_csv(DATA_DIR / "eligibility_dev_10fold_16feat.csv")

    # 1. Single-feature 10-fold CV
    single_feat = {}
    for c in ALL_COLS:
        res = eval_cb_cv(dev, [c], depth=3, lr=0.05, l2=10.0, iters=60)
        single_feat[c] = {"oof_auc": res["oof_auc"], "oof_acc": res["oof_acc"]}
    single_sorted = dict(sorted(single_feat.items(), key=lambda kv: kv[1]["oof_auc"], reverse=True))

    # 2. Shuffled-label sanity test
    rng = np.random.default_rng(42)
    y_shuf = rng.permutation(dev["target"].to_numpy())
    shuf_res = eval_cb_cv(dev, ALL_COLS, y_override=y_shuf, depth=4, lr=0.03, l2=10.0, iters=100)

    # 3. Targeted ablation on top predictors
    ablation = {}
    for drop_c in ["monthly_family_income", "employment_status", "housing_condition", "assistance_type", "patient_clinical_type", "diagnosis_severity"]:
        ablation[f"drop_{drop_c}"] = eval_cb_cv(dev, [c for c in ALL_COLS if c != drop_c], depth=4, lr=0.03, l2=10.0, iters=150)

    # 4. Regularized CatBoost & EBM comparison (Authentic vs SMOTENC)
    reg_grid = {
        "cb_d3_l2_15_auth": eval_cb_cv(dev, ALL_COLS, depth=3, lr=0.02, l2=15.0, iters=250, use_smote=False),
        "cb_d3_l2_15_smote": eval_cb_cv(dev, ALL_COLS, depth=3, lr=0.02, l2=15.0, iters=250, use_smote=True),
        "cb_d4_l2_10_auth": eval_cb_cv(dev, ALL_COLS, depth=4, lr=0.02, l2=10.0, iters=250, use_smote=False),
        "cb_d4_l2_10_smote": eval_cb_cv(dev, ALL_COLS, depth=4, lr=0.02, l2=10.0, iters=250, use_smote=True),
        "ebm_int0_b32_auth": eval_ebm_cv(dev, ALL_COLS, interactions=0, max_bins=32, max_rounds=500, lr=0.02, use_smote=False),
        "ebm_int0_b32_smote": eval_ebm_cv(dev, ALL_COLS, interactions=0, max_bins=32, max_rounds=500, lr=0.02, use_smote=True),
        "ebm_int2_b64_auth": eval_ebm_cv(dev, ALL_COLS, interactions=2, max_bins=64, max_rounds=500, lr=0.02, use_smote=False),
        "ebm_int2_b64_smote": eval_ebm_cv(dev, ALL_COLS, interactions=2, max_bins=64, max_rounds=500, lr=0.02, use_smote=True),
    }

    report = {
        "single_feature_cv": single_sorted,
        "shuffled_label_sanity": shuf_res,
        "targeted_ablation": ablation,
        "regularization_and_smote_comparison": reg_grid,
    }
    (OUT_DIR / "part_b_generalization_diagnostics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
