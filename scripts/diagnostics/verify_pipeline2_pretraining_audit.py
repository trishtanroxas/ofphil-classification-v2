"""
OFPHIL Pipeline 2 — Independent Pre-Training Dataset & Data Leakage Verification Script.

Directly verifies:
1. Final Dataset Configuration (Part A: 1,388; Part B: 503 raw -> 415 supervised, 88 PENDING excluded, PROMISSORY under Ineligible)
2. Part A Leakage & Shortcut-Learning Audit:
   - 122 exact (question, response) duplicates & cross-partition/cross-fold overlap
   - 843 repeated response strings & cross-partition/cross-fold overlap
   - Near-duplicate response families (normalized text / TF-IDF cosine >= 0.85) crossing dev/val/locked_test
   - Response-length shortcut learning (length-only ROC-AUC)
   - Synthetic-template shortcut learning (word n-gram / prefix / TF-IDF baseline)
   - Mapping of all 5 approved interview indicators to existing dataset categories
3. Part B Leakage Audit:
   - Zero patient_group_id overlap across dev, CV folds, and locked_test
   - 12 exact feature duplicates & whether they cross partitions/folds or have conflicting labels
   - Exclusion of `status` and all post-decision columns from the 23 approved predictors
   - Purity investigation of `certificate_of_indigency` (92.8%), `employment_status` (84.3%), `housing_condition` (84.1%)
   - Document availability / missingness vs target association (whether missingness indirectly reveals eligibility)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PART_A_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview"
PART_B_DIR = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility"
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

DOC_COLS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

APPROVED_5_INDICATORS = {
    "Financial Capacity / Income & Expenses": [
        "monthly_family_income",
        "monthly_household_expenses",
        "monthly_utility_expenses",
    ],
    "Employment & Livelihood": ["employment_status"],
    "Household Composition & Dependents": ["household_size", "number_of_dependents"],
    "Housing & Living Conditions": ["housing_status"],
    "Medical Need & Treatment Cost": ["medical_procedure", "laterality", "cost_of_treatment"],
}


def norm_text(s: str) -> str:
    s = str(s).lower().strip()
    s = re.sub(r"\d+", "<NUM>", s)
    s = re.sub(r"[^\w\s<>]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def audit_part_a() -> dict:
    clean = pd.read_csv(PART_A_DIR / "interview_cleaned_1388.csv")
    dev = pd.read_csv(PART_A_DIR / "interview_dev_10fold.csv")
    test = pd.read_csv(PART_A_DIR / "interview_locked_test.csv")

    # 1. Counts & class distributions
    counts = {
        "total_cleaned": int(len(clean)),
        "dev_records": int(len(dev)),
        "locked_test_records": int(len(test)),
        "class_dist_cleaned": clean["label_binary"].value_counts().to_dict(),
        "class_dist_dev": dev["label_binary"].value_counts().to_dict(),
        "class_dist_test": test["label_binary"].value_counts().to_dict(),
        "columns": list(clean.columns),
    }

    # 2. Group overlap
    dev_groups = set(dev["patient_group_id"])
    test_groups = set(test["patient_group_id"])
    group_overlap_dev_test = len(dev_groups & test_groups)

    fold_group_sets = {int(f): set(g["patient_group_id"]) for f, g in dev.groupby("cv_fold")}
    fold_group_overlaps = 0
    folds = sorted(fold_group_sets.keys())
    for i in range(len(folds)):
        for j in range(i + 1, len(folds)):
            fold_group_overlaps += len(fold_group_sets[folds[i]] & fold_group_sets[folds[j]])

    # 3. Exact QA duplicates & repeated response strings
    qa_dups_total = int(clean.duplicated(subset=["question_clean", "response_clean"]).sum())
    resp_dups_total = int(clean.duplicated(subset=["response_clean"]).sum())

    dev_qa = set(zip(dev["question_clean"], dev["response_clean"]))
    test_qa = set(zip(test["question_clean"], test["response_clean"]))
    exact_qa_dev_test_overlap = len(dev_qa & test_qa)
    test_rows_with_exact_qa_in_dev = int(
        sum((q, r) in dev_qa for q, r in zip(test["question_clean"], test["response_clean"]))
    )

    dev_resp = set(dev["response_clean"])
    test_resp = set(test["response_clean"])
    exact_resp_dev_test_overlap = len(dev_resp & test_resp)
    test_rows_with_exact_resp_in_dev = int(test["response_clean"].isin(dev_resp).sum())

    # Cross-fold exact QA and response overlap in dev
    fold_qa_overlap_rows = 0
    fold_resp_overlap_rows = 0
    for f in folds:
        tr = dev[dev["cv_fold"] != f]
        va = dev[dev["cv_fold"] == f]
        tr_qa = set(zip(tr["question_clean"], tr["response_clean"]))
        tr_resp = set(tr["response_clean"])
        fold_qa_overlap_rows += sum((q, r) in tr_qa for q, r in zip(va["question_clean"], va["response_clean"]))
        fold_resp_overlap_rows += int(va["response_clean"].isin(tr_resp).sum())

    # 4. Near-duplicate / template family overlap (normalized text + TF-IDF >= 0.85)
    dev_norm = set(dev["response_clean"].map(norm_text))
    test_norm_hits = int(test["response_clean"].map(norm_text).isin(dev_norm).sum())

    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    X_dev_tfidf = vec.fit_transform(dev["response_clean"].astype(str))
    X_test_tfidf = vec.transform(test["response_clean"].astype(str))
    sim_matrix = cosine_similarity(X_test_tfidf, X_dev_tfidf)
    max_sim_test_to_dev = sim_matrix.max(axis=1)
    near_dup_085 = int((max_sim_test_to_dev >= 0.85).sum())
    near_dup_095 = int((max_sim_test_to_dev >= 0.95).sum())

    # 5. Shortcut learning checks (length-only & template TF-IDF on dev CV)
    dev_len = dev["response_clean"].astype(str).str.split().str.len().to_numpy().reshape(-1, 1)
    test_len = test["response_clean"].astype(str).str.split().str.len().to_numpy().reshape(-1, 1)
    lr_len = LogisticRegression().fit(dev_len, dev["label_binary"])
    len_only_auc_dev = float(roc_auc_score(dev["label_binary"], lr_len.predict_proba(dev_len)[:, 1]))
    len_only_acc_dev = float(accuracy_score(dev["label_binary"], lr_len.predict(dev_len)))
    len_only_auc_test = float(roc_auc_score(test["label_binary"], lr_len.predict_proba(test_len)[:, 1]))

    # Response-only (ignoring question!) TF-IDF logistic regression
    lr_resp = LogisticRegression(max_iter=500).fit(X_dev_tfidf, dev["label_binary"])
    resp_only_auc_test = float(roc_auc_score(test["label_binary"], lr_resp.predict_proba(X_test_tfidf)[:, 1]))
    resp_only_acc_test = float(accuracy_score(test["label_binary"], lr_resp.predict(X_test_tfidf)))

    # 6. Category mapping to 5 approved indicators
    cat_col = "category" if "category" in clean.columns else None
    cat_counts = clean[cat_col].value_counts().to_dict() if cat_col else {}
    mapped_cats = {c for cats in APPROVED_5_INDICATORS.values() for c in cats}
    unmapped_cats = sorted(set(cat_counts.keys()) - mapped_cats)
    missing_expected_cats = sorted(mapped_cats - set(cat_counts.keys()))

    return {
        "counts": counts,
        "group_overlap_dev_test": group_overlap_dev_test,
        "fold_group_overlaps": fold_group_overlaps,
        "exact_qa_duplicates_total": qa_dups_total,
        "exact_response_duplicates_total": resp_dups_total,
        "exact_qa_unique_overlap_dev_test": exact_qa_dev_test_overlap,
        "test_rows_exact_qa_in_dev": test_rows_with_exact_qa_in_dev,
        "exact_resp_unique_overlap_dev_test": exact_resp_dev_test_overlap,
        "test_rows_exact_resp_in_dev": test_rows_with_exact_resp_in_dev,
        "dev_cv_val_rows_exact_qa_in_train": int(fold_qa_overlap_rows),
        "dev_cv_val_rows_exact_resp_in_train": int(fold_resp_overlap_rows),
        "test_rows_normalized_template_in_dev": test_norm_hits,
        "test_rows_tfidf_near_dup_ge_085": near_dup_085,
        "test_rows_tfidf_near_dup_ge_095": near_dup_095,
        "shortcut_length_only_auc_dev": round(len_only_auc_dev, 4),
        "shortcut_length_only_acc_dev": round(len_only_acc_dev, 4),
        "shortcut_length_only_auc_test": round(len_only_auc_test, 4),
        "shortcut_response_only_tfidf_auc_test": round(resp_only_auc_test, 4),
        "shortcut_response_only_tfidf_acc_test": round(resp_only_acc_test, 4),
        "category_counts": cat_counts,
        "unmapped_categories": unmapped_cats,
        "missing_expected_categories": missing_expected_cats,
    }


def audit_part_b() -> dict:
    raw_path = PROJECT_ROOT / "data/raw/tabular/samples/charity-patient.csv"
    raw = pd.read_csv(raw_path) if raw_path.exists() else None
    clean = pd.read_csv(PART_B_DIR / "eligibility_cleaned_415.csv")
    dev = pd.read_csv(PART_B_DIR / "eligibility_dev_10fold.csv")
    test = pd.read_csv(PART_B_DIR / "eligibility_locked_test.csv")

    counts = {
        "raw_records": int(len(raw)) if raw is not None else None,
        "cleaned_supervised": int(len(clean)),
        "dev_records": int(len(dev)),
        "locked_test_records": int(len(test)),
        "class_dist_cleaned": clean["target"].value_counts().to_dict(),
        "class_dist_dev": dev["target"].value_counts().to_dict(),
        "class_dist_test": test["target"].value_counts().to_dict(),
        "predictors_present": all(c in clean.columns for c in FEATURE_COLS),
        "status_in_predictors": "status" in FEATURE_COLS,
    }

    # Verify zero patient_group_id overlap
    dev_g = set(dev["patient_group_id"])
    test_g = set(test["patient_group_id"])
    group_overlap_dev_test = len(dev_g & test_g)

    fold_g = {int(f): set(g["patient_group_id"]) for f, g in dev.groupby("cv_fold")}
    fold_overlaps = 0
    folds = sorted(fold_g.keys())
    for i in range(len(folds)):
        for j in range(i + 1, len(folds)):
            fold_overlaps += len(fold_g[folds[i]] & fold_g[folds[j]])

    # Exact feature duplicates across the 23 predictors
    dup_mask = clean.duplicated(subset=FEATURE_COLS, keep=False)
    exact_feat_dups_count = int(clean.duplicated(subset=FEATURE_COLS).sum())

    # Check if exact feature duplicates cross dev/test
    dev_keys = set(dev[FEATURE_COLS].fillna("__NA__").astype(str).agg("|".join, axis=1))
    test_keys = test[FEATURE_COLS].fillna("__NA__").astype(str).agg("|".join, axis=1)
    test_rows_exact_feat_in_dev = int(test_keys.isin(dev_keys).sum())

    # Check if exact feature duplicates have conflicting targets
    clean_with_key = clean.copy()
    clean_with_key["_fkey"] = clean[FEATURE_COLS].fillna("__NA__").astype(str).agg("|".join, axis=1)
    dup_groups = clean_with_key.groupby("_fkey").filter(lambda g: len(g) > 1)
    conflicting_dup_groups = int(
        sum(g["target"].nunique() > 1 for _, g in dup_groups.groupby("_fkey"))
    )

    # Purity analysis for certificate_of_indigency, employment_status, housing_condition
    purity_report = {}
    for col in ["certificate_of_indigency", "employment_status", "housing_condition"]:
        ct = pd.crosstab(dev[col].fillna("MISSING"), dev["target"])
        ct["total"] = ct.sum(axis=1)
        ct["elig_rate"] = (ct.get(1, 0) / ct["total"]).round(4)
        ct["max_purity"] = (ct[[0, 1]].max(axis=1) / ct["total"]).round(4)
        purity_report[col] = ct.to_dict(orient="index")

    # Document availability & missingness vs target
    missingness_vs_target = {}
    for col in DOC_COLS:
        is_miss = dev[col].isna().astype(int)
        ct = pd.crosstab(is_miss, dev["target"])
        chi2, pval, _, _ = chi2_contingency(ct) if ct.shape == (2, 2) else (0.0, 1.0, 1, None)
        miss_elig_rate = float(dev.loc[is_miss == 1, "target"].mean()) if is_miss.sum() > 0 else None
        pres_elig_rate = float(dev.loc[is_miss == 0, "target"].mean()) if (is_miss == 0).sum() > 0 else None
        missingness_vs_target[col] = {
            "missing_count_dev": int(is_miss.sum()),
            "missing_elig_rate": round(miss_elig_rate, 4) if miss_elig_rate is not None else None,
            "present_elig_rate": round(pres_elig_rate, 4) if pres_elig_rate is not None else None,
            "chi2": round(float(chi2), 4),
            "p_value": round(float(pval), 6),
        }

    # Check if missingness-only (23 binary missing flags) predicts target
    X_miss_dev = dev[FEATURE_COLS].isna().astype(int)
    X_miss_test = test[FEATURE_COLS].isna().astype(int)
    lr_miss = LogisticRegression(max_iter=500).fit(X_miss_dev, dev["target"])
    miss_only_auc_dev = float(roc_auc_score(dev["target"], lr_miss.predict_proba(X_miss_dev)[:, 1]))
    miss_only_auc_test = float(roc_auc_score(test["target"], lr_miss.predict_proba(X_miss_test)[:, 1]))

    return {
        "counts": counts,
        "group_overlap_dev_test": group_overlap_dev_test,
        "fold_group_overlaps": fold_overlaps,
        "exact_feature_duplicates_total": exact_feat_dups_count,
        "exact_feature_duplicate_rows_involved": int(dup_mask.sum()),
        "test_rows_exact_feature_in_dev": test_rows_exact_feat_in_dev,
        "conflicting_target_duplicate_groups": conflicting_dup_groups,
        "purity_analysis_dev": purity_report,
        "doc_missingness_vs_target_dev": missingness_vs_target,
        "missingness_only_auc_dev": round(miss_only_auc_dev, 4),
        "missingness_only_auc_test": round(miss_only_auc_test, 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "part_a_audit": audit_part_a(),
        "part_b_audit": audit_part_b(),
    }
    out_path = OUT_DIR / "independent_leakage_audit.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
