# OFPHIL Pipeline 2 — Feature Engineering Report

**Date:** 2026-12-09  
**Feature Dictionary:** `reports/pipeline_2/training_readiness/PIPELINE2_FINAL_FEATURE_DICTIONARY.csv`

---

## 1. Part A — SBERT & Random Forest Feature Engineering

- **Multilingual Text Preprocessing (`normalize_multilingual_text`):**
  - Unicode NFKC normalization, zero-width/BOM stripping, whitespace normalization, and empty-response detection.
  - Preserves Filipino/Taglish expressions, negation words (`hindi`, `wala`, `not`, `no`), and meaningful punctuation. No aggressive stop-word removal, stemming, or forced English translation.
- **Base Encoder:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim sentence embeddings, `max_seq_length=128` based on actual max response length of 20 words / P95 = 18 words).
- **Random Forest Pair Representation (1,537 dimensions):**
  - Question embedding `u` (384)
  - Answer embedding `v` (384)
  - Element-wise absolute difference `|u - v|` (384)
  - Element-wise interaction `u * v` (384)
  - Cosine similarity `cos(u, v)` (1)
- **Strict Exclusions:** Relevance labels, prior model predictions, and post-assessment outcomes are excluded from inputs.

## 2. Part B — Patient Eligibility (23 Approved Predictors)

- **6 Numeric Predictors:** `household_size`, `number_of_dependents`, `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `cost_of_treatment`.
  - Currency symbols (`₱`, `,`, `PHP`) stripped safely; negative/invalid values coerced to `NaN`; genuine `0` preserved distinct from `NaN`.
  - Median imputation fitted strictly inside each training fold.
- **17 Categorical Predictors:** `employment_status`, `residence_status`, `housing_condition`, `sectoral_membership`, `disability_status`, `diagnosis_severity`, `type_of_treatment_surgery`, `laterality`, `patient_clinical_type`, `assistance_type`, `certificate_of_indigency`, `proof_of_income_employment`, `government_id`, `utility_bill_document`, `referral_letter`, `philhealth_document`, `medical_record_diagnosis_treatment_plan`.
  - Native categorical handling in CatBoost and EBM; explicit `'MISSING'` category.
- **Strict Exclusions:** Pipeline 1 OCR confidence, document manipulation probabilities, forensic findings, interview relevance scores, demographic attributes (`age`, `sex` — kept separately in `eligibility_fairness_subgroups.csv` for authorized fairness auditing), and all post-decision fields (`status`, `approved_financial_assistance`, `remaining_medical_expenses`, `social_worker_assessment_rating`).
