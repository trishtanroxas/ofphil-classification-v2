# MASK R-CNN TRAINING READINESS REPORT

**Date:** 2026-12-01  
**Model:** Stage 3 — `maskrcnn_resnet50_fpn` (`num_classes = 4`: Background + `SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`)  
**Target Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,095.5 MB` VRAM)

---

## 1. Final Training Readiness Decision

### **GO WITH WARNINGS**

All critical blockers from the previous `NO-GO` audit (broken paths, cross-split near-duplicate leakage, class mapping drift, and GPU preflight) have been remediated and verified.

---

## 2. GPU Preflight Smoke Test Summary (`mask_rcnn_preflight_report.json`)

- **Device:** `cuda` (RTX 3050 4 GB)
- **Batch Size Tested:** `2` (`max_dim = 800`, `SGD lr=0.005, momentum=0.9, wd=1e-4`)
- **Forward + Backward Pass:** **PASSED** (`all_losses_finite: true`, `total_loss = 6.6737`)
  - `loss_classifier`: `1.4159` | `loss_box_reg`: `0.0115` | `loss_mask`: `5.0936` | `loss_objectness`: `0.1398` | `loss_rpn_box_reg`: `0.0129`
- **GPU Memory Usage:** `2,183.35 MB` peak allocated / `2,536.0 MB` peak reserved (`within_4gb_vram: true`, `0` OOM)
- **Checkpoint Save & Reload:** **PASSED** (`experiments/checkpoints/pipeline_1/smoke_test/stage3_maskrcnn/smoke_verify.pth`, `eval_inference_boxes_returned: 100`, elapsed `3.37s`)
- **Existing Checkpoints Protected:** `models/phase_04/maskrcnn/` and `experiments/checkpoints/pipeline_1/stage3_maskrcnn/` untouched.

---

## 3. Documented Warnings (Why `GO WITH WARNINGS`)

1. **Weak Rectangular Masks Only (`OBJECT_DETECTION_BBOX_ONLY`):** No pixel-level polygon masks exist; evaluation must report bounding-box localization metrics (Precision, Recall, F1, mAP@0.50) and disclose that masks are box-derived.
2. **Manifest Pointer Update Required Before Full Run:** `maskrcnn.yaml` currently points to `group_split_manifest_maskrcnn_corrected.csv`. Before launching full 20-epoch training, point `dataset.manifest_csv` to the newly verified `experiments/reports/pipeline_1_document_processing/maskrcnn_remediation/mask_rcnn_grouped_split_manifest.csv` (or copy it to `data/interim/document_processing/ground_truth_annotations/`).
3. **5 Unresolved Legacy Filenames:** `ind_f_006.png`, `ind_f_007.png`, `indigency_001.jpg`, `indigency_023.jpg`, `med_f_030.png` have annotation rows in `text_detection_annotations.csv` but no matching image file on disk.

---

## 4. Deliverables Generated

All saved under `experiments/reports/pipeline_1_document_processing/maskrcnn_remediation/`:
- `MASK_RCNN_DATASET_REMEDIATION_REPORT.md`
- `MASK_RCNN_TRAINING_READINESS_REPORT.md`
- `mask_rcnn_corrected_manifest.csv`
- `mask_rcnn_grouped_split_manifest.csv`
- `mask_rcnn_category_mapping.json`
- `mask_rcnn_annotation_audit.json`
- `mask_rcnn_mask_quality_report.json`
- `mask_rcnn_preflight_report.json`
- `sample_annotation_vis_1_*.png`, `sample_annotation_vis_2_*.png`

**Full training was NOT started.** Pipeline 2 and Pipeline 3 remain completely untouched.
