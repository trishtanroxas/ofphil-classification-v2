"""
Isolated Fair Comparative Experiment: 12- vs. 16- vs. 23-Predictor Eligibility Configurations.

- Uses identical authentic institutional development records (dev_195) and identical
  patient-grouped StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42).
- Strictly preserves the 49 reserved held-out patient records (held_out_49 is NEVER evaluated).
- Compares CatBoost, EBM, and Equal Soft-Voting Ensemble (0.5 / 0.5) across:
    1. 12-predictor (current frozen candidate)
    2. 16-predictor (+ cost_of_treatment, sectoral_membership, patient_clinical_type, assistance_type)
    3. 23-predictor (+ 7 document-attachment indicators recovered from catboost_exp_23.cbm)
- Exports per-fold metrics, pooled OOF predictions, confusion matrices, ROC curves,
  calibration curves, CatBoost SHAP importance, and EBM feature contributions.

Preserves all existing 12-predictor checkpoints, datasets, and production configurations.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.calibration import calibration_curve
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

ROOT = Path(__file__).resolve().parents[2]
ACTUAL_CSV = ROOT / "data/raw/tabular/samples/charity-patient.csv"
PART_CSV = ROOT / "experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/PARTITION_MEMBERSHIP_VERIFICATION.csv"
DEFAULT_OUT = ROOT / "experiments/pipeline2_partb_eligibility/COMPARISON_12_16_23_PREDICTORS"

NUM_12 = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
]
CAT_12 = [
    "employment_status",
    "residence_status",
    "housing_condition",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
]
EXTRA_NUM_4 = ["cost_of_treatment"]
EXTRA_CAT_4 = ["sectoral_membership", "patient_clinical_type", "assistance_type"]
DOC_7 = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

SCHEMAS = {
    "12_predictors": (NUM_12, CAT_12),
    "16_predictors": (NUM_12 + EXTRA_NUM_4, CAT_12 + EXTRA_CAT_4),
    "23_predictors": (NUM_12 + EXTRA_NUM_4, CAT_12 + EXTRA_CAT_4 + DOC_7),
}

RESIDENCE_MAP = {"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"}


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.any():
            ece += (mask.sum() / len(y_true)) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(ece)


def calc_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    y_pred = (y_prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(spec), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(compute_ece(y_true, y_prob), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def preprocess_fold(tr_df: pd.DataFrame, va_df: pd.DataFrame, num_cols: list[str], cat_cols: list[str]):
    feat_cols = num_cols + cat_cols
    X_tr = tr_df[feat_cols].copy()
    X_va = va_df[feat_cols].copy()
    for c in num_cols:
        tr_s = pd.to_numeric(X_tr[c].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
        va_s = pd.to_numeric(X_va[c].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
        med = float(tr_s.median()) if tr_s.notna().any() else 0.0
        X_tr[c] = tr_s.fillna(med).astype(float)
        X_va[c] = va_s.fillna(med).astype(float)
    for c in cat_cols:
        X_tr[c] = X_tr[c].fillna("MISSING").astype(str).str.strip()
        X_va[c] = X_va[c].fillna("MISSING").astype(str).str.strip()
        if c == "residence_status":
            X_tr[c] = X_tr[c].replace(RESIDENCE_MAP)
            X_va[c] = X_va[c].replace(RESIDENCE_MAP)
    return X_tr, X_va


def main():
    ap = argparse.ArgumentParser(description="Fair 10-Fold Patient-Grouped CV: 12 vs 16 vs 23 Predictors (dev_195 only)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true", help="Verify datasets, partitions, and schemas without training")
    args = ap.parse_args()

    df = pd.read_csv(ACTUAL_CSV)
    part = pd.read_csv(PART_CSV)
    assert len(df) == len(part) == 244, "Cohort size mismatch!"
    df["anon_id"] = part["anon_id"].values
    df["anon_group_id"] = part["anon_group_id"].values
    df["partition"] = part["partition"].values

    dev_df = df[df["partition"] == "dev_195"].copy().reset_index(drop=True)
    hold_df = df[df["partition"] == "held_out_49"].copy().reset_index(drop=True)
    assert len(set(dev_df["anon_group_id"]) & set(hold_df["anon_group_id"])) == 0, "Patient group overlap!"

    for name, (nc, cc) in SCHEMAS.items():
        missing_cols = [c for c in nc + cc if c not in dev_df.columns]
        assert not missing_cols, f"{name} missing columns: {missing_cols}"

    print(f"Verified cohort: dev_195={len(dev_df)} (held_out_49={len(hold_df)} strictly untouched) | Schemas: 12, 16, 23")
    if args.dry_run:
        print("DRY RUN PASS: All 23 columns and patient-grouped partitions verified. Zero training launched.")
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)
    y_dev = (dev_df["eligibility"] == "ELIGIBLE").astype(int).values
    groups = dev_df["anon_group_id"].values
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=args.seed)
    splits = list(sgkf.split(dev_df, y_dev, groups))

    fold_rows = []
    summary_rows = []
    oof_records = []
    roc_data = {}
    cal_data = {}

    for schema_name, (num_cols, cat_cols) in SCHEMAS.items():
        feat_cols = num_cols + cat_cols
        oof_cb = np.zeros(len(dev_df))
        oof_ebm = np.zeros(len(dev_df))

        for fold_idx, (tr_i, va_i) in enumerate(splits, 1):
            X_tr, X_va = preprocess_fold(dev_df.iloc[tr_i], dev_df.iloc[va_i], num_cols, cat_cols)
            y_tr, y_va = y_dev[tr_i], y_dev[va_i]

            cb = CatBoostClassifier(
                iterations=220, depth=4, learning_rate=0.05, random_seed=args.seed, verbose=0
            )
            cb.fit(X_tr, y_tr, cat_features=cat_cols)
            p_cb = cb.predict_proba(X_va)[:, 1]

            ebm = ExplainableBoostingClassifier(
                max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=args.seed
            )
            ebm.fit(X_tr, y_tr)
            p_ebm = ebm.predict_proba(X_va)[:, 1]
            p_ens = 0.5 * p_cb + 0.5 * p_ebm

            oof_cb[va_i] = p_cb
            oof_ebm[va_i] = p_ebm
            for m_name, probs in [("CatBoost", p_cb), ("EBM", p_ebm), ("Equal_Soft_Voting", p_ens)]:
                fm = calc_metrics(y_va, probs)
                fm.update({"schema": schema_name, "model": m_name, "fold": fold_idx})
                fold_rows.append(fm)

        oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm
        for m_name, probs in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Equal_Soft_Voting", oof_ens)]:
            sm = calc_metrics(y_dev, probs)
            sm.update({"schema": schema_name, "model": m_name})
            summary_rows.append(sm)
        roc_data[schema_name] = roc_curve(y_dev, oof_ens)
        cal_data[schema_name] = calibration_curve(y_dev, oof_ens, n_bins=8)

        for i in range(len(dev_df)):
            oof_records.append({
                "schema": schema_name,
                "anon_id": dev_df.loc[i, "anon_id"],
                "y_true": int(y_dev[i]),
                "p_catboost": round(float(oof_cb[i]), 6),
                "p_ebm": round(float(oof_ebm[i]), 6),
                "p_ensemble": round(float(oof_ens[i]), 6),
            })

        # Full dev_195 fit for SHAP & EBM global contributions
        X_all, _ = preprocess_fold(dev_df, dev_df, num_cols, cat_cols)
        cb_full = CatBoostClassifier(iterations=220, depth=4, learning_rate=0.05, random_seed=args.seed, verbose=0)
        cb_full.fit(X_all, y_dev, cat_features=cat_cols)
        shap_vals = cb_full.get_feature_importance(Pool(X_all, y_dev, cat_features=cat_cols), type="ShapValues")[:, :-1]
        pd.DataFrame({
            "feature": feat_cols,
            "mean_abs_shap": np.abs(shap_vals).mean(axis=0).round(4),
        }).sort_values("mean_abs_shap", ascending=False).to_csv(
            args.output_dir / f"catboost_shap_importance_{schema_name}.csv", index=False
        )

        ebm_full = ExplainableBoostingClassifier(max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=args.seed)
        ebm_full.fit(X_all, y_dev)
        ebm_exp = ebm_full.explain_global().data()
        pd.DataFrame({
            "feature": ebm_exp["names"],
            "mean_abs_score": np.round(ebm_exp["scores"], 4),
        }).sort_values("mean_abs_score", ascending=False).to_csv(
            args.output_dir / f"ebm_feature_contributions_{schema_name}.csv", index=False
        )

    pd.DataFrame(fold_rows).to_csv(args.output_dir / "per_fold_metrics.csv", index=False)
    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(args.output_dir / "summary_comparison.csv", index=False)
    pd.DataFrame(oof_records).to_csv(args.output_dir / "pooled_oof_predictions.csv", index=False)

    # ROC & Calibration figures
    fig, ax = plt.subplots(figsize=(6.5, 5.0), dpi=160)
    for s_name, (fpr, tpr, _) in roc_data.items():
        auc_v = sum_df[(sum_df["schema"] == s_name) & (sum_df["model"] == "Equal_Soft_Voting")]["roc_auc"].iloc[0]
        ax.plot(fpr, tpr, lw=2, label=f"{s_name} (AUC={auc_v:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_title("10-Fold OOF ROC Curves (Equal Soft-Voting Ensemble)", fontweight="bold")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.output_dir / "roc_curves_12_16_23.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 5.0), dpi=160)
    for s_name, (prob_true, prob_pred) in cal_data.items():
        ax.plot(prob_pred, prob_true, marker="o", lw=2, label=s_name)
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="Perfect Calibration")
    ax.set_title("10-Fold OOF Calibration Curves (Equal Soft-Voting Ensemble)", fontweight="bold")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.output_dir / "calibration_curves_12_16_23.png")
    plt.close(fig)

    print("\n=== SUMMARY COMPARISON (10-Fold Patient-Grouped OOF on dev_195) ===")
    print(sum_df[["schema", "model", "accuracy", "balanced_accuracy", "macro_f1", "roc_auc", "brier", "ece"]].to_string(index=False))


if __name__ == "__main__":
    main()
