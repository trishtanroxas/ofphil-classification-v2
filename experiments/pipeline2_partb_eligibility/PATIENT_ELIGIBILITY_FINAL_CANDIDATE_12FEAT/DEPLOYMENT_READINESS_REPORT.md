# Deployment Readiness Report — 12-Predictor Candidate

## 1. Partition & Ground-Truth Verification Status
- **Source Dataset SHA-256:** `df1946726943c06d9bf7a8753f6b2d90a80b5f004bbc548f5edd25b2d0e95f3f` (`charity-patient.csv`, n=244).
- **Partition Audit (`PARTITION_MEMBERSHIP_VERIFICATION.csv`):** `dev_195` = 195 records (125 Eligible, 70 Ineligible); `held_out_49` = 49 records; `0` patient-group overlap.
- **Flag 1 — External Manifest Confirmation Required:** The original external file `reports/PATIENT_ELIGIBILITY_FINAL_AUDIT/artifacts/anon_cohort_244_manifest.csv` was not present on disk at freeze time; partition membership was reconstructed via deterministic patient-grouped `StratifiedGroupKFold(n_splits=5, random_state=42)`. Researcher confirmation of exact patient membership against the original archive is required before unlocking `held_out_49`.
- **Flag 2 — Institutional Ground-Truth Confirmation:** `dev_195` contains **20 `PROMISSORY` status records** currently mapped under provisional historical eligibility labels. Formal MSW confirmation of `PROMISSORY`/`MAX` label policy is required before final deployment sign-off.

## 2. Frozen Configuration & Held-Out Gate
- **Configuration Status:** **FROZEN** (`FROZEN_PREPROCESSING_AND_INFERENCE_CONFIG.json`)
- **Held-Out 49 Evaluation:** **NOT PERFORMED (LOCKED)**
- **Production Models:** **UNMODIFIED**

## 3. Readiness Verdict
> **FROZEN — READY FOR FINAL HELD-OUT (`held_out_49`) EVALUATION UPON RESEARCHER & MSW APPROVAL**

Once the researcher confirms (1) exact `dev_195`/`held_out_49` membership and (2) institutional `PROMISSORY`/`MAX` ground-truth policy, the frozen checkpoints in `checkpoints/` can be evaluated once on `held_out_49`.
