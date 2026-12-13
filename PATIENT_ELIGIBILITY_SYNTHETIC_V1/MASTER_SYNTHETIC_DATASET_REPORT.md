# Master Synthetic Dataset Report — V1 (Revised)

## 1. Overview & Governance Compliance
This master report consolidates the generation, statistical validation, privacy auditing, and readiness assessment of `charity_patient_synthetic_244_v1.csv` (244 synthetic patient records, `SYN_PAT_001`–`SYN_PAT_244`, seed `20260413`).

All strict restrictions were upheld:
- Original 244 actual records (`data/raw/tabular/samples/charity-patient.csv`): **Unmodified**
- Existing production models & prior experimental results: **Unmodified**
- Existing 195-development / 49-held-out partition: **Preserved**
- SMOTE / SMOTENC & ML model training (CatBoost, EBM, Equal Soft-Voting): **Not performed**

## 2. Final Dataset Readiness Assessment

| Assessment Dimension | Finding |
|---|---|
| **Total Generated Records** | 244 (`SYN_PAT_001` to `SYN_PAT_244`) |
| **Confirmed Eligible / Ineligible** | 147 Eligible (60.25%), 81 Ineligible (33.20%) — 228 labeled records |
| **Pending MSW Validation** | 16 records (6.56%): 6 Indigent-Ineligible, 8 B1-Ineligible, 2 Capacitated-Eligible |
| **Financial Classification Distribution** | Indigent: 118 (48.4%), B1: 30 (12.3%), B2: 30 (12.3%), Capacitated: 66 (27.0%) |
| **Statistical Similarity to Actual** | Strong alignment on household size (KS p=0.13), dependents (p=0.45), income (p=0.52), and all 10 categoricals (TVD 0.03–0.12). Intentional MPCI shift for B1/B2 stress testing. Unintended tightening of utility–income correlation (r=0.93 vs 0.38) flagged. |
| **Numerical & Categorical Validity** | 100% pass on non-negativity, dependent bounds, MPCI bracket math, and cross-feature socioeconomic/clinical coherence. |
| **Duplicate & Privacy Risks** | 0 PII fields; 0 exact duplicates vs. actual; 3 near-duplicates (dist < 0.25); mean nearest actual distance = 0.8937. |
| **Eligibility Rationale Validity** | 100% of records carry documented rationales in `SYNTHETIC_ELIGIBILITY_RATIONALE.csv`; unverified stress-test scenarios strictly held as `PENDING_MSW_VALIDATION`. |
| **Potential Data Leakage** | Rationales separated from predictors; 3 predictors flagged for intake-timestamp verification; must regenerate from 195-dev partition only before any evaluation against the 49-record actual holdout. |
| **Remaining Limitations** | 16 pending MSW cases, utility–income collinearity tightening, and full-244 reference conditioning (see `RESEARCH_LIMITATIONS.md`). |

## 3. Final Readiness Verdict

> **VERDICT: CONDITIONAL — REQUIRES VALIDATION**

**Conditions before supervised model training or evaluation against actual records:**
1. Obtain MSW sign-off on the 16 `PENDING_MSW_VALIDATION` records in `MSW_VALIDATION_REQUIRED.csv` (or keep them strictly excluded, training only on the 228 confirmed records).
2. If synthetic records will be used in training evaluated against the 49-record actual held-out set, regenerate them strictly from the 195-record development partition (or inner CV folds).
3. Optionally relax utility–income correlation noise in V2 if collinearity sensitivity is observed.

## 4. Complete Deliverables Inventory (`PATIENT_ELIGIBILITY_SYNTHETIC_V1/`)
1. `charity_patient_synthetic_244_v1.csv`
2. `SYNTHETIC_GENERATION_SCRIPT.py`
3. `SYNTHETIC_DATASET_GENERATION_REPORT.md`
4. `SYNTHETIC_DATASET_QUALITY_AUDIT.md`
5. `AUTHENTIC_VS_SYNTHETIC_COMPARISON.csv`
6. `FINANCIAL_CATEGORY_DISTRIBUTION.csv`
7. `SYNTHETIC_ELIGIBILITY_RATIONALE.csv`
8. `NUMERICAL_FEATURE_STATISTICS.csv`
9. `CATEGORICAL_FEATURE_STATISTICS.csv`
10. `DUPLICATE_AND_SIMILARITY_AUDIT.csv`
11. `FEATURE_CORRELATION_COMPARISON.csv`
12. `MSW_VALIDATION_REQUIRED.csv`
13. `SYNTHETIC_GENERATION_METADATA.json`
14. `RESEARCH_LIMITATIONS.md`
15. `MASTER_SYNTHETIC_DATASET_REPORT.md`
16. `figures/` — 12 publication-quality 300 DPI PNG visualizations (`01_*.png` through `12_*.png`)
