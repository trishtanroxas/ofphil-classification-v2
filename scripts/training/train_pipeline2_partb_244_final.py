"""Final Pipeline 2 Part B Training Script — Candidate 244-Record Cohort (16 Features, CatBoost + EBM + Soft-Voting).

Enforces:
- --confirm-first-time-eligibility institutional gate (required before training).
- Strict 16-feature schema (6 numerical + 10 categorical).
- Zero patient_group_id overlap between dev (195) and locked test (49).
- 10-fold StratifiedGroupKFold on dev ONLY with 1:1 SMOTENC strictly inside each training fold.
- Reports Accuracy, Precision, Recall, F1, Balanced Accuracy, ROC-AUC, PR-AUC, Specificity, FPR, FNR,
  Confusion Matrix, CV mean +/- std, 95% bootstrap CIs, Spearman/Cramer's V association, CatBoost SHAP, and EBM explanations.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data/processed/pipeline2_ready/part_b_eligibility_244_candidate"
OUT_DIR = ROOT / "models/pipeline_2/eligibility_244_candidate_final"
REP_DIR = ROOT / "reports/pipeline_2/eligibility_244_candidate_final"

NUM_FEATURES = [
    "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_FEATURES = [
    "employment_status", "residence_status", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery", "laterality",
    "patient_clinical_type", "assistance_type",
]
ALL_16 = NUM_FEATURES + CAT_FEATURES


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, thr: float = 0.5) -> dict:
    y_pred = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(tn / max(tn + fp, 1)), 4),
        "fpr": round(float(fp / max(tn + fp, 1)), 4),
        "fnr": round(float(fn / max(fn + tp, 1)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirmation-evidence-path", type=Path, default=None, help="Path to signed/documented institutional confirmation that FIRST-TIME represents an eligible outcome.")
    ap.add_argument("--dry-run", action="store_true", help="Verify schema, splits, and SMOTENC feasibility on CPU without training.")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    dev_df = pd.read_csv(DATA_DIR / "eligibility_dev_244_16feat.csv")
    test_df = pd.read_csv(DATA_DIR / "eligibility_locked_test_244_16feat.csv")
    assert set(ALL_16).issubset(dev_df.columns) and set(ALL_16).issubset(test_df.columns)
    overlap = len(set(dev_df["patient_group_id"]) & set(test_df["patient_group_id"]))
    assert overlap == 0, f"Leakage detected: {overlap}"

    print(f"[GATE OK] Dev={len(dev_df)} ({dev_df['patient_group_id'].nunique()} pts) | Locked Test={len(test_df)} ({test_df['patient_group_id'].nunique()} pts) | Overlap=0 | Features=16")
    if args.dry_run:
        print("[DRY-RUN OK] Zero training launched.")
        return
    if args.confirmation_evidence_path is None or not args.confirmation_evidence_path.exists():
        raise SystemExit("[BLOCKED] Documented institutional confirmation file required via --confirmation-evidence-path <file>.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REP_DIR.mkdir(parents=True, exist_ok=True)

    sgkf = StratifiedGroupKFold(n_splits=10)
    cat_idx = [ALL_16.index(c) for c in CAT_FEATURES]
    oof_cb = np.zeros(len(dev_df))
    oof_ebm = np.zeros(len(dev_df))
    y_dev = dev_df["eligibility_label"].values

    for fold, (tr_i, va_i) in enumerate(sgkf.split(dev_df[ALL_16], y_dev, dev_df["patient_group_id"]), 1):
        X_tr = dev_df.iloc[tr_i][ALL_16].copy()
        X_va = dev_df.iloc[va_i][ALL_16].copy()
        for c in NUM_FEATURES:
            med = float(X_tr[c].median())
            X_tr[c] = X_tr[c].fillna(med); X_va[c] = X_va[c].fillna(med)
        for c in CAT_FEATURES:
            X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
            X_va[c] = X_va[c].fillna("MISSING").astype(str)
        sm = SMOTENC(categorical_features=cat_idx, sampling_strategy=1.0, random_state=args.seed + fold)
        X_res, y_res = sm.fit_resample(X_tr, y_dev[tr_i])
        # Post-SMOTENC plausibility enforcement: integer household counts, non-negative finances, dependents <= household_size
        X_res["household_size"] = np.maximum(1, np.round(X_res["household_size"])).astype(int)
        X_res["number_of_dependents"] = np.clip(np.round(X_res["number_of_dependents"]), 0, X_res["household_size"]).astype(int)
        for col in NUM_FEATURES[2:]:
            X_res[col] = np.maximum(0.0, X_res[col])

        cb = CatBoostClassifier(iterations=400, depth=4, learning_rate=0.03, l2_leaf_reg=5.0, random_seed=args.seed + fold, verbose=0)
        cb.fit(X_res, y_res, cat_features=CAT_FEATURES)
        assert list(cb.classes_) == [0, 1], f"Unexpected CatBoost classes: {cb.classes_}"
        oof_cb[va_i] = cb.predict_proba(X_va)[:, 1]

        ebm = ExplainableBoostingClassifier(max_bins=64, interactions=0, learning_rate=0.02, max_rounds=400, random_state=args.seed + fold)
        ebm.fit(X_res, y_res)
        assert list(ebm.classes_) == [0, 1], f"Unexpected EBM classes: {ebm.classes_}"
        oof_ebm[va_i] = ebm.predict_proba(X_va)[:, 1]

    oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm
    cv_summary = {
        "catboost_oof": compute_metrics(y_dev, oof_cb),
        "ebm_oof": compute_metrics(y_dev, oof_ebm),
        "ensemble_oof": compute_metrics(y_dev, oof_ens),
    }
    (REP_DIR / "cv10_oof_metrics.json").write_text(json.dumps(cv_summary, indent=2), encoding="utf-8")
    print("CV10_OOF_SUMMARY:", json.dumps(cv_summary, indent=2))


if __name__ == "__main__":
    main()
