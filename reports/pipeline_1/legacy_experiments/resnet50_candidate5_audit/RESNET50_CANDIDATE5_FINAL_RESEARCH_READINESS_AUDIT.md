# ResNet-50 Candidate 5 — Final Research-Readiness Audit

**Date:** 2026-11-30  
**Mode:** Strictly Read-Only Audit (no retraining, no file/checkpoint/manifest modifications)  
**Selected Checkpoint:** `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/best_model.pth`  
**Checkpoint SHA-256:** `f0c334c05338b3cefd1cc0dd295ec67de5d3a3a5b6be124a028df98d780bff9c`  
**Manifest Audited:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate5_seed505_dhash2.csv`

---

## 1. Overall Verdict

**B. CONDITIONALLY RESEARCH-READY** *(Retraining is NOT automatically required, but held-out test evaluation is currently **BLOCKED** pending resolution of 33 cross-split `dHash <= 2` pairs detected under EXIF-transposed `dHash`.)*

---

## 2. Audit Evidence Table

| Audit Area | Result | Evidence | Severity |
|---|---|---|---|
| **Checkpoint integrity** | **PASS** | `best_model.pth` (Epoch 6, `seed=505`, SHA-256 `f0c334c0...`), strict load `0` missing/unexpected keys | None |
| **Dataset integrity** | **PASS** | `824/824` readable images (`582` train / `127` val / `115` test); `lic_f_098.png` excluded; `0` missing/corrupt | None |
| **Split integrity** | **WARN** | `0` exact SHA-256 overlap, but **`33` cross-split `dHash <= 2` pairs** detected under EXIF-transposed `dHash` | **High (blocks test eval)** |
| **Data leakage** | **WARN** | `0` exact SHA-256 leakage; `33` `dHash <= 2` + `302` `dHash 3–6` cross-split pairs | **High** |
| **Dataset bias** | **DOCUMENTED** | `.png` exclusive to `government_id`/`electricity_bill`; `medical_certificate` val support = `4` | Medium (limitation) |
| **Training validity** | **PASS** | 10 epochs completed; Epoch 6 selected by best `val_macro_f1 = 0.9408` (prior to late-epoch drift) | None |
| **Validation metrics** | **PASS (EXACT MATCH)** | Independently reproduced: Acc **`98.43%`**, Macro-F1 **`94.08%`**, Weighted-F1 **`98.42%`**, CM `[[28,0,0,0,0],[0,19,0,0,0],[0,0,58,0,0],[1,0,0,3,0],[0,0,0,1,17]]` | None |
| **Test evaluation** | **BLOCKED** | Held-out test (`n=115`) intentionally NOT executed because `dhash_le2_cross_split = 33 > 0` | **High** |
| **Reproducibility** | **PASS** | Checkpoint, SHA-256, manifest, `training_history.csv`, `validation_metrics.json`, seed (`505`), and env versions verified | None |

---

## 3. Direct Answer

**Can we proceed with the existing ResNet-50 model for thesis research, or is retraining necessary?**

- **The existing Epoch 6 checkpoint (`best_model.pth`) is technically valid, reproducible, and exact-match verified on validation (`98.43%` accuracy, `94.08%` Macro-F1; only 2 errors: `med_p_016.jpg` and `water_p_017.jpg`).**
- **Retraining is NOT immediately required** — however, **before running the one-time held-out test evaluation**, inspect the `33` cross-split `dHash <= 2` pairs in `group_split_manifest_resnet50_candidate5_seed505_dhash2.csv` (likely caused by EXIF-transpose difference during hash computation).
  - If those 33 pairs are confirmed to be **synthetic same-template siblings (not identical source documents)**, document them transparently and proceed to the one-time held-out test evaluation without retraining.
  - If any of the 33 pairs are **genuine same-source document copies crossing train↔test**, then exclude/re-group those pairs and retrain on the verified zero-leakage manifest (`candidate_split_5_dhash2_seed505.csv` which has `0` cross-split `dHash <= 2` pairs).
