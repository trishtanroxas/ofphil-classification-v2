# Element-Level Random Forest (Stage 4C) — Git Branch Audit

- **Active Branch:** `master`
- **Uncommitted Changes:** `10` files
- **Authoritative Branch:** `master` (all remote branches `origin/annotations/oswegh` and `origin/tope` are already merged into `master`; `master` contains the latest Stage 4C manifests, preparation reports, and reorganized `stage_04_authenticity_assessment/element_level/` structure).

## Local & Remote Branches
```text
master | 2026-12-06 17:08:11 +0800 | ChoksiecutieXDD | chore: reorganize two-pipeline repo, add SOP 1 & PaddleOCR Printed deliverables, update interview-qna-dataset
origin | 2026-12-06 17:08:11 +0800 | ChoksiecutieXDD | chore: reorganize two-pipeline repo, add SOP 1 & PaddleOCR Printed deliverables, update interview-qna-dataset
origin/master | 2026-12-06 17:08:11 +0800 | ChoksiecutieXDD | chore: reorganize two-pipeline repo, add SOP 1 & PaddleOCR Printed deliverables, update interview-qna-dataset
origin/tope | 2026-12-06 16:57:08 +0800 | JKJ0309 | Merge origin/master into fix/medcert-line-level-annotations
backup/master-pre-merge-20261206 | 2026-12-06 04:40:53 +0800 | Oswegh | feat(annotations): add UMID ground truth bounding boxes, OCR, and quality labels
origin/annotations/oswegh | 2026-12-06 04:34:43 +0800 | Oswegh | feat(annotations,annotator): add UMID ground truths, masks/visualizations, 180-deg rotation, and 6-pt poly fixes
backup/master-pre-merge-20261205 | 2026-12-05 13:54:48 +0800 | ChoksiecutieXDD | Merge branch 'master' of https://github.com/trishtanroxas/ofphil-classification-v2
```

## Recent Stage 4C / Element / Mask Commits
```text
f90a678 | 2026-12-06 | JKJ0309 | origin/tope | Merge origin/master into fix/medcert-line-level-annotations
a2bb11e | 2026-12-06 | JKJ0309 |  | Remap STAMP box type on orphan med_f_030.png rows
2699198 | 2026-12-06 | JKJ0309 |  | Annotate med_f_091-100 at line level
b8616d8 | 2026-12-06 | JKJ0309 |  | Annotate med_f_081-090 at line level
3262e8d | 2026-12-06 | JKJ0309 |  | Annotate med_f_072-080 at line level
7964571 | 2026-12-06 | ChoksiecutieXDD |  | chore(gitignore): track element_masks feature CSV and JSON files
62bbb0f | 2026-12-06 | JKJ0309 |  | Re-annotate med_f_061-071 at line level
db30fe7 | 2026-12-06 | JKJ0309 |  | Re-annotate med_f_051-060 at line level
4b6d3a9 | 2026-12-06 | JKJ0309 |  | Re-annotate med_f_030 and med_f_041-050 at line level
d0fbcb6 | 2026-12-06 | ChoksiecutieXDD |  | Merge remote-tracking branch 'origin/annotations/oswegh'
6553129 | 2026-12-06 | Oswegh | origin/annotations/oswegh | feat(annotations,annotator): add UMID ground truths, masks/visualizations, 180-deg rotation, and 6-pt poly fixes
acd254f | 2026-12-06 | JKJ0309 |  | Re-annotate med_f_014-026 at line level
3319e3c | 2026-12-06 | JKJ0309 |  | Re-annotate med_f_006-013 and 027-029 at line level
e9d1206 | 2026-12-06 | JKJ0309 |  | Split fake medical certificate annotations into line-level polygons (med_f_001-005)
30ffdba | 2026-12-05 | Oswegh |  | feat(annotations,logos): add water_bill ground truths and logo masks/features
7d51134 | 2026-12-05 | Oswegh |  | feat(logos): add water_bill logo masks, crops, and extracted logo features
56e8997 | 2026-12-05 | Oswegh |  | feat(annotations,logos): add water_bill ground truths, logo masks, and annotated visualization images
b9ff55d | 2026-12-05 | ChoksiecutieXDD |  | fix(annotator): keep 8 resize handles visible in Rotate mode and upgrade to 6-Pt Poly with piecewise perspective crop
f485d79 | 2026-12-05 | ChoksiecutieXDD |  | fix(annotator): adaptive multi-candidate logo segmentation & transparent RGBA isolated preview
e78cc99 | 2026-12-05 | Oswegh |  | fix(annotator): add NumPy/Sobel HOG fallback in logo_segmentation_service for OpenCV 5.1.0
```

## Recomputed Stage 4C Dataset Counts
- **Original element masks (`stage4c_full_reconciled_manifest.csv`):** `2794` (reported: 2,794)
- **Removed duplicates:** `910` (reported: 910)
- **Unique elements (`stage4c_deduplicated_unique_manifest.csv`):** `1884` (reported: 1,884)
- **Manual verification queue (`stage4c_manual_verification_queue.csv`):** `1797` (reported: 1,797)
- **Element label breakdown (`element_authenticity_label`):** `{'UNVERIFIED': 1797, 'AUTHENTIC': 57, 'MANIPULATED': 30}`
- **Element type breakdown (`None`):** `{}`
- **On-disk mask PNG counts (`data/interim/document_processing/element_masks/`):** `{'logo': 286, 'seal': 1, 'signature': 37}`
- **Queue / Provenance columns available:** `['element_category', 'folder', 'mask_filename', 'mask_path', 'crop_path', 'crop_source', 'source_document_stem', 'normalized_base_stem', 'source_document_id', 'document_category', 'box_index', 'in_feature_csv', 'in_annotation_csv', 'provenance', 'element_authenticity_label', 'mask_verification_status', 'mask_sha256', 'mask_dhash64', 'is_exact_duplicate', 'connected_component_group_id', 'needs_authenticity_verification', 'needs_mask_verification', 'needs_crop_recovery']`

> **Important Distinction:** Document-level authenticity labels (`SYNTHETIC_MANIPULATED` vs `AUTHENTIC`) are kept strictly separate from element-level authenticity labels; elements from synthetic documents are **not** automatically labeled manipulated without element-level verification.
