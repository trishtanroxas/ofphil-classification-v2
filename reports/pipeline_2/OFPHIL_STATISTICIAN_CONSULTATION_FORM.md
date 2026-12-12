# OFPHIL Pipeline 2 — Statistician Consultation & Methodology Review Form

**Project:** OFPHIL Automated Document Screening & Patient Eligibility Classification System  
**Scope:** Statistical review of Pipeline 2 Part B (Patient Eligibility Classification: CatBoost, Explainable Boosting Machine, and Equal Soft-Voting Ensemble).  
**Status:** **PENDING STATISTICIAN CONSULTATION & SIGN-OFF**

---

## 1. Dataset & Sample Size Adequacy
- **Total Authentic Institutional Records Retained:** `503` *(subject to authorization scope verification; not arbitrarily reduced)*.
- **Excluded Unadjudicated (`PENDING`):** `88` records.
- **Labeled Analytic Cohort:** `415` records across `389` unique patients (`228` Eligible [`54.9%`] / `187` Ineligible [`45.1%`]).
- **Locked Partitioning:** `332` Development (`183` Eligible / `149` Ineligible) + `83` Locked Test (`45` Eligible / `38` Ineligible), grouped strictly by `patient_group_id` (`0` patient overlap).
- **Statistician Review:** `[ ] Adequate with documented limitations` `[ ] Requires revision`  
  *Comments:* _______________________________________________________________________

## 2. Feature Selection & Leakage Prevention (`31 → 27 → 23 → 16`)
- Excluded `44` raw columns (PII, admin metadata, post-decision outcomes/narratives, collinear billing amounts, high-cardinality free text).
- Removed `4` demographic attributes (`age`, `sex`, `marital_status`, `educational_attainment`) from model predictors and retained `age`/`sex` exclusively in `eligibility_fairness_subgroups.csv` for subgroup fairness auditing.
- Removed `7` documentary-presence flags in the `16`-feature core model so missing/unverified documents do not automatically classify a patient as financially ineligible.
- **Statistician Review:** `[ ] Approved` `[ ] Requires revision`  
  *Comments:* _______________________________________________________________________

## 3. Target-Variable Validity
- Binary target (`1 = Eligible`, `0 = Ineligible`) derived from historical MSW adjudication.
- **Key Statistical Caveat:** Historical `status` includes `PROMISSORY` (payment arrangement) and `MAX` (assistance cap); target validity depends on written MSW confirmation via `OFPHIL_MSW_ELIGIBILITY_CRITERIA_VALIDATION_FORM.md`.
- **Statistician Review:** `[ ] Approved pending MSW confirmation` `[ ] Requires revision`  
  *Comments:* _______________________________________________________________________

## 4. Patient-Level Grouping & 10-Fold StratifiedGroupKFold
- `StratifiedGroupKFold(n_splits=10)` grouped by `patient_group_id` ensures repeat encounters of the same patient never split across training and validation folds.
- Imputation (numeric median, categorical `'MISSING'`) and any resampling (e.g., SMOTENC if enabled) are fitted **strictly inside each training fold** to prevent data leakage.
- **Statistician Review:** `[ ] Approved` `[ ] Requires revision`  
  *Comments:* _______________________________________________________________________

## 5. Evaluation Metrics, Fairness & Statistical Limitations
- **Primary Metrics:** Balanced Accuracy, Macro F1, Sensitivity (Recall for Eligible), Specificity, ROC-AUC, PR-AUC, Brier Score, and **False Negative Rate** (critical to minimize wrongful denial of genuinely indigent patients).
- **Subgroup Fairness:** Audited across `age`, `sex`, `disability_status`, and `sectoral_membership`.
- **Documented Limitations:** Single-institution retrospective cohort (`n = 415`), moderate sample size (`n = 83` locked test), and potential historical label heterogeneity (`PROMISSORY`/`MAX`).
- **Statistician Review:** `[ ] Approved` `[ ] Requires revision`  
  *Comments:* _______________________________________________________________________

---

## 6. Statistician Sign-Off

- **Statistician Name & Credentials:** ________________________________________________
- **Affiliation / Institution:** ______________________________________________________
- **Signature & Date:** _____________________________________________________________
