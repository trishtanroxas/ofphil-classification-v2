# OFPHIL Patient Eligibility — Thesis Panel Compliance Matrix

**Date:** 2026-12-12  
**Scope:** Evidence-based compliance verdict (`PASS`, `PARTIAL`, or `FAIL`) for every panel recommendation.

---

| # | Panel Recommendation | Verdict | Supporting Evidence & Remaining Gap |
|---|---|---|---|
| 1 | **How is a patient determined eligible for a charity case?** | **`PARTIAL`** | End-to-end 10-stage screening workflow (Intake → Pipeline 1 Doc Screening → Interview → Pipeline 2 ML Decision Support → MSW Final Decision) is documented and implemented; formal signed OFPHIL MSW written rubric is still pending institutional confirmation. |
| 2 | **What are the bases of eligibility?** | **`PARTIAL`** | Four core pre-decision criteria (Financial Capacity, Treatment Cost vs. Ability to Pay, Clinical Urgency, Socioeconomic Vulnerability) are traced directly to `charity-patient.csv` intake fields; exact institutional policy thresholds and `PROMISSORY`/`MAX` label definitions require written MSW confirmation. |
| 3 | **Include patient eligibility criteria** | **`PARTIAL`** | All criteria are mapped to exact dataset features in `PATIENT_ELIGIBILITY_BASIS_AND_CRITERIA.md`; official OFPHIL institutional sign-off document is pending. |
| 4 | **Consult a statistician** | **`FAIL`** *(Pending External Sign-off)* | StratifiedGroupKFold (10-fold, patient-grouped `389` unique patients), leakage prevention, and feature selection are implemented, but formal **statistician consultation certificate / sign-off** is not yet in the repository. |
| 5 | **Provide the matrix of the 31 features** | **`PASS`** | Complete 31-feature reconciliation matrix (`31 → 27 → 23 → 16` features) with definitions, leakage risk, fairness notes, and inclusion/exclusion rationale is provided in `PATIENT_ELIGIBILITY_COMPLETE_FEATURE_MATRIX.csv`. |
| 6 | **Address the missing patient screening process** | **`PASS`** | Complete 10-stage patient screening process (including missing-evidence handling without automatic financial rejection and human-in-the-loop MSW final adjudication) is documented in `PATIENT_ELIGIBILITY_SCREENING_PROCESS.md`. |
| 7 | **Provide documentary evidence** | **`PARTIAL`** | Pipeline 1 documentary verification (Upload + Live Scan, 5 categories, SHA-256 + AES-256-GCM + audit trail) is implemented; official signed OFPHIL MSW policy documents and statistician letter remain to be attached to the thesis appendix. |
| 8 | **Ensure the system can classify patient eligibility** | **`PASS`** *(Technical)* / **`PARTIAL`** *(Governance)* | CatBoost + EBM soft-voting ensemble with patient-level grouping (`389` unique patients, `332` dev / `83` locked test), EBM explainability, and zero post-decision leakage is implemented; final model re-verification on `16`-feat vs `23`-feat awaits MSW confirmation of `PROMISSORY`/`MAX` label policy. |
