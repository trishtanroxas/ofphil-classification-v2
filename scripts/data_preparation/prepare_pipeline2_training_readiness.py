"""
OFPHIL Pipeline 2 — Reproducible Data Preparation, Feature Engineering,
Leakage Audit, and Bias Assessment Script.

Read-only sources:
  - Part A (Interview):   data/raw/tabular/samples/interview-qna-dataset.csv
  - Part B (Eligibility): data/raw/tabular/samples/charity-patient.csv (503 authentic records)

Outputs:
  - data/processed/pipeline2_ready/part_a_interview/
  - data/processed/pipeline2_ready/part_b_eligibility/
  - reports/pipeline_2/training_readiness/PIPELINE2_DATASET_STATISTICS.csv
  - reports/pipeline_2/training_readiness/PIPELINE2_FINAL_FEATURE_DICTIONARY.csv
  - reports/pipeline_2/training_readiness/audit_summary.json
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INTERVIEW_SRC = PROJECT_ROOT / "data/raw/tabular/samples/interview-qna-dataset.csv"
ELIGIBILITY_SRC = PROJECT_ROOT / "data/raw/tabular/samples/charity-patient.csv"

OUT_A = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview"
OUT_B = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility"
REP_DIR = PROJECT_ROOT / "reports/pipeline_2/training_readiness"

APPROVED_23_NUM = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]

APPROVED_23_CAT = [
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

APPROVED_23_FEATURES = APPROVED_23_NUM + APPROVED_23_CAT


def normalize_multilingual_text(text: Any) -> str:
    """Canonical multilingual preprocessing shared across training and runtime inference.
    Preserves Filipino/Taglish expressions, negations, and meaningful punctuation.
    """
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = s.replace("\u200b", "").replace("\ufeff", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_currency_or_float(val: Any) -> float:
    """Parse numeric/currency string while strictly preserving NaN vs genuine 0."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    s = str(val).strip()
    if s == "" or s.lower() in {"na", "n/a", "none", "null", "unknown", "-", "--", "tbd"}:
        return np.nan
    cleaned = re.sub(r"[₱$,\s]", "", s)
    cleaned = re.sub(r"(?i)^php", "", cleaned).strip()
    try:
        num = float(cleaned)
        return np.nan if num < 0 else num
    except ValueError:
        return np.nan


def clean_categorical(val: Any) -> str:
    """Standardize categorical string while explicitly marking missingness as 'MISSING'."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "MISSING"
    s = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(val))).strip()
    if s == "" or s.lower() in {"na", "n/a", "none", "null", "unknown", "-"}:
        return "MISSING"
    return s


def sha256_short(val: str, prefix: str) -> str:
    h = hashlib.sha256(val.encode("utf-8")).hexdigest()[:12].upper()
    return f"{prefix}_{h}"


def prepare_part_a_interview() -> Dict[str, Any]:
    OUT_A.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INTERVIEW_SRC, low_memory=False)
    total_raw = len(df)

    df["question_clean"] = df["question"].apply(normalize_multilingual_text)
    df["response_clean"] = df["encoded_response"].apply(normalize_multilingual_text)
    df["is_empty_response"] = df["response_clean"].eq("")

    # Exclude unanswered / MISSING_RESPONSE rows (must not become Irrelevant training samples)
    excluded_mask = df["is_empty_response"] | (df["relevance_status"].astype(str).str.upper() == "MISSING_RESPONSE")
    excluded_df = df.loc[excluded_mask, ["case_id", "patient_group_id", "question_id", "question_category", "language", "interview_phase", "relevance_status", "split"]].copy()
    excluded_df["exclusion_reason"] = "UNANSWERED_MISSING_RESPONSE"
    excluded_df.to_csv(OUT_A / "exclusion_manifest_interview.csv", index=False)

    clean = df.loc[~excluded_mask].copy().reset_index(drop=True)
    clean["label_binary"] = (clean["relevance_status"].astype(str).str.upper() == "RELEVANT").astype(int)
    clean["label_name"] = np.where(clean["label_binary"] == 1, "Relevant", "Irrelevant")
    clean["response_char_len"] = clean["response_clean"].str.len()
    clean["response_word_len"] = clean["response_clean"].str.split().str.len()
    clean["source_provenance"] = "OFPHIL_INTERVIEW_QNA_SYNTHETIC_BENCHMARK"

    # Preserve existing locked test split; group-stratified 10-fold CV on development (train + validation)
    clean["partition"] = np.where(clean["split"].astype(str).str.lower() == "test", "locked_test", "development")

    dev_groups = set(clean.loc[clean["partition"] == "development", "patient_group_id"])
    test_groups = set(clean.loc[clean["partition"] == "locked_test", "patient_group_id"])
    cross_split_overlap = len(dev_groups & test_groups)

    # 10-fold StratifiedGroupKFold on development
    dev_mask = clean["partition"] == "development"
    dev_idx = clean.index[dev_mask].to_numpy()
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)
    clean["cv_fold"] = -1
    for fold_i, (_, val_rel_idx) in enumerate(
        sgkf.split(clean.loc[dev_mask], clean.loc[dev_mask, "label_binary"], clean.loc[dev_mask, "patient_group_id"])
    ):
        clean.loc[dev_idx[val_rel_idx], "cv_fold"] = fold_i

    # Audit duplicates
    exact_qa_dups = int(clean.duplicated(subset=["question_clean", "response_clean"]).sum())
    exact_resp_dups = int(clean.duplicated(subset=["response_clean"]).sum())

    # Select canonical columns
    out_cols = [
        "case_id",
        "patient_group_id",
        "question_id",
        "question_category",
        "question_clean",
        "response_clean",
        "language",
        "interview_phase",
        "label_binary",
        "label_name",
        "source_provenance",
        "partition",
        "cv_fold",
        "response_char_len",
        "response_word_len",
    ]
    clean[out_cols].to_csv(OUT_A / "interview_cleaned_1388.csv", index=False)
    clean.loc[clean["partition"] == "development", out_cols].to_csv(OUT_A / "interview_dev_10fold.csv", index=False)
    clean.loc[clean["partition"] == "locked_test", out_cols].to_csv(OUT_A / "interview_locked_test.csv", index=False)

    # Label mapping & group manifest
    with (OUT_A / "label_mapping_interview.json").open("w", encoding="utf-8") as f:
        json.dump({"0": "Irrelevant", "1": "Relevant"}, f, indent=2)

    grp_manifest = clean.groupby(["patient_group_id", "partition"]).agg(
        records=("case_id", "count"),
        relevant=("label_binary", "sum"),
        irrelevant=("label_binary", lambda s: int((s == 0).sum())),
    ).reset_index()
    grp_manifest.to_csv(OUT_A / "interview_group_manifest.csv", index=False)

    # Language & length bias stats
    lang_by_class = clean.groupby(["language", "label_name"]).size().unstack(fill_value=0).to_dict()
    len_by_class = clean.groupby("label_name")["response_word_len"].agg(["mean", "median", "min", "max"]).round(2).to_dict(orient="index")

    return {
        "source_path": str(INTERVIEW_SRC.relative_to(PROJECT_ROOT).as_posix()),
        "total_raw": total_raw,
        "excluded_unanswered": int(excluded_mask.sum()),
        "eligible_records": len(clean),
        "authentic_records": 0,
        "synthetic_records": len(clean),
        "unique_groups": int(clean["patient_group_id"].nunique()),
        "dev_records": int((clean["partition"] == "development").sum()),
        "dev_groups": len(dev_groups),
        "locked_test_records": int((clean["partition"] == "locked_test").sum()),
        "locked_test_groups": len(test_groups),
        "cross_split_group_overlap": cross_split_overlap,
        "class_distribution": clean["label_name"].value_counts().to_dict(),
        "exact_qa_duplicates": exact_qa_dups,
        "exact_response_duplicates": exact_resp_dups,
        "max_word_len": int(clean["response_word_len"].max()),
        "p95_word_len": float(np.percentile(clean["response_word_len"], 95)),
        "language_by_class": lang_by_class,
        "length_by_class": len_by_class,
        "categories": clean["question_category"].value_counts().to_dict(),
    }


def prepare_part_b_eligibility() -> Dict[str, Any]:
    OUT_B.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ELIGIBILITY_SRC, low_memory=False)
    total_raw = len(df)

    # Build anonymous patient_group_id from normalized (surname, first_name, birthday) — zero PII stored in outputs
    def make_group_id(row: pd.Series) -> str:
        s = clean_categorical(row.get("surname")).lower()
        fn = clean_categorical(row.get("first_name")).lower()
        bd = clean_categorical(row.get("birthday")).lower()
        return sha256_short(f"{s}|{fn}|{bd}", "PG")

    df["patient_group_id"] = df.apply(make_group_id, axis=1)
    df["record_id"] = [sha256_short(f"REC|{i}|{cid}", "ELIG") for i, cid in enumerate(df["charity_patient_no"].astype(str))]
    df["eligibility_clean"] = df["eligibility"].astype(str).str.strip().str.upper()

    # Track repeated patient encounters
    total_unique_patients_raw = int(df["patient_group_id"].nunique())
    repeated_encounters_raw = int(total_raw - total_unique_patients_raw)

    # Exclude PENDING / unresolved target labels into exclusion manifest (never fabricate labels)
    valid_mask = df["eligibility_clean"].isin(["ELIGIBLE", "INELIGIBLE"])
    excluded_df = df.loc[~valid_mask, ["record_id", "patient_group_id", "eligibility_clean", "status"]].copy()
    excluded_df["exclusion_reason"] = "UNRESOLVED_PENDING_ELIGIBILITY"
    excluded_df.to_csv(OUT_B / "exclusion_manifest_eligibility.csv", index=False)

    clean = df.loc[valid_mask].copy().reset_index(drop=True)
    clean["target"] = (clean["eligibility_clean"] == "ELIGIBLE").astype(int)
    clean["label_name"] = np.where(clean["target"] == 1, "Eligible", "Ineligible")

    # Clean approved 23 predictors (preserve NaN vs genuine 0!)
    missing_counts = {}
    zero_counts = {}
    for col in APPROVED_23_NUM:
        clean[col] = clean[col].apply(parse_currency_or_float)
        missing_counts[col] = int(clean[col].isna().sum())
        zero_counts[col] = int((clean[col] == 0).sum())

    for col in APPROVED_23_CAT:
        clean[col] = clean[col].apply(clean_categorical)
        missing_counts[col] = int((clean[col] == "MISSING").sum())

    # Check exact duplicate feature vectors
    exact_feature_dups = int(clean.duplicated(subset=APPROVED_23_FEATURES).sum())

    # Target leakage audit: check `status` vs `eligibility` determinism
    status_vs_target = pd.crosstab(clean["status"].astype(str), clean["label_name"]).to_dict()

    # Group-stratified 80/20 split (5-fold StratifiedGroupKFold -> fold 0 = locked_test, folds 1-4 = development)
    outer_sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    train_idx, test_idx = next(outer_sgkf.split(clean, clean["target"], clean["patient_group_id"]))
    clean["partition"] = "development"
    clean.loc[test_idx, "partition"] = "locked_test"

    dev_groups = set(clean.loc[clean["partition"] == "development", "patient_group_id"])
    test_groups = set(clean.loc[clean["partition"] == "locked_test", "patient_group_id"])
    cross_split_overlap = len(dev_groups & test_groups)

    # 10-fold StratifiedGroupKFold on development
    dev_mask = clean["partition"] == "development"
    dev_idx = clean.index[dev_mask].to_numpy()
    inner_sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)
    clean["cv_fold"] = -1
    for fold_i, (_, val_rel_idx) in enumerate(
        inner_sgkf.split(clean.loc[dev_mask], clean.loc[dev_mask, "target"], clean.loc[dev_mask, "patient_group_id"])
    ):
        clean.loc[dev_idx[val_rel_idx], "cv_fold"] = fold_i

    # Save cleaned datasets (zero PII, strictly 23 approved predictors + metadata)
    out_cols = ["record_id", "patient_group_id", "partition", "cv_fold", "target", "label_name"] + APPROVED_23_FEATURES
    clean[out_cols].to_csv(OUT_B / "eligibility_cleaned_415.csv", index=False)
    clean.loc[clean["partition"] == "development", out_cols].to_csv(OUT_B / "eligibility_dev_10fold.csv", index=False)
    clean.loc[clean["partition"] == "locked_test", out_cols].to_csv(OUT_B / "eligibility_locked_test.csv", index=False)

    # Authorized fairness audit table (age & sex kept separate from model predictors)
    fairness_df = pd.DataFrame({
        "record_id": clean["record_id"],
        "patient_group_id": clean["patient_group_id"],
        "partition": clean["partition"],
        "target": clean["target"],
        "age": clean["age"].apply(parse_currency_or_float),
        "sex": clean["sex"].apply(clean_categorical),
    })
    fairness_df.to_csv(OUT_B / "eligibility_fairness_subgroups.csv", index=False)

    # Group manifest & label mapping
    grp_manifest = clean.groupby(["patient_group_id", "partition"]).agg(
        encounters=("record_id", "count"),
        eligible=("target", "sum"),
        ineligible=("target", lambda s: int((s == 0).sum())),
    ).reset_index()
    grp_manifest.to_csv(OUT_B / "eligibility_group_manifest.csv", index=False)

    with (OUT_B / "label_mapping_eligibility.json").open("w", encoding="utf-8") as f:
        json.dump({"0": "Ineligible", "1": "Eligible"}, f, indent=2)

    sex_by_class = pd.crosstab(fairness_df["sex"], clean["label_name"]).to_dict()

    return {
        "source_path": str(ELIGIBILITY_SRC.relative_to(PROJECT_ROOT).as_posix()),
        "total_raw": total_raw,
        "unique_patients_raw": total_unique_patients_raw,
        "repeated_encounters_raw": repeated_encounters_raw,
        "excluded_pending": int((~valid_mask).sum()),
        "eligible_records": len(clean),
        "authentic_records": len(clean),
        "synthetic_records": 0,
        "unique_patients_supervised": int(clean["patient_group_id"].nunique()),
        "dev_records": int((clean["partition"] == "development").sum()),
        "dev_groups": len(dev_groups),
        "locked_test_records": int((clean["partition"] == "locked_test").sum()),
        "locked_test_groups": len(test_groups),
        "cross_split_group_overlap": cross_split_overlap,
        "class_distribution": clean["label_name"].value_counts().to_dict(),
        "exact_feature_duplicates": exact_feature_dups,
        "missing_counts": missing_counts,
        "zero_counts": zero_counts,
        "status_vs_target_leakage_check": status_vs_target,
        "sex_by_class": sex_by_class,
    }


def write_feature_dictionary_and_stats(summary_a: Dict[str, Any], summary_b: Dict[str, Any]) -> None:
    REP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Feature dictionary for the 23 approved eligibility predictors
    rows = []
    for col in APPROVED_23_NUM:
        rows.append({
            "feature_name": col,
            "original_source_field": col,
            "data_type": "numeric_float",
            "missing_value_handling": "Preserve NaN (median imputed inside training fold only; never replace missing income with 0)",
            "available_before_decision": "Yes",
            "leakage_risk": "Low (collected at intake before eligibility decision)",
            "bias_risk": "Moderate (socioeconomic indicator; audit across subgroups)",
            "missing_count_in_415": summary_b["missing_counts"][col],
            "genuine_zero_count_in_415": summary_b["zero_counts"][col],
        })
    for col in APPROVED_23_CAT:
        rows.append({
            "feature_name": col,
            "original_source_field": col,
            "data_type": "categorical_string",
            "missing_value_handling": "Explicit 'MISSING' category (fitted inside training fold only)",
            "available_before_decision": "Yes",
            "leakage_risk": "Low (intake demographic/clinical/document presence)",
            "bias_risk": "Low-Moderate (monitor sectoral/disability/residence subgroups)",
            "missing_count_in_415": summary_b["missing_counts"][col],
            "genuine_zero_count_in_415": "N/A",
        })
    pd.DataFrame(rows).to_csv(REP_DIR / "PIPELINE2_FINAL_FEATURE_DICTIONARY.csv", index=False)

    # 2. Dataset statistics CSV
    stats_rows = [
        {
            "part": "Part A — Interview Relevance (SBERT + RF)",
            "source_dataset": summary_a["source_path"],
            "raw_records": summary_a["total_raw"],
            "excluded_records": summary_a["excluded_unanswered"],
            "supervised_records": summary_a["eligible_records"],
            "authentic_records": summary_a["authentic_records"],
            "synthetic_records": summary_a["synthetic_records"],
            "unique_groups": summary_a["unique_groups"],
            "dev_records": summary_a["dev_records"],
            "locked_test_records": summary_a["locked_test_records"],
            "cross_split_group_overlap": summary_a["cross_split_group_overlap"],
            "positive_class_count": summary_a["class_distribution"].get("Relevant", 0),
            "negative_class_count": summary_a["class_distribution"].get("Irrelevant", 0),
        },
        {
            "part": "Part B — Patient Eligibility (CatBoost + EBM + Ensemble)",
            "source_dataset": summary_b["source_path"],
            "raw_records": summary_b["total_raw"],
            "excluded_records": summary_b["excluded_pending"],
            "supervised_records": summary_b["eligible_records"],
            "authentic_records": summary_b["authentic_records"],
            "synthetic_records": summary_b["synthetic_records"],
            "unique_groups": summary_b["unique_patients_supervised"],
            "dev_records": summary_b["dev_records"],
            "locked_test_records": summary_b["locked_test_records"],
            "cross_split_group_overlap": summary_b["cross_split_group_overlap"],
            "positive_class_count": summary_b["class_distribution"].get("Eligible", 0),
            "negative_class_count": summary_b["class_distribution"].get("Ineligible", 0),
        },
    ]
    pd.DataFrame(stats_rows).to_csv(REP_DIR / "PIPELINE2_DATASET_STATISTICS.csv", index=False)

    with (REP_DIR / "audit_summary.json").open("w", encoding="utf-8") as f:
        json.dump({"part_a": summary_a, "part_b": summary_b}, f, indent=2)


if __name__ == "__main__":
    sa = prepare_part_a_interview()
    sb = prepare_part_b_eligibility()
    write_feature_dictionary_and_stats(sa, sb)
    print(json.dumps({"part_a": sa, "part_b": sb}, indent=2))
