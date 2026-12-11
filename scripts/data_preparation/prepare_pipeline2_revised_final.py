"""
OFPHIL Pipeline 2 — Revised Data Preparation & Focused Pre-Training Leakage Verification.

1. Part B (16-predictor authentic eligibility):
   - Retains exact 415 supervised authentic records (332 dev / 83 locked test, 0 group overlap)
   - Removes 7 document attachment columns from model inputs (raw datasets untouched)
   - Rechecks exact feature duplicates on the 16 predictors
   - Saves revised 16-feature schema & feature dictionary

2. Part A (Leakage-corrected, template-family-grouped interview dataset):
   - Preserves original 1,388 benchmark untouched
   - Deduplicates exact (question_clean, response_clean) pairs -> keeps unique Q&A pairs
   - Groups all rows by normalized response template family (numbers -> <NUM>, punctuation stripped)
     so NO exact response, normalized template, or paraphrase family crosses dev/test or CV folds
   - Creates StratifiedGroupKFold (10-fold) on dev + locked test (~15-20%) grouped by template_family_id
   - Verifies 0 exact QA overlap, 0 exact response overlap, 0 normalized template overlap across partitions
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import StratifiedGroupKFold

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PART_A_ORIG = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview"
PART_B_ORIG = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility"
PART_A_REV = PROJECT_ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup"
PART_B_REV = PROJECT_ROOT / "data/processed/pipeline2_ready/part_b_eligibility_16feat"
PKG_DIR = PROJECT_ROOT / "reports/OFPHIL_PIPELINE2_FINAL_MODEL_RESULTS"

NUM_COLS_16 = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]
CAT_COLS_16 = [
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
FEAT_16 = NUM_COLS_16 + CAT_COLS_16
REMOVED_DOC_COLS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

CATEGORY_TO_INDICATOR = {
    "monthly_family_income": "Financial Capacity",
    "monthly_household_expenses": "Financial Capacity",
    "monthly_utility_expenses": "Financial Capacity",
    "employment_status": "Employment & Livelihood",
    "household_size": "Household Composition",
    "number_of_dependents": "Household Composition",
    "housing_status": "Housing Conditions",
    "medical_procedure": "Medical Need & Cost",
    "laterality": "Medical Need & Cost",
    "cost_of_treatment": "Medical Need & Cost",
}


def norm_template(text: str) -> str:
    s = str(text).lower().strip()
    s = re.sub(r"\d+(?:[.,]\d+)?", "<NUM>", s)
    s = re.sub(r"[^\w\s<>]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def prepare_part_b_16feat() -> dict:
    PART_B_REV.mkdir(parents=True, exist_ok=True)
    clean = pd.read_csv(PART_B_ORIG / "eligibility_cleaned_415.csv")
    dev = pd.read_csv(PART_B_ORIG / "eligibility_dev_10fold.csv")
    test = pd.read_csv(PART_B_ORIG / "eligibility_locked_test.csv")

    # Drop the 7 document attachment columns from model-ready tables
    drop_cols = [c for c in REMOVED_DOC_COLS if c in clean.columns]
    clean_16 = clean.drop(columns=drop_cols)
    dev_16 = dev.drop(columns=[c for c in REMOVED_DOC_COLS if c in dev.columns])
    test_16 = test.drop(columns=[c for c in REMOVED_DOC_COLS if c in test.columns])

    clean_16.to_csv(PART_B_REV / "eligibility_cleaned_415_16feat.csv", index=False)
    dev_16.to_csv(PART_B_REV / "eligibility_dev_10fold_16feat.csv", index=False)
    test_16.to_csv(PART_B_REV / "eligibility_locked_test_16feat.csv", index=False)

    # Verification
    dev_g = set(dev_16["patient_group_id"])
    test_g = set(test_16["patient_group_id"])
    group_overlap = len(dev_g & test_g)

    dup_total = int(clean_16.duplicated(subset=FEAT_16).sum())
    clean_16["_fkey"] = clean_16[FEAT_16].fillna("__NA__").astype(str).agg("|".join, axis=1)
    dup_groups = clean_16.groupby("_fkey").filter(lambda g: len(g) > 1)
    conflict_dups = int(sum(g["target"].nunique() > 1 for _, g in dup_groups.groupby("_fkey")))

    dev_keys = set(dev_16[FEAT_16].fillna("__NA__").astype(str).agg("|".join, axis=1))
    test_keys = test_16[FEAT_16].fillna("__NA__").astype(str).agg("|".join, axis=1)
    test_in_dev_dups = int(test_keys.isin(dev_keys).sum())

    # Feature dictionary for 16 predictors
    fdict_rows = []
    for idx, c in enumerate(FEAT_16):
        ftype = "numerical" if c in NUM_COLS_16 else "categorical"
        n_miss = int(dev_16[c].isna().sum()) if ftype == "numerical" else int((dev_16[c].isna() | (dev_16[c].astype(str) == "MISSING")).sum())
        fdict_rows.append({
            "index": idx,
            "feature_name": c,
            "data_type": ftype,
            "available_pre_decision": True,
            "missing_count_dev": n_miss,
            "missing_pct_dev": round(100.0 * n_miss / len(dev_16), 2),
            "unique_values_dev": int(dev_16[c].nunique(dropna=True)),
        })
    pd.DataFrame(fdict_rows).to_csv(PKG_DIR / "reports" / "revised_16_predictor_feature_dictionary.csv", index=False)

    return {
        "total_supervised": int(len(clean_16)),
        "dev_records": int(len(dev_16)),
        "locked_test_records": int(len(test_16)),
        "class_dist_total": clean_16["target"].value_counts().to_dict(),
        "class_dist_dev": dev_16["target"].value_counts().to_dict(),
        "class_dist_test": test_16["target"].value_counts().to_dict(),
        "num_features": len(NUM_COLS_16),
        "cat_features": len(CAT_COLS_16),
        "removed_doc_features": REMOVED_DOC_COLS,
        "status_in_features": "status" in FEAT_16,
        "patient_group_overlap_dev_test": group_overlap,
        "exact_16feat_duplicates_total": dup_total,
        "conflicting_target_duplicates": conflict_dups,
        "test_rows_exact_16feat_in_dev": test_in_dev_dups,
    }


def prepare_part_a_leakage_corrected() -> dict:
    PART_A_REV.mkdir(parents=True, exist_ok=True)
    orig = pd.read_csv(PART_A_ORIG / "interview_cleaned_1388.csv")
    orig["indicator_group"] = orig["question_category"].map(CATEGORY_TO_INDICATOR).fillna("Other")
    orig["response_template"] = orig["response_clean"].map(norm_template)

    # Deduplicate exact (question_clean, response_clean) pairs
    dedup = orig.drop_duplicates(subset=["question_clean", "response_clean"], keep="first").reset_index(drop=True)
    exact_qa_removed = int(len(orig) - len(dedup))

    # Assign template family ID so identical normalized responses NEVER cross dev/test or CV folds
    # Also merge near-duplicate templates via TF-IDF >= 0.85 connected components
    uniq_templates = sorted(dedup["response_template"].unique())
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    X_t = vec.fit_transform(uniq_templates)
    sim = cosine_similarity(X_t)

    # Union-Find for near-duplicate template families (cosine >= 0.85)
    parent = list(range(len(uniq_templates)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    rows_i, cols_j = np.where(np.triu(sim, k=1) >= 0.85)
    for i, j in zip(rows_i, cols_j):
        union(int(i), int(j))

    t2fam = {t: f"TFAM_{find(idx):04d}" for idx, t in enumerate(uniq_templates)}
    dedup["template_family_id"] = dedup["response_template"].map(t2fam)

    # StratifiedGroupKFold (5 folds -> pick fold 0 as ~20% locked test) grouped by template_family_id
    sgkf_split = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    y = dedup["label_binary"].to_numpy()
    groups = dedup["template_family_id"].to_numpy()
    train_idx, test_idx = next(sgkf_split.split(dedup, y, groups))

    dev_df = dedup.iloc[train_idx].reset_index(drop=True)
    test_df = dedup.iloc[test_idx].reset_index(drop=True)

    # 10-fold StratifiedGroupKFold inside dev_df grouped by template_family_id
    n_dev_groups = dev_df["template_family_id"].nunique()
    n_folds = min(10, n_dev_groups)
    sgkf_cv = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=42)
    dev_df["cv_fold"] = -1
    for fold, (_, va_i) in enumerate(sgkf_cv.split(dev_df, dev_df["label_binary"], dev_df["template_family_id"])):
        dev_df.loc[va_i, "cv_fold"] = fold

    dedup.to_csv(PART_A_REV / "interview_dedup_all.csv", index=False)
    dev_df.to_csv(PART_A_REV / "interview_dev_10fold_v2.csv", index=False)
    test_df.to_csv(PART_A_REV / "interview_locked_test_v2.csv", index=False)

    # Verify zero overlap across dev and locked test
    dev_qa = set(zip(dev_df["question_clean"], dev_df["response_clean"]))
    test_qa_ov = sum((q, r) in dev_qa for q, r in zip(test_df["question_clean"], test_df["response_clean"]))
    dev_resp = set(dev_df["response_clean"])
    test_resp_ov = int(test_df["response_clean"].isin(dev_resp).sum())
    dev_tpl = set(dev_df["response_template"])
    test_tpl_ov = int(test_df["response_template"].isin(dev_tpl).sum())
    dev_fam = set(dev_df["template_family_id"])
    test_fam_ov = int(test_df["template_family_id"].isin(dev_fam).sum())

    # Near-duplicate check (TF-IDF >= 0.85)
    v2 = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    Xd = v2.fit_transform(dev_df["response_clean"].astype(str))
    Xt = v2.transform(test_df["response_clean"].astype(str))
    max_sim = cosine_similarity(Xt, Xd).max(axis=1)
    near_dup_085 = int((max_sim >= 0.85).sum())

    # Recheck response-only shortcut on revised split
    lr_r = LogisticRegression(max_iter=500).fit(Xd, dev_df["label_binary"])
    resp_only_auc = float(roc_auc_score(test_df["label_binary"], lr_r.predict_proba(Xt)[:, 1]))
    resp_only_acc = float(accuracy_score(test_df["label_binary"], lr_r.predict(Xt)))

    # Recheck length-only shortcut
    dl = dev_df["response_clean"].str.split().str.len().to_numpy().reshape(-1, 1)
    tl = test_df["response_clean"].str.split().str.len().to_numpy().reshape(-1, 1)
    lr_l = LogisticRegression().fit(dl, dev_df["label_binary"])
    len_auc = float(roc_auc_score(test_df["label_binary"], lr_l.predict_proba(tl)[:, 1]))

    return {
        "original_records": int(len(orig)),
        "exact_qa_duplicates_removed": exact_qa_removed,
        "revised_dedup_records": int(len(dedup)),
        "unique_template_families": int(dedup["template_family_id"].nunique()),
        "dev_records": int(len(dev_df)),
        "locked_test_records": int(len(test_df)),
        "cv_folds": int(n_folds),
        "class_dist_dedup": dedup["label_binary"].value_counts().to_dict(),
        "class_dist_dev": dev_df["label_binary"].value_counts().to_dict(),
        "class_dist_test": test_df["label_binary"].value_counts().to_dict(),
        "test_exact_qa_in_dev": int(test_qa_ov),
        "test_exact_resp_in_dev": test_resp_ov,
        "test_norm_template_in_dev": test_tpl_ov,
        "test_template_family_in_dev": test_fam_ov,
        "test_tfidf_near_dup_ge_085": near_dup_085,
        "revised_response_only_tfidf_auc_test": round(resp_only_auc, 4),
        "revised_response_only_tfidf_acc_test": round(resp_only_acc, 4),
        "revised_length_only_auc_test": round(len_auc, 4),
    }


def main() -> None:
    (PKG_DIR / "reports").mkdir(parents=True, exist_ok=True)
    summary = {
        "part_b_16feat": prepare_part_b_16feat(),
        "part_a_v2_dedup": prepare_part_a_leakage_corrected(),
    }
    with (PKG_DIR / "reports" / "revised_data_prep_and_leakage_verification.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
