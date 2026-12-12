# OFPHIL Patient Eligibility — Institutional Basis and Criteria Audit

**Date:** 2026-12-12  
**Scope:** CPU-only institutional documentation & dataset basis audit for Pipeline 2 (Patient Eligibility Classification). No institutional thresholds, income brackets, or scoring weights were invented.

---

## 1. Documented Eligibility Criteria Inventory

| Criterion | Basis Status | Source Artifact | Required Supporting Evidence | Related Dataset Feature(s) | Pre-Decision Available? | Implementation Status | Required Institutional Confirmation |
|---|---|---|---|---|---|---|---|
| **1. Financial Capacity & Household Burden** | *Inferred from MSW Intake Schema* | `charity-patient.csv`, `PIPELINE2_FINAL_FEATURE_DICTIONARY.csv` | Proof of Income / Employment, Utility Bills | `monthly_family_income`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `household_size`, `number_of_dependents`, `employment_status` | Yes | Implemented in 16-feat & 23-feat pipelines | Written OFPHIL MSW income/poverty threshold or sliding-scale rubric (if any) |
| **2. Treatment Cost vs. Ability to Pay** | *Inferred from MSW Intake Schema* | `charity-patient.csv`, `feature_exclusion_policy.json` | Medical Record / Treatment Plan / Cost Quotation | `cost_of_treatment`, `type_of_treatment_surgery`, `assistance_type` | Yes | Implemented in 16-feat & 23-feat pipelines | Written policy on cost-to-income ratio or charity coverage cap |
| **3. Clinical Urgency & Ophthalmic Need** | *Inferred from MSW Intake Schema* | `charity-patient.csv`, `PIPELINE2_FINAL_FEATURE_DICTIONARY.csv` | Medical Certificate / Diagnosis | `diagnosis_severity`, `laterality`, `patient_clinical_type` | Yes | Implemented in 16-feat & 23-feat pipelines | Written clinical prioritization criteria from OFPHIL Medical Director / MSW |
| **4. Socioeconomic & Sectoral Vulnerability** | *Inferred from MSW Intake Schema* | `charity-patient.csv`, `PIPELINE2_FINAL_FEATURE_DICTIONARY.csv` | Government ID, Sectoral/PWD/Senior ID, Certificate of Indigency | `residence_status`, `housing_condition`, `sectoral_membership`, `disability_status` | Yes | Implemented in 16-feat & 23-feat pipelines | Confirmation of priority groups (Indigent, Senior, PWD, Solo Parent) |
| **5. Documentary Completeness** | *Observed in 23-feat Schema (Excluded in 16-feat)* | `PIPELINE2_FINAL_FEATURE_DICTIONARY.csv` | Certificate of Indigency, Proof of Income, Gov ID, Utility Bill, Referral Letter, PhilHealth, Medical Record | 7 document-presence flags (excluded in `part_b_eligibility_16feat`) | Yes (intake) | Optional / Excluded from financial-eligibility ML to avoid penalizing missing docs | Written MSW rule on whether missing documents trigger *Pending/Resubmission* vs. *Ineligible* |
| **6. Repeat-Assistance / Promissory Policy** | *Observed in Historical `status` Labels* | `ofphil_cleaned_tabular.csv` (`FIRST-TIME`, `MAX`, `PROMISSORY`, `APPROVED`, `DISAPPROVED`) | Prior assistance ledger | Excluded from `X` (post-decision target proxy) | No (decision output) | Excluded from predictors to prevent 100% target leakage | Written MSW definition of `FIRST-TIME`, `MAX`, and `PROMISSORY` relative to charity eligibility |

---

## 2. Documented OFPHIL Financial & DOH-PIE MSW Classification Rubric (`backend/app/services/classification_service.py`)

Implemented in `backend/app/services/classification_service.py` (lines 30–104):
- **Financial Reference Constants:** Monthly Per Capita Poverty Threshold (`PCPT_REFERENCE`) = **`₱3,368.40`** (`FAMILY_OF_FIVE_REFERENCE` = **`₱16,842.00`**).
- **Precedence-Ordered Classification Tiers:**

| Tier (`PRECEDENCE_ORDER`) | Monthly Per Capita Income (PHP) | MSW Scoring Thresholds (DOH-PIE) |
|---|---|---|
| **`INDIGENT`** | **`≤ ₱4,715.76`** | Severity `≥ 3.8`, Coping `≥ 3.8`, Risk `≥ 65.0`, Init Income `≤ ₱14,000.00` |
| **`FINANCIALLY_INCAPACITATED_B1`** | **`₱4,715.77 – ₱6,063.12`** | Severity `≥ 2.8`, Coping `≥ 2.8`, Risk `≥ 45.0` |
| **`FINANCIALLY_INCAPACITATED_B2`** | **`₱6,063.13 – ₱7,410.48`** | Risk `≥ 30.0`, Init Income `≤ ₱25,000.00` |
| **`FINANCIALLY_CAPACITATED`** | **`> ₱7,410.48`** | Below all indigent / incapacitated thresholds |

- **DOH-PIE 6-Level Qualitative-to-Numerical Mappings:**
  - **Severity (`1.0 – 6.0`):** `LEVEL_1_MINIMAL`, `LEVEL_2_MILD`, `LEVEL_3_MODERATE`, `LEVEL_4_MODERATELY_SEVERE`, `LEVEL_5_SEVERE`, `LEVEL_6_CATASTROPHIC`.
  - **Coping (`1.0 – 6.0`):** `LEVEL_1_SUPERIOR`, `LEVEL_2_ADEQUATE`, `LEVEL_3_VULNERABLE`, `LEVEL_4_INADEQUATE`, `LEVEL_5_SEVERE_BREAKDOWN`, `LEVEL_6_CRISIS`.

---

## 3. Explicit Distinction: Verified vs. Missing Institutional Evidence
- **Verified in Repository:** Intake form fields (`71` columns in `charity-patient.csv`), MSW documentary checklist (`7` supporting document types), OFPHIL Financial & DOH-PIE MSW Rubric (`classification_service.py`), and historical adjudication outcomes (`503` authentic records; `415` labeled, `88` pending).
- **Missing Institutional Evidence (Must Be Obtained from OFPHIL MSW Before Defense):**
  1. Official signed **OFPHIL MSW Validation Form** confirming the exact `INDIGENT / B1 / B2 / CAPACITATED` rubric and `PROMISSORY / MAX` label mappings.
  2. Official **Statistician Consultation Sign-off** on sample size (`n=415`), 10-fold StratifiedGroupKFold design, and feature selection (`16` vs. `23` predictors).
