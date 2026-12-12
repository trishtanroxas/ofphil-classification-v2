# OFPHIL Pipeline 2 Part B — Patient Eligibility Model Readiness Report

**Date:** 2026-12-12  
**Verdict:** **`TECHNICALLY READY / GOVERNANCE CONDITIONAL`** *(Pending Written MSW Rubric & Label Confirmation + Statistician Sign-Off)*

---

## 1. Verified Dataset & Split Integrity
- **Retained Authentic Institutional Records:** `503` *(not arbitrarily reduced to `234`; retained subject to LOA authorization scope verification)*.
- **Labeled Cohort:** `415` (`228` Eligible [`54.9%`] / `187` Ineligible [`45.1%`]) across `389` unique patients (`0` patient leakage across splits).
- **Excluded Unadjudicated:** `88` `PENDING` records (`exclusion_manifest_eligibility.csv`).
- **Locked Partitions:** `332` Dev (`10`-fold `StratifiedGroupKFold` grouped by `patient_group_id`) + `83` Locked Test (`45` Eligible / `38` Ineligible).

## 2. Documentary Evidence & Consent Scope
- **Researcher-Reported Available (Pending Content & Authorization Verification):** Letter of Agreement (LOA), Letter of Intent (LOI), Data Validation document, `63` directly collected patient consent forms, and `503` historical institutional beneficiary records.
- **Explicit Consent Caveat:** The `63` directly collected consent forms do **not** cover all `503` historical institutional records; retrospective use of the remaining anonymized records must be verified under the LOA and Data Privacy Act of 2012.

## 3. Model, Rubric Separation & Pre-Decision Audit
- **Strict Separation:** Rule-based financial/psychosocial classification (`classification_service.py`) is kept **strictly separate** from the `16`-feature CatBoost + EBM Soft-Voting Ensemble (`configs/pipeline2_consolidated_eligibility_assessment.yaml`). Historical `415` records lack populated PIE severity/coping/risk scores and are **never fabricated**.
- **Pre-Decision Timing Audit (`16` Predictors):** `sectoral_membership` is confirmed pre-decision (intake ID); `assistance_type` requires MSW confirmation that historical entries reflect *requested* (pre-decision) rather than *approved* (post-decision) assistance.
- **Leakage & Fairness Safeguards:** `44` post-decision/PII/collinear columns excluded; `age` and `sex` kept exclusively in `eligibility_fairness_subgroups.csv`; `7` documentary-presence flags excluded in `part_b_eligibility_16feat` so incomplete documents trigger a workflow hold rather than financial denial; imputation/resampling restricted strictly to training folds.
- **Explainability:** EBM global & local additive feature contributions + CatBoost feature importances surfaced to MSW caseworkers; **human-in-the-loop MSW adjudication remains mandatory** (no automated denial).

## 4. Remaining Actions Before Final Production / Defense Lock
1. Obtain signed `OFPHIL_MSW_ELIGIBILITY_CRITERIA_VALIDATION_FORM.md` confirming `INDIGENT/B1/B2/CAPACITATED` thresholds and `PROMISSORY/MAX` label mappings.
2. Obtain signed `OFPHIL_STATISTICIAN_CONSULTATION_FORM.md` validating sample size (`n=415`), 10-fold StratifiedGroupKFold, `16`-feat selection, and False Negative Rate / subgroup fairness protocol.
3. Attach verified LOA, LOI, Data Validation document, and consent-scope documentation to the thesis appendix.
