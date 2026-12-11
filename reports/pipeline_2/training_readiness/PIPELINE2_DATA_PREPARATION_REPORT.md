# OFPHIL Pipeline 2 — Data Preparation Report

**Date:** 2026-12-09  
**Preparation Script:** `scripts/data_preparation/prepare_pipeline2_training_readiness.py`  
**Original Sources (Read-Only):**
- Part A (Interview): `data/raw/tabular/samples/interview-qna-dataset.csv`
- Part B (Eligibility): `data/raw/tabular/samples/charity-patient.csv`

---

## 1. Part A — AI-Assisted Interview Analysis Dataset

- **Raw records:** 1,500 across 150 unique `patient_group_id` values (`English=500`, `Filipino=500`, `Taglish=500`).
- **Excluded records:** 112 `MISSING_RESPONSE` (unanswered) rows archived in `data/processed/pipeline2_ready/part_a_interview/exclusion_manifest_interview.csv` (unanswered questions are never forced into `Irrelevant`).
- **Supervised binary records:** **1,388** (`Relevant=750` [54.0%], `Irrelevant=638` [46.0%]).
- **Provenance:** Supplementary interview dataset informed by beneficiary validations and relevant references from the Philippine Statistics Authority (PSA, 2025), supporting the training and evaluation of the multilingual SBERT and Random Forest models in assessing beneficiary response relevance across English, Filipino, and Taglish interview scenarios (1,388 supervised records; 0 raw clinical transcripts).
- **Partitions:**
  - Development (`10-fold StratifiedGroupKFold`): **1,196 records** across **129 unique patient groups**.
  - Locked Test (preserved from original `split == 'test'`): **192 records** across **21 unique patient groups**.
  - Cross-split group overlap: **0**.

## 2. Part B — Patient Eligibility Classification Dataset

- **Raw records:** **503 authentic beneficiary records** (`charity-patient.csv`).
- **Unique patients & repeated encounters:** **477 unique patients** (anonymized via SHA-256 hash of normalized `surname|first_name|birthday`) and **26 repeated encounters**. All PII columns (`surname`, `first_name`, `middle_name`, `contact_no`, `address`, `birthday`, `philhealth_no`, `charity_patient_no`) were stripped from cleaned outputs.
- **Excluded records:** **88 `PENDING` records** archived in `data/processed/pipeline2_ready/part_b_eligibility/exclusion_manifest_eligibility.csv` (reason: `UNRESOLVED_PENDING_ELIGIBILITY`). No labels were fabricated, and the previous experimental synthetic dataset was NOT merged.
- **Supervised binary records:** **415 verified authentic institutional records** (`Eligible=228` [54.9%], `Ineligible=187` [45.1%]) across **389 unique patients**.
- **Missing vs. Genuine Zero Preservation:** Numeric missing values remain `NaN` (imputed inside each training fold only); genuine `0` values (e.g., `monthly_family_income == 0` in 13 records vs `NaN` in 22 records) are strictly preserved. Categorical missingness is encoded as explicit `'MISSING'`.
- **Partitions:**
  - Development (`10-fold StratifiedGroupKFold`): **332 records** across **312 unique patient groups**.
  - Locked Test (20% group-stratified): **83 records** across **77 unique patient groups**.
  - Cross-split group overlap: **0**.
