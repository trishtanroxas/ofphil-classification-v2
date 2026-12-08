# Pipeline 1 — Data Leakage Audit

- **Exact SHA-256 Duplicates Detected & Excluded from Training Manifests**: `33` (raw files preserved)
- **Stage 1 Cross-Split Source-Group Overlap**: `{'train_val': 0, 'train_test': 0, 'val_test': 0}` (zero overlap)
- **Historical Exposure Disclosure**: Newly added authentic `medical_certificate` (+46), `electricity_bill` (+25), `water_bill` (+20), and `fake/medical_certificate` (+29) expand the corpus, but previously existing images were exposed during Candidates 5–8 development and are not claimed as genuinely untouched.
