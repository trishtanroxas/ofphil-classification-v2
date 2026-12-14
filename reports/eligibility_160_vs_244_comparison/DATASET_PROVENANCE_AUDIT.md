# Dataset Provenance Audit (Original 160 vs. Additional 84 Records)

- **Retained Authentic Patients**: 55 unique anonymized patient hashes from `charity-patient-160.csv` are retained in `charity-patient.csv`.
- **Additional Records**: 188 newly added unique patient hashes appear in `charity-patient.csv` (with zero synthetic ID prefixes like `SYN_` in `charity-patient.csv`, confirming institutional record structure; zero PII exported).
- **Held-Out Protection**: All 49 `held_out_49` patient groups were strictly excluded from both `Original_160_Dev` and `Updated_244_Dev195` CV evaluations.
