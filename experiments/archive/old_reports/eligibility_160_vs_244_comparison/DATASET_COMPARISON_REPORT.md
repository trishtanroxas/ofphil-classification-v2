# Dataset Comparison Report: `charity-patient-160.csv` vs. `charity-patient.csv` (244)

- **Original 160 (`charity-patient-160.csv`)**: 160 rows, 71 columns, 129 unique anonymized patients, 150 labeled rows (135 non-held-out dev rows).
- **Updated 244 (`charity-patient.csv`)**: 244 rows, 72 columns, 243 unique anonymized patients, 195 `dev_195` rows + 49 untouched `held_out_49` rows.
- **Anonymized Patient Overlap**: **55** retained in both, **74** only in 160, **188** newly added in 244.
- **Class Distribution (Labeled Dev)**:
  - `Original_160_Dev` (`n=135`): Eligible = `92`, Ineligible = `43`
  - `Updated_244_Dev195` (`n=195`): Eligible = `125`, Ineligible = `70`
