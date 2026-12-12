# OFPHIL Patient Eligibility — Ground Truth & Label Semantics Audit

**Date:** 2026-12-12  
**Scope:** Verification of the 503 authentic institutional records, 415 labeled records, 88 excluded pending records, and original status-label semantics (no PII exposed).

---

## 1. Verified Record Counts (Confirmed Directly Against Workspace Files)

| Cohort | Verified Count | Source File |
|---|---:|---|
| **Total Authentic Institutional Records** | **`503`** | `reports/pipeline_2/dataset_expansion/charity_patient_final_503_provenance.csv` |
| **Excluded Unadjudicated (`PENDING`)** | **`88`** | `data/processed/pipeline2_ready/part_b_eligibility/exclusion_manifest_eligibility.csv` |
| **Labeled Records (`ELIGIBLE` / `INELIGIBLE`)** | **`415`** | `data/processed/pipeline2_ready/part_b_eligibility/eligibility_cleaned_415.csv` |
| — Eligible (`target = 1`) | **`228`** (`54.9%`) | `183` Dev (10-fold CV) + `45` Locked Test |
| — Ineligible (`target = 0`) | **`187`** (`45.1%`) | `149` Dev (10-fold CV) + `38` Locked Test |
| **Unique Patients Among `415` Labeled Records** | **`389`** | `data/processed/pipeline2_ready/part_b_eligibility/eligibility_group_manifest.csv` |

---

## 2. Institutional Meaning of Original Status Labels

In the historical tabular registry (`data/interim/cleaned/ofphil_cleaned_tabular.csv`), the raw `status` column contains six distinct administrative outcomes:
- **`FIRST-TIME` / `APPROVED`:** Patients approved for charity assistance (mapped to `ELIGIBLE`).
- **`MAX`:** Patients who have reached the maximum charity assistance limit (mapped in historical data — requires written MSW confirmation on whether `MAX` represents financial ineligibility or administrative cap).
- **`PROMISSORY`:** Patients placed on a promissory-note payment arrangement rather than full charity waiver — **critical ambiguity:** represents a *payment arrangement*, not necessarily financial ineligibility, and requires written MSW confirmation.
- **`DISAPPROVED`:** Denied charity assistance (mapped to `INELIGIBLE`).
- **`PENDING`:** Unadjudicated cases (`88` excluded from training/evaluation).

---

## 3. Label Provenance & Timing Audit
- **Who Assigned Labels:** Historical OFPHIL Medical Social Workers (MSWs) during case adjudication.
- **Timing:** Assigned **after** intake and MSW review, and in some cases alongside billing/promissory arrangements.
- **Leakage Safeguard:** `status`, `approved_financial_assistance`, `remaining_medical_expenses`, `social_worker_assessment_rating`, and post-assessment narratives are **100% excluded** from all predictor sets (`16`-feat, `23`-feat, `27`-feat).
