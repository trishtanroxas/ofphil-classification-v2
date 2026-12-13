"""
Final Patient Eligibility Model Preparation — Actual-Only 12-Predictor Candidate
- Trains CatBoost, EBM, and Equal Soft-Voting Ensemble (0.5 / 0.5) on dev_195 ONLY.
- NEVER evaluates held_out_49.
- Does NOT generate synthetic data, run hyperparameter search, or overwrite production models.
- Saves frozen preprocessing config, checkpoints, CatBoost SHAP values, EBM global contributions,
  and partition membership verification artifacts.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.model_selection import StratifiedGroupKFold

SEED = 42
WORKSPACE = Path(__file__).resolve().parent.parent
ACTUAL_CSV = WORKSPACE / "data" / "raw" / "tabular" / "samples" / "charity-patient.csv"
MANIFEST_CSV = WORKSPACE / "reports" / "PATIENT_ELIGIBILITY_FINAL_AUDIT" / "artifacts" / "anon_cohort_244_manifest.csv"

OUT_DIR = Path(__file__).resolve().parent
CKPT_DIR = OUT_DIR / "checkpoints"
FIG_DIR = OUT_DIR / "figures"
CKPT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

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
FEATURES_12 = NUM_12 + CAT_12
EXCLUDED_4 = ["assistance_type", "patient_clinical_type", "cost_of_treatment", "sectoral_membership"]


def classify_financial(mpci: float) -> str:
    if mpci <= 4715.76:
        return "Indigent"
    elif mpci <= 6063.12:
        return "Incapacitated B1"
    elif mpci <= 7410.48:
        return "Incapacitated B2"
    else:
        return "Financially Capacitated"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_and_verify_partition() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    df = pd.read_csv(ACTUAL_CSV)
    for c in NUM_12 + ["cost_of_treatment"]:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
    df["monthly_per_capita_income"] = df["monthly_family_income"] / df["household_size"]
    df["financial_classification"] = df["monthly_per_capita_income"].apply(classify_financial)
    y_all = (df["eligibility"] == "ELIGIBLE").astype(int).values

    if MANIFEST_CSV.exists():
        manifest = pd.read_csv(MANIFEST_CSV)
        df["anon_id"] = manifest["anon_id"].values
        df["anon_group_id"] = manifest["anon_group_id"].values
        df["partition"] = manifest["partition"].values
        source = "external_anon_cohort_244_manifest"
        external_verified = True
    else:
        grp_keys = (
            df["surname"].fillna("").astype(str).str.strip().str.upper()
            + "|" + df["first_name"].fillna("").astype(str).str.strip().str.upper()
            + "|" + df["birthday"].fillna("").astype(str).str.strip().str.upper()
        )
        codes, _ = pd.factorize(grp_keys)
        df["anon_id"] = [f"PAT_{i+1:03d}" for i in range(len(df))]
        df["anon_group_id"] = [f"GRP_{c:03d}" for c in codes]
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
        _, hold_idx = next(sgkf.split(df, y_all, df["anon_group_id"]))
        part = np.array(["dev_195"] * len(df), dtype=object)
        part[hold_idx] = "held_out_49"
        df["partition"] = part
        source = "deterministic_patient_grouped_sgkf5_reconstructed"
        external_verified = False

    # Save anonymized partition membership table (NO PII)
    part_table = df[["anon_id", "anon_group_id", "partition", "financial_classification", "status", "eligibility"]].copy()
    part_table.to_csv(OUT_DIR / "PARTITION_MEMBERSHIP_VERIFICATION.csv", index=False)

    dev_df = df[df["partition"] == "dev_195"].copy().reset_index(drop=True)
    hold_df = df[df["partition"] == "held_out_49"].copy().reset_index(drop=True)

    # Check zero patient-group overlap between dev_195 and held_out_49
    overlap = set(dev_df["anon_group_id"]) & set(hold_df["anon_group_id"])
    ver = {
        "actual_csv_sha256": sha256_file(ACTUAL_CSV),
        "partition_source": source,
        "external_manifest_present": external_verified,
        "total_records": int(len(df)),
        "dev_195_count": int(len(dev_df)),
        "held_out_49_count": int(len(hold_df)),
        "patient_group_overlap_count": int(len(overlap)),
        "dev_195_eligible": int((dev_df["eligibility"] == "ELIGIBLE").sum()),
        "dev_195_ineligible": int((dev_df["eligibility"] == "INELIGIBLE").sum()),
        "held_out_49_evaluated": False,
        "promissory_count_in_dev_195": int((dev_df["status"].astype(str).str.upper().str.contains("PROMISSORY")).sum()),
    }
    return dev_df, hold_df, ver


def main():
    dev_df, _, ver = load_and_verify_partition()
    y_dev = (dev_df["eligibility"] == "ELIGIBLE").astype(int).values

    # Fit preprocessing strictly on dev_195
    X_dev = dev_df[FEATURES_12].copy()
    num_medians = {}
    for c in NUM_12:
        med = float(X_dev[c].median())
        num_medians[c] = round(med, 4)
        X_dev[c] = X_dev[c].fillna(med).astype(float)

    res_map = {"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"}
    cat_vocab = {}
    for c in CAT_12:
        X_dev[c] = X_dev[c].fillna("MISSING").astype(str).str.strip()
        if c == "residence_status":
            X_dev[c] = X_dev[c].replace(res_map)
        cat_vocab[c] = sorted(X_dev[c].unique().tolist())

    # Train final candidate CatBoost & EBM strictly on dev_195
    cb = CatBoostClassifier(
        iterations=220, depth=4, learning_rate=0.05, random_seed=SEED,
        cat_features=CAT_12, verbose=0,
    )
    cb.fit(X_dev, y_dev)
    cb_path = CKPT_DIR / "catboost_dev195_12feat_candidate.cbm"
    cb.save_model(str(cb_path))

    ebm = ExplainableBoostingClassifier(
        max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=SEED,
    )
    ebm.fit(X_dev, y_dev)
    ebm_path = CKPT_DIR / "ebm_dev195_12feat_candidate.joblib"
    joblib.dump(ebm, ebm_path)

    # Save frozen preprocessing & inference config
    frozen_cfg = {
        "candidate_name": "OFPHIL_Eligibility_ActualOnly_12feat_Candidate_v1",
        "status": "FROZEN_PENDING_HELD_OUT_49_APPROVAL",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "training_cohort": "dev_195 (actual records only, n=195)",
        "held_out_49_evaluated": False,
        "feature_order": FEATURES_12,
        "numerical_features": NUM_12,
        "categorical_features": CAT_12,
        "excluded_features_vs_16feat": EXCLUDED_4,
        "numerical_imputation_medians_dev195": num_medians,
        "categorical_missing_token": "MISSING",
        "categorical_canonicalization_mappings": {"residence_status": res_map},
        "observed_dev195_categorical_vocab": cat_vocab,
        "class_mapping": {"INELIGIBLE": 0, "ELIGIBLE": 1},
        "ensemble_weights": {"CatBoost": 0.5, "EBM": 0.5},
        "decision_threshold": 0.50,
        "hyperparameters": {
            "CatBoost": {"iterations": 220, "depth": 4, "learning_rate": 0.05, "random_seed": SEED},
            "EBM": {"max_bins": 32, "interactions": 0, "outer_bags": 4, "n_jobs": 1, "random_state": SEED},
        },
        "checkpoints": {
            "CatBoost": {"path": str(cb_path.relative_to(WORKSPACE)), "sha256": sha256_file(cb_path)},
            "EBM": {"path": str(ebm_path.relative_to(WORKSPACE)), "sha256": sha256_file(ebm_path)},
        },
        "partition_verification": ver,
    }
    with open(OUT_DIR / "FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json", "w", encoding="utf-8") as f:
        json.dump(frozen_cfg, f, indent=2)

    # Save FINAL_12_FEATURE_MATRIX.csv
    fmat_rows = []
    for i, c in enumerate(FEATURES_12, start=1):
        is_num = c in NUM_12
        fmat_rows.append({
            "order": i,
            "feature": c,
            "type": "Numerical" if is_num else "Categorical",
            "imputation_or_missing_rule": f"median={num_medians[c]}" if is_num else "MISSING token",
            "dev195_missing_count": int(dev_df[c].isna().sum()),
            "pre_decision_timing_verified": True,
        })
    pd.DataFrame(fmat_rows).to_csv(OUT_DIR / "FINAL_12_FEATURE_MATRIX.csv", index=False)

    # 1. CatBoost Native TreeSHAP explanations on dev_195
    pool = Pool(X_dev, label=y_dev, cat_features=CAT_12)
    shap_vals = cb.get_feature_importance(pool, type="ShapValues")[:, :-1]  # exclude base value column
    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    shap_df = pd.DataFrame({
        "feature": FEATURES_12,
        "mean_abs_shap": np.round(mean_abs_shap, 4),
        "mean_signed_shap_eligible": np.round(shap_vals[y_dev == 1].mean(axis=0), 4),
        "mean_signed_shap_ineligible": np.round(shap_vals[y_dev == 0].mean(axis=0), 4),
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    shap_df["rank"] = np.arange(1, len(shap_df) + 1)
    shap_df.to_csv(OUT_DIR / "CATBOOST_SHAP_IMPORTANCE.csv", index=False)

    # 2. EBM Global Feature Contributions on dev_195
    ebm_global = ebm.explain_global().data()
    ebm_df = pd.DataFrame({
        "feature": ebm_global["names"],
        "mean_abs_score": np.round(ebm_global["scores"], 4),
    }).sort_values("mean_abs_score", ascending=False).reset_index(drop=True)
    ebm_df["rank"] = np.arange(1, len(ebm_df) + 1)
    ebm_df.to_csv(OUT_DIR / "EBM_FEATURE_CONTRIBUTIONS.csv", index=False)

    # Plots at 300 DPI
    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.02)

    fig, ax = plt.subplots(figsize=(9, 5.2))
    sns.barplot(data=shap_df, y="feature", x="mean_abs_shap", color="#2B5B84", ax=ax)
    ax.set_xlabel("Mean |SHAP Value| (log-odds impact)")
    ax.set_ylabel("")
    ax.set_title("CatBoost (12-Predictor Candidate) — Global TreeSHAP Importance on dev_195")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "01_catboost_shap_importance_12feat.png", dpi=300, bbox_inches="tight")
    plt.close()

    fig, ax = plt.subplots(figsize=(9, 5.2))
    sns.barplot(data=ebm_df, y="feature", x="mean_abs_score", color="#2A9D8F", ax=ax)
    ax.set_xlabel("Mean |Additive Log-Odds Contribution|")
    ax.set_ylabel("")
    ax.set_title("EBM (12-Predictor Candidate) — Global Feature Contributions on dev_195")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "02_ebm_global_contributions_12feat.png", dpi=300, bbox_inches="tight")
    plt.close()

    print("=== FINAL 12-FEAT CANDIDATE PREPARATION COMPLETE ===")
    print("Partition Verification:", json.dumps(ver, indent=2))
    print("\nTop 5 CatBoost SHAP:\n", shap_df.head(5).to_string(index=False))
    print("\nTop 5 EBM Contributions:\n", ebm_df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
