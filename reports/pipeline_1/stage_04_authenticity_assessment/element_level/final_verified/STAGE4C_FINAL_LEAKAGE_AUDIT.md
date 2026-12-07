# Stage 4C — Final Leakage Audit

- **Exact SHA-256 Duplicates Removed:** `79`
- **Near-Duplicate dHash64 Collisions Flagged:** `28` (flagged via `is_near_dup_dhash` for group-aware exclusion)
- **Metadata Leakage Prevention:** `STAGE4C_FINAL_FEATURE_MATRIX.csv` contains **only** the 12 numeric morphological/stroke/texture features (`width, height, aspect_ratio, fg_pixels, fg_ratio, connected_components, perimeter, solidity, stroke_width_mean, stroke_width_std, edge_density, hu_moment_0_log`) plus `element_category`, `source_group`, and `target`. Filename prefixes (`doc_prefix`), codes (`doc_code`), file paths, and verification metadata are strictly excluded from predictive features.
- **Group-Aware Splitting Requirement:** All Random Forest cross-validation and held-out splits must group strictly by `source_group` (`StratifiedGroupKFold`).
