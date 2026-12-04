# Pipeline 1 — Evidence Aggregation Controlled Test Report

**Date:** 2026-11-30  
**Test Suite:** `tests/test_pipeline1_phase4_integration.py` + `tests/test_pipeline1_final_architecture.py`  
**Result:** **`26 passed` in `11.20s`** (synthetic software-logic scenarios only; not claiming real-world counterfeit detection).

| # | Controlled Scenario | Expected Outcome | Result |
|---:|---|---|---|
| 1 | Visually consistent but unconfirmed document | `EXTERNAL_VERIFICATION_UNAVAILABLE` | **PASSED** |
| 2 | Verified issuer record (`ISSUANCE_CONFIRMED`) | `CONSISTENT` (separate external & human fields) | **PASSED** |
| 3 | Structural mismatch (missing required elements) | `FLAGGED_FOR_REVIEW` | **PASSED** |
| 4 | Legitimate unseen template variation | `CONSISTENT` (not flagged as counterfeit) | **PASSED** |
| 5 | Missing signature on medical certificate | `STRUCTURAL_MISMATCH` (`SIGNATURE` cited) | **PASSED** |
| 6 | Unavailable reference data (`unknown_custom_form`) | `NOT_APPLICABLE` → `INCONCLUSIVE` (`risk=None`) | **PASSED** |
| 7 | Conflicting forensic vs. external evidence | `FLAGGED_FOR_REVIEW` (conflict surfaced) | **PASSED** |
| 8 | Invalid PRC license identifier (`ABC-99`) | `STRUCTURAL_MISMATCH` + `INCOMPLETE_INFORMATION` | **PASSED** |
| 9 | Unauthorized role (`public_guest`) | `UnauthorizedVerificationError` raised | **PASSED** |
