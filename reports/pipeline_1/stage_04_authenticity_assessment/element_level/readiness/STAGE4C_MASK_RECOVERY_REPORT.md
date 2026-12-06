# Stage 4C — Annotation and Mask Recovery Report

## Root Cause of Prior `recovered = 0`
`text_detection_annotations.csv` stores coordinates as `bbox_x`, `bbox_y`, `bbox_width`, `bbox_height`, and `polygon_points` (JSON vertices), not `x_min/y_min/x_max/y_max`. Resolving these columns plus stem-based raw image lookup recovered **1285** valid segmentation masks without overwriting any original files.

## Recovery Totals (`n = 1884` Unique Elements)
- **Existing Valid Masks on Disk:** `181`
- **Newly Recovered Valid Masks (`data/processed/stage4c_element_level/recovered_masks/`):** `1285` (`183` from polygons, `1102` from bounding boxes)
- **Total Usable Masks Now Available:** `1466` (77.8%)
- **Missing (No Annotation Entry):** `309`
- **Missing (Source Image Not Found):** `109`
- **Invalid/Corrupt:** `0`

## Dual-Valid Count (Valid Mask AND Verified Element-Level Authenticity Label)
- **Total Dual-Valid Elements:** `87` out of `87` verified elements
- **Logo Pilot Feasibility:** **FEASIBLE (CONDITIONAL GO)** — Logo has `50` dual-valid authentic and `29` dual-valid manipulated samples across `174` independent source groups, supporting a leakage-controlled `StratifiedGroupKFold` pilot.

## Updated Per-Category Distribution
| element_category | total_unique | existing_valid_masks | recovered_valid_masks | total_usable_masks | verified_authentic | verified_manipulated | both_valid_mask_and_verified_label | both_authentic | both_manipulated | remaining_unverified | independent_source_groups | training_readiness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Signature | 1042 | 37 | 822 | 859 | 1 | 0 | 1 | 1 | 0 | 1041 | 414 | NO-GO (Masks recovered, but element-level authenticity labels still insufficient) |
| Logo | 418 | 143 | 83 | 226 | 50 | 29 | 79 | 50 | 29 | 339 | 174 | CONDITIONAL GO (Leakage-controlled Logo Pilot feasible; expand labels for full prod) |
| Ink Seal | 181 | 1 | 159 | 160 | 2 | 0 | 2 | 2 | 0 | 179 | 91 | NO-GO (Masks recovered, but element-level authenticity labels still insufficient) |
| Dry/Embossed Seal | 100 | 0 | 85 | 85 | 2 | 0 | 2 | 2 | 0 | 98 | 80 | NO-GO (Masks recovered, but element-level authenticity labels still insufficient) |
| Stamp | 143 | 0 | 136 | 136 | 2 | 1 | 3 | 2 | 1 | 140 | 70 | NO-GO (Masks recovered, but element-level authenticity labels still insufficient) |
