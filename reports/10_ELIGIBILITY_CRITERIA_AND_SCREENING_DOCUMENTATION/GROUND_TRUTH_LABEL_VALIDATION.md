# Ground-Truth Label Validation & Audit Summary

- **Final Cohort:** `244` authentic records (`243` unique patients grouped by hashed `surname + first_name + birthday`).
- **Label Counts:** `159` `ELIGIBLE` (disbursement > 0 PHP without disapproval remarks) and `85` `INELIGIBLE` (explicit MSW disapproval remarks).
- **Leakage Verification:** `0` patient overlap and `0` identical-profile overlap across all 10 `StratifiedGroupKFold` folds; label permutation collapsed to `0.50–0.53` ROC-AUC.
- **Disclosed Limitations:** Spectrum/selection bias from excluding `190` ambiguous records, MSW rule circularity, and pending formal written MSW sign-off & Statistician Consultation Certificate.
