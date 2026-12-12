"""One-shot Locked-Test (n=83) Evaluation for Pipeline 2 Part B 16-Feature CatBoost + EBM Ensemble."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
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

ROOT = Path(__file__).resolve().parents[2]
NUM_FEATURES = [
    "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_FEATURES = [
    "employment_status", "residence_status", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery",
    "laterality", "patient_clinical_type", "assistance_type",
]
ALL_16 = NUM_FEATURES + CAT_FEATURES


def metrics_dict(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict:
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate frozen Pipeline 2 Part B 16-feat models on locked test.")
    parser.add_argument("--model-dir", type=Path, default=ROOT / "models/pipeline_2/staging/part_b_16feat_final")
    parser.add_argument("--test-csv", type=Path, default=ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat/eligibility_locked_test_16feat.csv")
    parser.add_argument("--fairness-csv", type=Path, default=ROOT / "data/processed/pipeline2_ready/part_b_eligibility/eligibility_fairness_subgroups.csv")
    parser.add_argument("--output-report", type=Path, default=ROOT / "reports/pipeline_2/part_b_16feat_locked_test_eval.json")
    args = parser.parse_args()

    cb_pack = joblib.load(args.model_dir / "catboost_16feat.joblib")
    ebm_pack = joblib.load(args.model_dir / "ebm_16feat.joblib")
    test_df = pd.read_csv(args.test_csv)

    X_te = test_df[ALL_16].copy()
    for col in NUM_FEATURES:
        X_te[col] = X_te[col].fillna(cb_pack["medians"][col])
    for col in CAT_FEATURES:
        X_te[col] = X_te[col].fillna("MISSING").astype(str)

    y_te = test_df["target"].to_numpy(dtype=int)
    p_cb = cb_pack["model"].predict_proba(X_te)[:, 1]
    p_ebm = ebm_pack["model"].predict_proba(X_te)[:, 1]
    p_ens = 0.5 * p_cb + 0.5 * p_ebm

    report = {
        "locked_test_n": int(len(y_te)),
        "catboost": metrics_dict(y_te, p_cb),
        "ebm": metrics_dict(y_te, p_ebm),
        "soft_voting_ensemble": metrics_dict(y_te, p_ens),
    }

    # Subgroup fairness breakdown by sex if available
    if args.fairness_csv.exists():
        fair = pd.read_csv(args.fairness_csv)
        merged = test_df[["record_id"]].merge(fair[["record_id", "sex"]], on="record_id", how="left")
        sub_fair = {}
        for grp, idx in merged.groupby("sex").groups.items():
            idx_a = np.asarray(list(idx))
            if len(np.unique(y_te[idx_a])) == 2:
                sub_fair[str(grp)] = metrics_dict(y_te[idx_a], p_ens[idx_a])
        report["subgroup_fairness_by_sex"] = sub_fair

    args.output_report.parent.mkdir(parents=True, exist_ok=True)
    args.output_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
