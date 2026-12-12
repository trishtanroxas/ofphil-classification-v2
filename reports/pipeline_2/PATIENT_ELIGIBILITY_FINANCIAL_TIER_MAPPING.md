# OFPHIL Patient Eligibility — Financial Tier Mapping & Feature Gap Analysis

**Date:** 2026-12-12

---

## 1. Relationship Between Financial/MSW Tiers and Binary Charity Eligibility

| Financial / MSW Tier | Relationship to Binary `ELIGIBLE` / `INELIGIBLE` | Institutional Confirmation Status |
|---|---|---|
| **`INDIGENT`** (`≤ ₱4,715.76/capita`) | Strongly aligned with **`ELIGIBLE`** (full charity subsidy) | Pending written MSW confirmation |
| **`FINANCIALLY_INCAPACITATED_B1`** (`₱4,715.77–₱6,063.12`) | Partial/tiered charity assistance; may map to `ELIGIBLE` depending on procedure cost | Pending written MSW confirmation |
| **`FINANCIALLY_INCAPACITATED_B2`** (`₱6,063.13–₱7,410.48`) | Partial subsidy or **`PROMISSORY`** payment arrangement — **cannot be assumed automatically `ELIGIBLE` or `INELIGIBLE`** | Pending written MSW confirmation |
| **`FINANCIALLY_CAPACITATED`** (`> ₱7,410.48`) | Generally aligned with **`INELIGIBLE`** for charity waiver unless catastrophic clinical cost applies | Pending written MSW confirmation |

---

## 2. Historical Status Semantics (`charity-patient.csv` / `ofphil_cleaned_tabular.csv`)
- **`CHARITY` / `FIRST-TIME` / `APPROVED`:** Approved charity assistance (`ELIGIBLE`).
- **`PROMISSORY`:** Payment arrangement (promissory note) — **not** purely financial ineligibility; requires MSW sign-off.
- **`MAX`:** Maximum charity assistance limit reached — administrative cap; requires MSW sign-off.
- **`DISAPPROVED`:** Denied charity assistance (`INELIGIBLE`).
- **`PENDING`:** Unadjudicated (`88` records excluded).

---

## 3. Feature Alignment & Missing Rubric-Derived Variables in the Final 16 Features
- **Present in the 16-Feature Model:** Raw components `monthly_family_income`, `household_size`, `number_of_dependents`, `monthly_household_obligations_expenses`, `monthly_utility_expenses`, `cost_of_treatment`, `diagnosis_severity` (**clinical ophthalmic severity**, NOT psychosocial PIE severity), and socioeconomic/clinical categoricals.
- **Not Present as Explicit Columns in the 16-Feature Model (Do NOT Auto-Add Without Verification):**
  1. `monthly_per_capita_income` *(derivable from `monthly_family_income / household_size`, but left to tree/EBM interactions unless validated in CV)*
  2. `average_severity` *(psychosocial PIE severity — distinct from clinical `diagnosis_severity`; not populated in the 415 historical tabular rows)*
  3. `average_coping` *(psychosocial PIE coping — not populated in the 415 historical tabular rows)*
  4. `total_risk_percent` *(composite of PIE severity & coping — not populated in historical rows)*
  5. `treatment_affordability_ratio` *(derivable from `cost_of_treatment / monthly_family_income`, requires safe handling of `income = 0` and CV validation before inclusion)*
