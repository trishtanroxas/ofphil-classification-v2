# SOP 1 — Source Verification and Provenance

## Authoritative Datasets & SHA-256 Hashes
- `data/processed/tabular/ofphil_authentic_patients.csv` (`n = 119`)
  - SHA-256: `f17b5d7e72c2e4d7f19ada3cc9ad8e03494abd457a78145ac5577a4b8d10ef13`
- `data/processed/tabular/ofphil_unified_cleaned.csv` (`n = 916`)
  - SHA-256: `a4d1b22b4bf36f14b774377add6e395fdd9356304b7ff107ba93c2fe553af500`
- `data/processed/pipeline_2_interview_llm/ofphil_interview_pii_masked.csv` (`n = 110`)
  - SHA-256: `13f19718bd93917500cb9188ca2eb6949889af5eb6d61219a4f1a11fe1c63236`

## Discrepancies from Previous Reports
- **None in core counts:** Recomputed values match the previously reported 119 unique authentic patients, 133 authentic encounters, 783 synthetic records, 916 unified records, 459 Eligible, 457 Ineligible, and 23 selected predictors.
- **Note on `selected_features.json`:** `data/processed/features/selected_features.json` reflects an earlier 49-feature pre-ablation manifest; the finalized 23-predictor eligibility schema is verified directly against `ofphil_unified_cleaned.csv` and `reports/chapter_4/SOP1_FINAL_FEATURE_SCHEMA_AND_TABLES.md`.

## Unresolved Limitations
- `assistance_type` requires institutional confirmation that every historical value was recorded prior to final eligibility determination.
- Pre- vs. post-interview linkage across all 119 authentic patients is limited to the de-identified interview subset (`n = 110`).
