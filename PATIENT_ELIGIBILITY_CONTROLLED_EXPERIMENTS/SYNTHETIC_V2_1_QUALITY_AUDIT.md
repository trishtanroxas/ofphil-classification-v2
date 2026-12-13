# Synthetic V2.1 Quality Audit

## 1. Phase 1 Independent Audit Corrections Verified
All 12 Phase 1 audit findings from V2 were resolved in `PATIENT_ELIGIBILITY_SYNTHETIC_V2_1/`:
1. **Rationale–Profile Consistency:** `0 / 244` treatment/rationale mismatches (`ELIGIBILITY_RATIONALE_CONSISTENCY_AUDIT.csv`). Every rationale is dynamically generated from the record's exact attributes (`type_of_treatment_surgery`, `cost_of_treatment`, `monthly_family_income`, `monthly_household_obligations_expenses`).
2. **B2 Ineligible Obligation Deficit:** Any Incapacitated B2 record where `monthly_household_obligations_expenses >= monthly_family_income` is explicitly referred to `PENDING_MSW_VALIDATION` rather than labeled provisional Ineligible with a contradictory "manageable obligations" note.
3. **Zero Institutional ID Leaks:** `0` references to actual institutional identifiers (`MSW_FA_*`) in shareable synthetic rationale files.
4. **Ground-Truth Tiering:** Explicitly distinguishes `MSW_VALIDATED` (0 currently), `HISTORICAL_PRECEDENT_PROVISIONAL`, `RULE_BASED_PROVISIONAL`, and `PENDING_MSW_VALIDATION`.
5. **Blinded MSW Assessment Sheets:** Full-cohort (`BLINDED_MSW_ASSESSMENT_SHEET_FULL_244.csv`) and dev-only (`BLINDED_MSW_ASSESSMENT_SHEET_DEV_195.csv`) sheets expose zero proposed eligibility labels.
6. **Label-Independent Empirical Sampling:** Employment status, obligations, and utilities are sampled from empirical conditional distributions given financial tier/household profile—no label-dependent employment sampling and no artificial obligation floors.
7. **Financial Coherence:** `FINANCIAL_COHERENCE_AUDIT.csv` reports both net balance interpretations (`income - obligations` assuming utilities included, and `income - obligations - utilities` if separate) to prevent double-counting.
8. **Randomized Record Ordering:** Spearman ρ between row index and eligibility is `0.1186` (zero eligibility-ordered blocks).
9. **Mixed-Type Privacy & Duplicate Audit:** `0` exact duplicates and `0` mixed-type Gower near-duplicates (`< 0.20`) across both full (`n=244`) and dev-only (`n=195`) variants (`DUPLICATE_AND_PRIVACY_AUDIT_MIXED_TYPE.csv`).
10. **Strict `dev_195` Isolation:** Development-only V2.1 (`n=195`) is fitted strictly on `dev_195` with zero statistics or precedents from `held_out_49`.
11. **Feature Matrix Schemas:** `FEATURE_MATRIX_16.json` and `FEATURE_MATRIX_12.json` exclude `synthetic_patient_id`, `monthly_per_capita_income`, `financial_classification`, `ground_truth_status`, and `assessment_rationale`.
