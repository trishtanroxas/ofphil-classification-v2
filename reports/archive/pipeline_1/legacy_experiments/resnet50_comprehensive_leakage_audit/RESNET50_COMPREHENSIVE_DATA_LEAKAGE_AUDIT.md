# ResNet-50 Comprehensive Data Leakage Audit Report

**Audit Date:** 2026-12-01  
**Audit Mode:** Strictly Read-Only, CPU-Only (`CUDA_VISIBLE_DEVICES=""`)  
**Final Verdict:** **FAIL** — Confirmed cross-split near-duplicate leakage, 100% stale manifest file paths (`supporting_docu` -> `physical`), missing Candidate 6 YAML configuration, and severe checkpoint contamination (83.8% of Candidate 6 evaluation images exposed during Candidate 5 training/validation).

---

## 1. Executive Summary & Comparison Table

| Audit Criterion | Candidate 5 (`seed=505`) | Candidate 6 (`seed=606`) |
|---|---|---|
| Total images | 824 | 824 |
| Training images | 582 | 577 |
| Validation images | 127 | 124 |
| Testing images | 115 | 123 |
| Exact cross-split duplicates (SHA-256) | 0 | 0 |
| Near-duplicate pairs (EXIF dHash ≤ 2) | 0 (2 rot/flip ≤ 2; 80 pHash ≤ 4) | 15 (0 rot/flip; 62 pHash ≤ 4) |
| Suspected near-duplicate pairs (EXIF dHash 3–6) | 199 | 177 |
| Confirmed source-document leakage | 2 rot/flip pairs / 3 unique imgs (+ 80 pHash ≤ 4) | 15 dHash ≤ 2 pairs / 20 unique imgs (+ 62 pHash ≤ 4) |
| Cross-split group overlap (`group_id`) | 0 | 0 |
| Augmentation leakage | None (online train-only in `train_resnet50.py`) | None (online train-only in `train_resnet50.py`) |
| Invalid file paths | 824 / 824 (stale `supporting_docu`) | 824 / 824 (stale `supporting_docu`) |
| YAML configuration pointer | Present (`resnet50_candidate5_seed505.yaml`) | **Missing** |
| Checkpoint contamination | Contaminated (trained on leaky split) | **Severely Contaminated** (76 val & 89 test in C5 train; 25 val & 17 test in C5 val) |
| Independent evaluation validity | **Invalid** | **Invalid** with existing C5 checkpoint |
| Retraining required | **Yes** | **Yes** (after path repair, dHash/pHash/rot grouping, and YAML creation) |

> **Metric Discrepancy Note:** The existing Candidate 5 checkpoint (`best_model.pth`, epoch 6, `seed=505`, SHA-256 `f0c334c05338b3cefd1cc0dd295ec67de5d3a3a5b6be124a028df98d780bff9c`) records `val_accuracy = 98.43%` and `val_macro_f1 = 0.9408` in `validation_metrics.json` (not `0.9506`).

---

## 2. Dataset Split & Path Verification

- **Stale Paths (Unresolved):** All 824 `relative_path` entries in both Candidate 5 and Candidate 6 point to `data/raw/supporting document/supporting_docu/...`, which no longer exists on disk. The actual images reside under `data/raw/supporting document/physical/...`.
- **Missing YAML Config (Unresolved):** No Candidate 6 YAML file exists in `experiments/configs/pipeline_1_document_processing/`.
- **Augmentation Lineage:** Verified in `experiments/scripts/pipeline_1_document_processing/classification/train_resnet50.py` (lines 89–107) that `RandomRotation(5)` and `ColorJitter(0.15, 0.15)` are applied online **only** to the training split after loading from the manifest. Zero augmentation-named files (`aug`, `rot`, `flip`, etc.) exist in the manifests.
- **Acquisition-Modality Bias:** Strong class-level modality bias exists: `government_id` is 75.7% PNG without camera EXIF (281/371 `.png`, 290/371 no camera EXIF), whereas `medical_certificate` is 100% JPEG with camera EXIF (27/27).

---

## 3. Checkpoint Compatibility & Contamination Report

- **Existing Checkpoint:** `experiments/checkpoints/pipeline_1/stage1_resnet50_candidate5/best_model.pth`
- **Training Manifest:** Candidate 5 (`group_split_manifest_resnet50_candidate5_seed505_dhash2.csv`, `seed=505`).
- **Held-out Test Exposure During C5 Training:** `train_resnet50.py` did not load the `test` split during training or checkpoint selection.
- **Contamination Against Candidate 6:**
  - Candidate 6 `val` (124 images): **76** in C5 `train` (61.3%) + **25** in C5 `val` (20.2%) = **101 / 124 (81.5%) exposed**.
  - Candidate 6 `test` (123 images): **89** in C5 `train` (72.4%) + **17** in C5 `val` (13.8%) = **106 / 123 (86.2%) exposed**.
  - **Total:** **207 / 247 (83.8%)** of Candidate 6 evaluation images were already seen by the existing checkpoint.

---

## 4. Final Verdict & Answers to Key Questions

**VERDICT: FAIL**

1. **Is the existing 98.43% validation accuracy scientifically defensible?**  
   **No.** Candidate 5 has confirmed cross-split near-duplicate / rotated-duplicate and pHash ≤ 4 leakage, a tiny `medical_certificate` validation support (4 images), and stale manifest paths.
2. **Is Candidate 6 free from detected cross-split leakage?**  
   **No.** Candidate 6 still contains **15 cross-split EXIF dHash ≤ 2 pairs** (20 unique images), **62 cross-split EXIF pHash ≤ 4 pairs**, **177 suspected dHash 3–6 pairs**, **824/824 invalid `supporting_docu` paths**, and a **missing YAML configuration**.
3. **Can the existing checkpoint be safely evaluated using Candidate 6?**  
   **No.** 83.8% (207/247) of Candidate 6's `val` + `test` images were directly exposed during Candidate 5 training or validation selection.
4. **Is additional ResNet-50 training necessary?**  
   **Yes.** A genuinely independent evaluation requires training a fresh ResNet-50 model from scratch (ImageNet pretrained weights) on a repaired, verified leakage-free split.
5. **What is the fastest scientifically valid solution if retraining is required?**  
   (1) Update `relative_path` (`supporting_docu` -> `physical`) in a new Candidate 7 manifest; (2) cluster all 824 images using connected components over `SHA-256 ∪ (EXIF dHash ≤ 4) ∪ (EXIF pHash ≤ 4) ∪ (rot/flip dHash ≤ 2)` before stratified group splitting; (3) create a dedicated YAML config pointing to the repaired manifest; and (4) retrain ResNet-50 for 10 epochs (~7.5 minutes total on GPU based on the 45s/epoch training history) once the currently running YOLO11n training finishes.

---

## 5. Generated Deliverables

All audit outputs are saved in `experiments/reports/pipeline_1/resnet50_comprehensive_leakage_audit/`:
- `RESNET50_COMPREHENSIVE_DATA_LEAKAGE_AUDIT.md`
- `resnet50_comprehensive_leakage_audit.json`
- `audit_comparison_table.csv`
- `candidate5_exact_and_near_duplicate_pairs.csv`
- `candidate6_exact_and_near_duplicate_pairs.csv`
- `dataset_distribution_tables.csv`
- `checkpoint_contamination_overlap.csv`
- `dataset_leakage_comparison.png` (300 DPI)
- `checkpoint_contamination_flow.png` (300 DPI)
