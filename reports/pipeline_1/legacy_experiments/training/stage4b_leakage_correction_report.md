# Stage 4B — Data Leakage Correction Report

**Date:** 2026-11-30  
**Final Status:** **`CLEAN_WITH_LIMITATIONS`**  
**Corrected Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4b_corrected.csv` (`seed = 42`, stratified by `document_type | authenticity_label` at the connected-component level).

---

## 1. Corrected Split Counts

| Split | Total Samples | Notes |
|---|---:|---|
| `train` | **377** | Used for training only |
| `val` | **70** (`23 AUTHENTIC`, `47 SYNTHETIC_MANIPULATED`) | Used for validation & model selection |
| `test` (held-out) | **77** | Strictly untouched |
| **Total** | **524** | `354` independent connected components |

## 2. Post-Correction Leakage Verification

| Split Pair | Exact `SHA-256` Overlap | Perceptual `dHash (<= 4)` Overlap | Connected-Component Overlap |
|---|---:|---:|---:|
| `train` vs `val` | **0** | **0** | **0** |
| `train` vs `test` | **0** | **0** | **0** |
| `val` vs `test` | **0** | **0** | **0** |

## 3. Configuration Update

- Updated `experiments/configs/pipeline_1_document_processing/stage4b_efficientnetv2s_documents.yaml` to reference `group_split_manifest_stage4b_corrected.csv`. Original manifest and datasets were preserved untouched.
""",Overwrite:true,Path: