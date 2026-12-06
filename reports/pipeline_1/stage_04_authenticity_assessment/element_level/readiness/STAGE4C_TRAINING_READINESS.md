# Stage 4C — Element-Level Random Forest Training Readiness

| element_category | total_unique_elements | existing_valid_masks | recovered_valid_masks | total_usable_masks | verified_authentic | verified_manipulated | remaining_unverified | independent_source_groups | training_readiness_decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Signature | 1042 | 37 | 0 | 37 | 1 | 0 | 1041 | 414 | NO-GO (Insufficient verified authentic/manipulated element labels) |
| Logo | 418 | 143 | 0 | 143 | 50 | 29 | 339 | 174 | CONDITIONAL GO (Pilot/CV only; expand verified labels) |
| Ink Seal | 181 | 1 | 0 | 1 | 2 | 0 | 179 | 91 | NO-GO (Insufficient verified authentic/manipulated element labels) |
| Dry/Embossed Seal | 100 | 0 | 0 | 0 | 2 | 0 | 98 | 80 | NO-GO (Insufficient verified authentic/manipulated element labels) |
| Stamp | 143 | 0 | 0 | 0 | 2 | 1 | 140 | 70 | NO-GO (Insufficient verified authentic/manipulated element labels) |

## Leakage & Partitioning Recommendations
- **Exact Duplicates:** 0 exact duplicates (`is_exact_duplicate == False` for all 1,884 unique elements).
- **Group-Aware Splitting:** Partition strictly by `connected_component_group_id` / `normalized_base_stem` (`StratifiedGroupKFold`) so no document's elements span train and test folds.
- **Class Balancing:** Use `class_weight='balanced'` inside Random Forest (and avoid SMOTE across group boundaries) once each target category reaches >=30 independently verified authentic and >=30 verified manipulated elements.
