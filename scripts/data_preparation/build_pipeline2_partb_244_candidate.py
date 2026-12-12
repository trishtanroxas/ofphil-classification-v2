"""Build Candidate 244-Record Pipeline 2 Part B Cohort (CPU-only, non-destructive).

Preserves original 503 records and 415-record datasets untouched.
Includes: FIRST-TIME (147, provisionally eligible pending institutional confirmation),
          APPROVED (10, eligible), DISAPPROVED (87, ineligible).
Excludes: MAX (71), PROMISSORY (100), PENDING (88) -> exclusion_manifest_259.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTENC
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
SRC_415 = ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat/eligibility_cleaned_415_16feat.csv"
SRC_415_META = ROOT / "data/processed/pipeline2_ready/part_b_eligibility/eligibility_cleaned_415.csv"
SRC_EXCL_88 = ROOT / "data/processed/pipeline2_ready/part_b_eligibility/exclusion_manifest_eligibility.csv"
OUT_DIR = ROOT / "data/processed/pipeline2_ready/part_b_eligibility_244_candidate"
OUT_DIR.mkdir(parents=True, exist_ok=True)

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


def main() -> None:
    df16 = pd.read_csv(SRC_415)
    df_meta = pd.read_csv(SRC_415_META)
    # Find status column
    df503 = pd.read_csv(ROOT / "data/raw/tabular/samples/charity-patient.csv")
    df503["raw_status"] = df503["status"].astype(str).str.strip().str.upper()
    print("RAW_STATUS_503:", df503["raw_status"].value_counts().to_dict())
    # Align 415 cleaned records with their exact raw status from the 503 non-PENDING records
    non_pending = df503[df503["raw_status"] != "PENDING"].reset_index(drop=True)
    assert len(non_pending) == len(df16), f"Row count mismatch: {len(non_pending)} vs {len(df16)}"
    df16["raw_status"] = non_pending["raw_status"].values
    print("RAW_STATUS_COUNTS_415:", df16["raw_status"].value_counts().to_dict())

    keep_mask = df16["raw_status"].isin(["FIRST-TIME", "FIRST TIME", "APPROVED", "DISAPPROVED"])
    df244 = df16[keep_mask].copy().reset_index(drop=True)
    df_excl_ambig = df16[~keep_mask].copy().reset_index(drop=True)
    df_excl_ambig["exclusion_reason"] = df_excl_ambig["raw_status"].map(
        lambda s: "ambiguous_eligibility_mapping_MAX" if "MAX" in s else "ambiguous_eligibility_mapping_PROMISSORY"
    )

    df244["eligibility_label"] = df244["raw_status"].map(lambda s: 0 if s == "DISAPPROVED" else 1)

    # Combine with 88 PENDING exclusions
    excl_88 = pd.read_csv(SRC_EXCL_88) if SRC_EXCL_88.exists() else pd.DataFrame()
    excl_259 = pd.concat([
        df_excl_ambig[["patient_group_id", "raw_status", "exclusion_reason"]] if "patient_group_id" in df_excl_ambig.columns else df_excl_ambig[["raw_status", "exclusion_reason"]],
        excl_88.assign(exclusion_reason="no_final_adjudicated_outcome_PENDING")[["raw_status", "exclusion_reason"]] if "raw_status" in excl_88.columns else pd.DataFrame({"raw_status": ["PENDING"] * len(excl_88), "exclusion_reason": ["no_final_adjudicated_outcome_PENDING"] * len(excl_88)}),
    ], ignore_index=True)
    excl_259.to_csv(OUT_DIR / "exclusion_manifest_259.csv", index=False)

    # Patient-grouped 80:20 dev / locked-test split
    sgkf5 = StratifiedGroupKFold(n_splits=5)
    dev_idx, test_idx = next(sgkf5.split(df244[ALL_16], df244["eligibility_label"], df244["patient_group_id"]))
    dev_df = df244.iloc[dev_idx].copy().reset_index(drop=True)
    test_df = df244.iloc[test_idx].copy().reset_index(drop=True)

    # Verify zero patient_group_id leakage
    overlap = len(set(dev_df["patient_group_id"]) & set(test_df["patient_group_id"]))
    assert overlap == 0, f"Leakage detected: {overlap}"

    # Verify 10-fold StratifiedGroupKFold + inside-fold 1:1 SMOTENC feasibility on dev_df
    sgkf10 = StratifiedGroupKFold(n_splits=10)
    fold_stats = []
    cat_indices = [ALL_16.index(c) for c in CAT_FEATURES]
    for fold, (tr_i, va_i) in enumerate(sgkf10.split(dev_df[ALL_16], dev_df["eligibility_label"], dev_df["patient_group_id"]), 1):
        tr = dev_df.iloc[tr_i].copy()
        va = dev_df.iloc[va_i].copy()
        X_tr = tr[ALL_16].copy()
        for c in NUM_FEATURES:
            X_tr[c] = X_tr[c].fillna(X_tr[c].median())
        for c in CAT_FEATURES:
            X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
        y_tr = tr["eligibility_label"].values
        sm = SMOTENC(categorical_features=cat_indices, sampling_strategy=1.0, random_state=42)
        X_res, y_res = sm.fit_resample(X_tr, y_tr)
        # Check valid categorical values
        invalid_cats = sum(len(set(X_res[c].unique()) - set(X_tr[c].unique())) for c in CAT_FEATURES)
        fold_stats.append({
            "fold": fold,
            "train_n": int(len(tr)),
            "train_pos": int(y_tr.sum()),
            "train_neg": int((y_tr == 0).sum()),
            "smotenc_added": int(len(y_res) - len(y_tr)),
            "smotenc_total": int(len(y_res)),
            "val_n": int(len(va)),
            "val_pos": int(va["eligibility_label"].sum()),
            "val_neg": int((va["eligibility_label"] == 0).sum()),
            "invalid_smotenc_cats": int(invalid_cats),
        })

    # Save candidate datasets
    df244.to_csv(OUT_DIR / "eligibility_candidate_244_16feat.csv", index=False)
    dev_df.to_csv(OUT_DIR / "eligibility_dev_244_16feat.csv", index=False)
    test_df.to_csv(OUT_DIR / "eligibility_locked_test_244_16feat.csv", index=False)

    summary = {
        "total_cohort": int(len(df244)),
        "unique_patients": int(df244["patient_group_id"].nunique()),
        "exact_feature_duplicates": int(df244.duplicated(subset=ALL_16).sum()),
        "class_distribution": {"eligible_1": int(df244["eligibility_label"].sum()), "ineligible_0": int((df244["eligibility_label"] == 0).sum())},
        "raw_status_breakdown": df244["raw_status"].value_counts().to_dict(),
        "excluded_total": int(len(excl_259)),
        "dev_split": {"n": int(len(dev_df)), "unique_patients": int(dev_df["patient_group_id"].nunique()), "eligible_1": int(dev_df["eligibility_label"].sum()), "ineligible_0": int((dev_df["eligibility_label"] == 0).sum())},
        "locked_test_split": {"n": int(len(test_df)), "unique_patients": int(test_df["patient_group_id"].nunique()), "eligible_1": int(test_df["eligibility_label"].sum()), "ineligible_0": int((test_df["eligibility_label"] == 0).sum())},
        "dev_test_patient_overlap": overlap,
        "missing_values_top": {k: int(v) for k, v in df244[ALL_16].isna().sum().items() if v > 0},
        "cv10_smotenc_feasible": all(f["invalid_smotenc_cats"] == 0 and f["val_neg"] >= 1 and f["val_pos"] >= 1 for f in fold_stats),
        "cv10_smotenc_avg_added": round(float(np.mean([f["smotenc_added"] for f in fold_stats])), 1),
        "fold_stats": fold_stats,
    }
    (OUT_DIR / "cohort_244_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "fold_stats"}, indent=2))


if __name__ == "__main__":
    main()
