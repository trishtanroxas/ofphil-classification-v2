# SOP 3 & SOP 4 — Data Leakage Verification
- **Group Partitioning:** `StratifiedGroupKFold(n_splits=10)` grouped by `patient_group` ensures `0` patient-group overlap between training and validation folds (`104` independent development groups).
- **Holdout Isolation:** `183` holdout records are separated at the patient-group level from the `733` development records.
- **Historical Exposure Disclosure:** Because the holdout set was previously inspected during iterative V1→V2 model development, it is reported as a **historical held-out benchmark** rather than a freshly untouched clinical test set.
