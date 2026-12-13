# Master Synthetic Patient Dataset V2 Report — Statistical Realism Correction

## 1. Executive Summary
Synthetic Patient Dataset V2 (`PATIENT_ELIGIBILITY_SYNTHETIC_V2/`) corrects the statistical realism and diversity limitations identified in V1 while preserving `PATIENT_ELIGIBILITY_SYNTHETIC_V1/` and all authentic records (`charity-patient.csv`) completely unmodified.

Two distinct synthetic variants were generated:
1. **Full-Cohort Reference Variant (`charity_patient_synthetic_244_v2.csv`, n=244, seed `20260420`):** Conditioned on all 244 authentic records for descriptive comparison and controlled stress testing.
2. **Development-Only Variant (`charity_patient_synthetic_dev195_v2.csv`, n=195, seed `20260421`):** Generated exclusively from the 195 authentic `dev_195` records defined in `anon_cohort_244_manifest.csv`, ensuring zero leakage from the 49 held-out records (`held_out_49`). For future cross-validation augmentation experiments, synthetic samples must be regenerated separately inside each training fold.

## 2. Root-Cause Correction of Financial Feature Relationships
In V1, `monthly_utility_expenses` was generated via a deterministic linear income formula with narrow Gaussian noise (`std = 420`), which inflated `r(income, utilities)` to `0.9344` (vs. actual `0.3835`) and `r(obligations, utilities)` to `0.7402` (vs. actual `0.1262`).

In V2, `SYNTHETIC_V2_GENERATION_SCRIPT.py` replaces deterministic expense formulas with **empirical log-linear conditional sampling paired with empirical residual pools** fitted directly to the reference dataset. This reduced mean Pearson correlation error across all 15 numerical pairs by **63.0%** (`0.1878` → `0.0695`) and mean Spearman error by **50.4%** (`0.1864` → `0.0925`):

| Feature Pair | Actual Pearson r | V1 Pearson r | V2 Pearson r | Actual Spearman ρ | V2 Spearman ρ |
|---|---:|---:|---:|---:|---:|
| `monthly_family_income` ↔ `monthly_utility_expenses` | 0.3835 | 0.9344 | **0.3392** | 0.5879 | **0.4090** |
| `monthly_household_obligations_expenses` ↔ `monthly_utility_expenses` | 0.1262 | 0.7402 | **0.1015** | 0.2211 | **0.1494** |
| `household_size` ↔ `monthly_utility_expenses` | -0.0710 | 0.2294 | **-0.0875** | -0.0705 | **-0.0950** |
| `household_size` ↔ `number_of_dependents` | 0.8836 | 0.9466 | **0.8998** | 0.8870 | **0.8679** |
| `monthly_family_income` ↔ `monthly_household_obligations_expenses` | 0.5827 | 0.7606 | **0.5313** | 0.6803 | **0.5361** |

Full Pearson and Spearman comparisons are saved in `FEATURE_CORRELATION_AUDIT.csv`, and effect sizes (KS, Wasserstein, Cohen's d, Cliff's delta, TVD) are saved in `SYNTHETIC_V1_V2_COMPARISON.csv`.

## 3. Diversity & Privacy Correction (`DUPLICATE_AND_PRIVACY_AUDIT.csv`)
V1 contained 3 near-duplicate records (`SYN_PAT_025`, `SYN_PAT_048`, `SYN_PAT_060`) with standardized Euclidean distance < 0.25 to an authentic record. V2 enforces a rejection-sampling diversity floor (`min_dist_to_reference >= 0.30`, `min_dist_within_synthetic >= 0.25`):
- **Full-Cohort V2 (n=244):** `0` exact duplicates, `0` near-duplicates (< 0.25).
- **Dev-Only V2 (n=195):** `0` exact duplicates, `0` near-duplicates (< 0.25).
- **PII:** `0` PII fields reproduced.

## 4. Exploratory Shortcut Analysis (`SYNTHETIC_SHORTCUT_ANALYSIS.csv`)
| Feature | Metric | Actual (n=244) | V1 (Labeled 228) | V2 (Labeled 228) |
|---|---|---:|---:|---:|
| `monthly_family_income` | Univariate ROC-AUC | 0.9745 | 0.8626 | 0.8401 |
| `monthly_per_capita_income` | Univariate ROC-AUC | 0.9941 | 0.9879 | 0.9881 |
| `monthly_utility_expenses` | Univariate ROC-AUC | 0.9210 | 0.8133 | **0.7144** |
| `employment_status` | Cramér's V | 0.7190 | 0.6042 | 0.5475 |
| `any_missing_indicator` | Cramér's V | 0.1255 | 0.0300 | **0.1391** |

Decoupling utility expenses from a deterministic income formula reduced the artificial utility shortcut from `0.8133` (V1) to `0.7144` (V2), while preserving realistic missing-value association (`0.1391` vs. actual `0.1255`).

## 5. Pending MSW Validation Scenarios (`MSW_SCENARIO_VALIDATION_SHEET.csv`)
The proposed 149 Eligible / 95 Ineligible distribution is retained strictly as a scenario design reference. All **16 unsupported stress-test cases** remain held as `PENDING_MSW_VALIDATION` (147 Eligible, 81 Ineligible, 16 Pending):
- **6 Indigent-Ineligible scenarios:** No confirmed non-promissory Indigent denial precedent in authentic data.
- **8 Incapacitated B1-Ineligible scenarios:** 0 observed Ineligible B1 cases in authentic data.
- **2 Financially Capacitated-Eligible scenarios:** Only 1 authentic precedent (`MSW_FA_0226-04`) exists; formal override policy memo is pending.

Individualized anonymized profiles with financial ratios and blank MSW sign-off columns are provided in `MSW_SCENARIO_VALIDATION_SHEET.csv`.

## 6. Final Dataset Readiness Verdict

> **VERDICT: CONDITIONAL — REQUIRES VALIDATION**

- **Statistical & Privacy Readiness:** **PASS** — V2 resolves the V1 utility–income collinearity (`0.9344` → `0.3392`), eliminates all near-duplicates (`0` across both variants), and provides a leak-free `dev_195`-only variant.
- **Governance Condition:** The 16 `PENDING_MSW_VALIDATION` cases in `MSW_SCENARIO_VALIDATION_SHEET.csv` must remain excluded from supervised training until formal MSW sign-off is recorded, and CV augmentation must regenerate synthetic samples inside each training fold.
