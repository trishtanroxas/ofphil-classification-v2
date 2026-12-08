# Stage 4C Element-Level Random Forest — Dataset Preparation & Training Readiness (V2)

- **Total Mask PNGs Extracted:** `1266` (`1187` unique after removing `79` exact SHA-256 duplicates)
- **Distinct Document Prefixes Audited:** `6` (`elec, ind, med, photo, umid, water`)
- **Extracted Feature File:** `data/processed/stage4c_element_level/stage4c_extracted_element_features.csv`

## Per-Category Readiness Summary
| element_category | unique_valid_masks | verified_authentic | verified_manipulated | unverified_elements | independent_source_groups | training_readiness |
| --- | --- | --- | --- | --- | --- | --- |
| signature | 373 | 273 | 41 | 59 | 172 | GO |
| logo | 530 | 335 | 85 | 110 | 366 | GO |
| seal | 61 | 61 | 0 | 0 | 56 | NO-GO (Insufficient verified element-level labels) |
| dry_seal | 0 | 0 | 0 | 0 | 0 | NO-GO (Insufficient verified element-level labels) |
| stamp | 223 | 134 | 44 | 45 | 177 | GO |

## Strict Label Discipline
Document-level filename provenance (`_a_`, `_f_`, `_p_`, `_s_`) is recorded strictly as `weak_doc_provenance` and is **never** treated as verified element-level ground truth.
