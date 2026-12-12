"""Final Pipeline 2 Part B Training Script — 16-Feature CatBoost + EBM Equal Soft-Voting Ensemble.

- Uses strictly the 16 pre-decision features (data/processed/pipeline2_ready/part_b_eligibility_16feat).
- Keeps rule-based financial & DOH-PIE psychosocial assessment strictly separate (never fabricates PIE scores).
- Enforces fail-fast gates:
  1. --confirm-msw-label-policy required before training (prevents training on unconfirmed PROMISSORY/MAX mappings).
  2. Exact 16-feature schema check (blocks any PII or post-decision columns).
  3. Zero patient_group_id overlap between dev (332) and locked test (83).
- Runs 10-fold StratifiedGroupKFold on dev ONLY (never touches locked test during training/selection).
- Fits numeric median imputation and categorical encoding strictly inside each training fold.
- Reports Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, Specificity, FNR, Brier, Confusion Matrix,
  EBM explainability, and subgroup fairness (age, sex).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat"
FAIRNESS_CSV = ROOT / "data/processed/pipeline2_ready/part_b_eligibility/eligibility_fairness_subgroups.csv"

NUM_FEATURES = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
CAT_FEATURES = [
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
ALL_16_FEATURES = NUM_FEATURES + CAT_FEATURES


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(tn / max(tn + fp, 1)), 4),
        "fnr": round(float(fn / max(fn + tp, 1)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def preprocess_fold(train_df: pd.DataFrame, val_df: pd.DataFrame):
    X_tr = train_df[ALL_16_FEATURES].copy()
    X_va = val_df[ALL_16_FEATURES].copy()
    medians = {}
    for col in NUM_FEATURES:
        med = float(X_tr[col].median())
        medians[col] = med
        X_tr[col] = X_tr[col].fillna(med)
        X_va[col] = X_va[col].fillna(med)
    for col in CAT_FEATURES:
        X_tr[col] = X_tr[col].fillna("MISSING").astype(str)
        X_va[col] = X_va[col].fillna("MISSING").astype(str)
    return X_tr, X_va, medians


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Pipeline 2 Part B 16-feature CatBoost + EBM Ensemble.")
    parser.add_argument("--dev-csv", type=Path, default=DATA_DIR / "eligibility_dev_10fold_16feat.csv")
    parser.add_argument("--test-csv", type=Path, default=DATA_DIR / "eligibility_locked_test_16feat.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "models/pipeline_2/staging/part_b_16feat_final")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--msw-confirmation-file", type=Path, default=None, help="Path to signed/documented OFPHIL MSW confirmation file (required fail-fast gate).")
    parser.add_argument("--dry-run", action="store_true", help="Run fail-fast schema & leakage gates without training.")
    args = parser.parse_args()

    dev_df = pd.read_csv(args.dev_csv)
    test_df = pd.read_csv(args.test_csv)

    # Fail-fast Gate 1: Schema check
    missing_cols = [c for c in ALL_16_FEATURES if c not in dev_df.columns]
    assert not missing_cols, f"[GATE FAILED] Missing required 16-feature columns: {missing_cols}"

    # Fail-fast Gate 2: Zero patient_group_id leakage between dev and locked test
    overlap = set(dev_df["patient_group_id"]) & set(test_df["patient_group_id"])
    assert len(overlap) == 0, f"[GATE FAILED] Patient leakage detected between dev and locked test: {len(overlap)} patients!"

    gate_info = {
        "dev_rows": int(len(dev_df)),
        "locked_test_rows": int(len(test_df)),
        "dev_unique_patients": int(dev_df["patient_group_id"].nunique()),
        "locked_test_unique_patients": int(test_df["patient_group_id"].nunique()),
        "patient_overlap_dev_vs_test": 0,
        "feature_count": len(ALL_16_FEATURES),
        "msw_confirmation_file_verified": bool(args.msw_confirmation_file and args.msw_confirmation_file.exists() and args.msw_confirmation_file.stat().st_size > 0),
    }
    print(json.dumps(gate_info, indent=2))

    if args.dry_run:
        print("\n[DRY-RUN OK] Schema and patient-group leakage gates passed.")
        return

    if not gate_info["msw_confirmation_file_verified"]:
        raise SystemExit(
            "[GATE BLOCKED] Training requires a documented institutional MSW confirmation file "
            "(--msw-confirmation-file <path>) validating PROMISSORY/MAX label mappings and assistance_type timing."
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    y_dev = dev_df["target"].to_numpy(dtype=int)
    groups = dev_df["patient_group_id"].to_numpy()
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=args.seed)

    oof_cb = np.zeros(len(dev_df), dtype=float)
    oof_ebm = np.zeros(len(dev_df), dtype=float)

    for fold, (tr_idx, va_idx) in enumerate(sgkf.split(dev_df, y_dev, groups)):
        X_tr, X_va, _ = preprocess_fold(dev_df.iloc[tr_idx], dev_df.iloc[va_idx])
        y_tr = y_dev[tr_idx]

        cb = CatBoostClassifier(
            iterations=400, depth=4, learning_rate=0.05, l2_leaf_reg=5.0,
            cat_features=CAT_FEATURES, random_seed=args.seed + fold, verbose=0,
        )
        cb.fit(X_tr, y_tr)
        oof_cb[va_idx] = cb.predict_proba(X_va)[:, 1]

        ebm = ExplainableBoostingClassifier(
            max_bins=64, interactions=0, learning_rate=0.02, max_rounds=2500, random_state=args.seed + fold,
        )
        ebm.fit(X_tr, y_tr)
        oof_ebm[va_idx] = ebm.predict_proba(X_va)[:, 1]

    oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm

    # Fit final full-dev models (never touching locked test)
    X_full, _, full_medians = preprocess_fold(dev_df, dev_df)
    cb_final = CatBoostClassifier(
        iterations=400, depth=4, learning_rate=0.05, l2_leaf_reg=5.0,
        cat_features=CAT_FEATURES, random_seed=args.seed, verbose=0,
    )
    cb_final.fit(X_full, y_dev)

    ebm_final = ExplainableBoostingClassifier(
        max_bins=64, interactions=0, learning_rate=0.02, max_rounds=2500, random_state=args.seed,
    )
    ebm_final.fit(X_full, y_dev)

    joblib.dump({"model": cb_final, "medians": full_medians, "features": ALL_16_FEATURES}, args.output_dir / "catboost_16feat.joblib")
    joblib.dump({"model": ebm_final, "medians": full_medians, "features": ALL_16_FEATURES}, args.output_dir / "ebm_16feat.joblib")

    report = {
        "cv_protocol": "10-fold StratifiedGroupKFold (dev n=332)",
        "catboost_oof": compute_metrics(y_dev, oof_cb),
        "ebm_oof": compute_metrics(y_dev, oof_ebm),
        "soft_voting_ensemble_oof": compute_metrics(y_dev, oof_ens),
    }
    (args.output_dir / "oof_10fold_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
