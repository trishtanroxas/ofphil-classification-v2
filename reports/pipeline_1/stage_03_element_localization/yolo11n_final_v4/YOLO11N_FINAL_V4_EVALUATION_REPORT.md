# YOLO11n Final V4 — Element Localization Evaluation Report

Pipeline 1 · Stage 3 · 3 classes (`0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO`)

## 1. Summary

**What changed in V4**
- The dataset was rebuilt from all current ground-truth boxes on `master` and made strictly leak-free.
- Training used a higher resolution (1024 px) with augmentations aimed at small signatures and faint seals.
- `yolo11n.pt` was trained on CUDA (GTX 1050 Ti, 4 GB).

**Result on the locked test split, current labels (123 images, 333 boxes):** V4 is better than V3 on every class and every metric.

| | V3 | **V4** | Δ |
|---|---|---|---|
| mAP@50 (ALL) | 0.5923 | **0.7305** | +0.138 |
| mAP@50-95 (ALL) | 0.3275 | **0.4312** | +0.104 |
| SEAL_OR_STAMP recall | 0.3846 | **0.5000** | +0.115 |
| SEAL_OR_STAMP mAP@50 | 0.3860 | **0.5106** | +0.125 |

**Result on the historical V2/V3 test split, old labels (104 images, 276 boxes):** V4 scores below the published V2/V3 numbers (mAP@50 0.627 vs 0.678 / 0.660). Section 5 shows this does not mean V4 is worse. The gap comes from two problems with that benchmark:

1. **Leakage.** 32 of its 104 images are the same paper documents as images in the V2/V3 training set, photographed again under a different `source_document_id`. V3 scores mAP@50 0.759 on these 32 images and 0.629 on the other 72.
2. **Outdated labels.** 44 of its 104 images have since had their boxes corrected. For SEAL_OR_STAMP, 15 of 34 old boxes no longer match any current box at IoU ≥ 0.5. V4 learned the corrected boxes, so it is penalised for disagreeing with the old ones.

On the 72 clean images, V4 beats V3 even against the old labels: mAP@50 0.644 vs 0.629, and recall 0.731 vs 0.669.

**Recommendation:** use V4 (`models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v4/weights/best.pt`) as the Stage-3 detector. From now on, report the locked test with current labels (Section 4) as the benchmark.

SEAL_OR_STAMP is still the weakest class:
- Recall is 0.29 on boxes smaller than 0.5% of the page, compared with 0.83 on boxes of 1% and up.
- 34 of the 78 test seals are that small.
- Section 7 suggests next steps.

## 2. Dataset (`data/processed/pipeline1_final_v4/stage3_yolo11n/`)

**Build script:** `experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/dataset_preparation/prepare_yolo11n_final_v4.py`.

**Inputs:**
- Annotations: `text_detection_annotations.csv` on `master`.
- Source of the locked test document IDs: `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/test_predictions.csv`.

**Box conversion:** class mapping and box conversion are the same as V2. SEAL, STAMP and STAMP_OR_SEAL become SEAL_OR_STAMP. Polygons and rotated boxes become their axis-aligned bounding rectangle. The 26 THUMBMARK boxes are excluded.

| Split | Images | Boxes | SIGNATURE | SEAL_OR_STAMP | LOGO |
|---|---|---|---|---|---|
| train | 574 (+254 seal oversampling copies) | 1,571 | 622 | 352 | 597 |
| val | 64 | 155 | 52 | 42 | 61 |
| test (locked, current labels) | 123 | 333 | 128 | 78 | 127 |
| test_hist (V2/V3 test, labels @ `ca9b019`) | 104 | 276 | 117 | 62 | 97 |

**Split policy**
- **test:** locked. It contains every annotated image whose source document is in the Stage-1 test set. With the `ca9b019` annotations this reproduces the V2/V3 test split exactly. The 19 extra images come from annotation work done since then.
- **val:** about 15% of the remaining source documents, chosen with a fixed seed (2027) and stratified on whether the document contains a seal.
- **train:** everything else. Train images that contain a seal appear twice (hard-linked `__rep1` copies) to double the number of seal instances seen per epoch.

**Leakage control.** The audit file is `yolo11n_dataset_audit.json`; the script stops if any check fails.
- 0 cross-split overlap of `source_document_id`.
- 0 cross-split overlap of file SHA-256.
- 0 cross-split near-duplicate document groups.

**Why `source_document_id` was not enough on its own.**
- Many paper documents were photographed more than once and registered under different IDs, with systematic index offsets: `ind_a` +47, `med_a` +27, `water_a` about +28.
- One electricity bill appears ten times (`elec_a_076` … `elec_a_100`).
- The synthetic `*_f` sets contain several variants of the same base document.

**How near-duplicate groups were found** (`dataset_preparation/yolo11n_v4_duplicate_groups.json`, 142 groups):
1. Each pair of images in the same category is linked if the Jaccard overlap of their ground-truth transcriptions is ≥ 0.5. Template boilerplate is removed first, and each side must have at least 8 content tokens.
2. Clusters checked by eye on contact sheets are added: same person, amount or control number.
3. Groups are the connected components of these links.

Image hashing (dHash, SIFT) was tried first. It could not tell "same document" apart from "same template", so it was not used.

**Policy for duplicate groups.** The test split stays locked:
- 42 train/val images that duplicate a test document were dropped.
- Groups split between train and val were moved entirely into train, which moved 30 val images.

## 3. Training

**Code and output**
- Script: `experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/yolo11/stage3_yolo11n_final_v4_train.py`
- Run folder: `models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v4/`. It was created with `exist_ok=False`, so V3 and its `best.pt` were not touched.

**Setup**
- Environment: `venv_cuda` (Python 3.12, torch 2.5.1+cu124, Ultralytics 8.4.230) on an NVIDIA GeForce GTX 1050 Ti (4 GB). Peak GPU memory was 1.9 GB.

| Setting | V2 | V3 | **V4** |
|---|---|---|---|
| imgsz | 640 | 960 | **1024** |
| batch | 4 | 2 | 4 |
| patience | 15 | 20 | 20 |
| mosaic / close_mosaic | 0.3 / 15 | 0 / 10 | **0.5 / 15** |
| scale | 0.15 | 0.15 | **0.3** |
| hsv_s / hsv_v | 0.15 / 0.15 | 0.15 / 0.15 | **0.3 / 0.3** |
| degrees / translate | 5 / — | 5 / 0.05 | 5 / 0.1 |
| flips | none | none | none |
| optimizer | AdamW, lr0 0.001, cosine | AdamW, lr0 0.001, cosine, AMP | AdamW, lr0 0.001, cosine, AMP |
| seal oversampling | no | no | **2×** |

**Why these settings**
- **1024 px:** at 640 px, 58% of target boxes cover less than 1% of the page. 1024 px gives small objects about 2.5× more pixels.
- **Moderate mosaic and scale jitter:** shows objects at varied sizes and positions.
- **Stronger saturation/value jitter:** mimics faded ink, photocopies and embossed seals.
- **No flips:** documents are not mirror-symmetric.

**Run:** early stopping ended training at epoch 95, after 2.29 h.
- `best.pt` is epoch 75, chosen by the Ultralytics fitness score (0.1·mAP@50 + 0.9·mAP@50-95).
- At epoch 75, validation mAP@50 was 0.821 and mAP@50-95 0.529.
- See `figures/fig4_v4_training_curves.png`.

## 4. Results — locked test split, current labels (main benchmark)

123 images, 333 boxes. Each model is evaluated at its training resolution (V3 at 960 px, V4 at 1024 px). P and R are Ultralytics' values at the confidence threshold that maximises F1, with F1 = 2PR/(P+R). V2 weights are not in the repository, so V2 cannot be scored here.

| Class | Model | Precision | Recall | F1 | mAP@50 | mAP@50-95 |
|---|---|---|---|---|---|---|
| **ALL** | V3 | 0.6953 | 0.5776 | 0.6310 | 0.5923 | 0.3275 |
| | **V4** | **0.7554** | **0.7027** | **0.7281** | **0.7305** | **0.4312** |
| **SIGNATURE** | V3 | 0.7869 | 0.7501 | 0.7680 | 0.7602 | 0.3794 |
| | **V4** | **0.8316** | **0.7891** | **0.8098** | **0.8234** | **0.4535** |
| **SEAL_OR_STAMP** | V3 | 0.5468 | 0.3846 | 0.4516 | 0.3860 | 0.2472 |
| | **V4** | **0.6151** | **0.5000** | **0.5516** | **0.5106** | **0.3261** |
| **LOGO** | V3 | 0.7524 | 0.5981 | 0.6664 | 0.6307 | 0.3560 |
| | **V4** | **0.8195** | **0.8189** | **0.8192** | **0.8574** | **0.5139** |

ALL mAP@75: V3 0.3349 → V4 0.4353. The table is plotted in `figures/fig2_locked_test_v3_v4.png`.

### Recall by box size (`figures/fig3_recall_by_box_size.png`, `recall_by_box_size_test.csv`)

Recall here counts a ground-truth box as found if a prediction of the same class overlaps it at IoU ≥ 0.5, with predictions kept at confidence ≥ 0.25. Box area is shown as a percentage of the page.

| SEAL_OR_STAMP box area | n | V3 | V4 |
|---|---|---|---|
| < 0.5% | 34 | 0.21 | 0.29 |
| 0.5–1% | 8 | 0.50 | 0.62 |
| 1–3% | 24 | 0.58 | 0.83 |
| ≥ 3% | 12 | 0.50 | 0.83 |

- The higher resolution mostly helped seals of 1% of the page and up, and signatures and logos of every size. Signature recall on boxes under 0.5% went from 0.69 to 0.91.
- Very small seals (under 0.5% of the page) are still mostly missed. Many are faint dry seals on photographed utility bills and IDs.

## 5. Results — historical V2/V3 test split (`test_hist`, labels at `ca9b019`)

These are the same 104 images and the same ground truth used in the V2 and V3 reports. V2 numbers are copied from `YOLO11N_FINAL_V2_EVALUATION_REPORT.md`. V3 was re-run, and the re-run matches its published numbers: mAP@50 0.660 vs 0.662 reported, with identical recall. See `figures/fig1_test_hist_v2_v3_v4.png`.

| Class | Model | Precision | Recall | F1 | mAP@50 | mAP@50-95 |
|---|---|---|---|---|---|---|
| **ALL** | V2 | 0.7039 | 0.6803 | 0.6919 | 0.6782 | 0.3609 |
| | V3 | 0.6924 | 0.6445 | 0.6676 | 0.6596 | 0.3618 |
| | V4 | 0.6518 | 0.6764 | 0.6639 | 0.6274 | 0.3201 |
| **SIGNATURE** | V2 | 0.6615 | 0.6838 | 0.6724 | 0.7005 | 0.3438 |
| | V3 | 0.7489 | 0.7648 | 0.7568 | 0.7486 | 0.4045 |
| | V4 | 0.7537 | 0.7863 | 0.7697 | 0.7783 | 0.4133 |
| **SEAL_OR_STAMP** | V2 | 0.6368 | 0.5323 | 0.5799 | 0.5585 | 0.3140 |
| | V3 | 0.5642 | 0.4677 | 0.5115 | 0.4664 | 0.2719 |
| | V4 | 0.4893 | 0.4516 | 0.4697 | 0.4002 | 0.2175 |
| **LOGO** | V2 | 0.8135 | 0.8247 | 0.8191 | 0.7756 | 0.4249 |
| | V3 | 0.7640 | 0.7010 | 0.7312 | 0.7638 | 0.4089 |
| | V4 | 0.7123 | 0.7914 | 0.7498 | 0.7037 | 0.3295 |

### Why this benchmark is no longer reliable

**1. Leakage into V2/V3 training.** 32 of the 104 test images belong to a near-duplicate group that had copies in the V2/V3 training or validation set. V4 never saw those copies. Splitting the benchmark (`leakage_subset_metrics.csv`):

| Subset (old labels) | Images | V3 mAP@50 | V4 mAP@50 | V3 P / R | V4 P / R |
|---|---|---|---|---|---|
| duplicate of a V2/V3 training image | 32 | **0.759** | 0.650 | 0.920 / 0.646 | 0.683 / 0.637 |
| clean | 72 | 0.629 | **0.644** | 0.631 / 0.669 | 0.638 / **0.731** |

- V3's precision of 0.92 on the duplicate subset is the sign of memorisation.
- On the clean subset, V4 is ahead of V3 overall and on SIGNATURE (mAP@50 0.762 vs 0.684). It is behind on SEAL_OR_STAMP (0.485 vs 0.542) and LOGO mAP@50-95 when scored against the old labels; see point 2.

**2. Outdated labels.** Since `ca9b019`, boxes on 44 of the 104 images were redrawn, mostly as tight polygons, and new boxes were added (107 → 125 boxes on these images).

| Class | Old boxes on changed images | Median IoU with the closest current box | No current box at IoU ≥ 0.5 |
|---|---|---|---|
| SIGNATURE | 30 | 0.82 | 1 |
| SEAL_OR_STAMP | 34 | 0.70 | 15 |
| LOGO | 43 | 0.92 | 2 |

V4 was trained on the corrected boxes, so it is penalised against the old ones. This hurts most on SEAL_OR_STAMP and on mAP@50-95, which demands tight boxes.

On the locked test with current labels, restricted to clean images (91 images), V4 is far ahead:
- ALL: mAP@50 0.824 vs 0.630, recall 0.826 vs 0.625.
- SEAL_OR_STAMP: mAP@50 0.771 vs 0.571, recall 0.80 vs 0.60.

**Conclusion:** the V2/V3 test numbers (0.678 / 0.660 mAP@50) were inflated by leakage and are measured against outdated boxes. Section 4 is the comparison to cite.

## 6. Confusion matrix

`figures/fig5_v4_test_confusion_matrix_normalized.png` is V4 on the locked test. Ultralytics settings: confidence 0.001 and IoU 0.7 for non-maximum suppression; predictions are matched to ground truth at IoU ≥ 0.45.

## 7. Limitations and next steps

- **Small seals are the remaining gap** (recall 0.29 below 0.5% of the page). Options:
  - Tiled or sliced inference (e.g. SAHI-style 2×2 tiles at 1024 px) on full-resolution photos.
  - Training on tiles cropped around seals.
  - `imgsz=1280`. V4 peaked at 1.9 GB at 1024 px with batch 4, so 1280 px should still fit in 4 GB.
  - More annotated faint and embossed seals.
- **The validation set is small** (64 images, 42 seals) after leak-proofing, so the early-stopping signal is noisy (see the jagged curves in fig 4). Annotating more documents with distinct `source_document_id`s would help most.
- **The duplicate groups are heuristic** (transcription overlap plus visual checks). Recording `parent_source_document_id` in `source_document_registry.csv` would make grouping exact for future splits.
- **V2 is compared only on `test_hist`** (its weights are not in the repository).

## 8. Files

| Path | Contents |
|---|---|
| `yolo11n_final_v4_evaluation_metrics.json` / `.csv` | All metrics: test_hist (V2, V3, V4) and test (V3, V4); V4 training arguments |
| `yolo11n_final_v4_test_metrics.csv` | V4 on the locked test, in the same layout as the V2/V3 metric files |
| `leakage_subset_metrics.csv` | V3 and V4 on duplicate vs clean subsets |
| `recall_by_box_size_test.csv` | Recall by class and box-size bin, V3 and V4 |
| `figures/fig1–fig5` | Comparison charts, recall by size, training curves, confusion matrix |
| `val_runs/` | Raw Ultralytics validation output |

**Reproduce** (from a scratch directory, with `venv_cuda`):
```
python <repo>/experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/dataset_preparation/prepare_yolo11n_final_v4.py
python <repo>/experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/yolo11/stage3_yolo11n_final_v4_train.py 1024
python <repo>/experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/yolo11/stage3_yolo11n_final_v4_evaluate.py
```
