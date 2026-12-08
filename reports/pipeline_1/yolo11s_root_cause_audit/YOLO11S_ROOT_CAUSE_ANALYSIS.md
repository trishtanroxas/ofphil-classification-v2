# OFPHIL — Deep YOLO11s Detection Failure & Annotation Root-Cause Analysis

**Audit Scope:** Active dataset `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml` (`472` train images / `113` val images / `319` val boxes; locked test set untouched).  
**Checkpoint Evaluated:** Frozen `models/pipeline_1/stage_03_element_localization/yolo11s_v1/weights/best.pt` (CPU-only, max 2 threads).  
**Classes Retained:** `0: SIGNATURE`, `1: SEAL_OR_STAMP` (including dry/embossed seals), `2: LOGO`.

---

## Executive Summary of Root Causes

Empirical error analysis of all `77` validation false negatives (`conf=0.25, IoU=0.50`) proves that **complete manual re-annotation is NOT required**. The annotation pipeline has **0 format errors, 0 EXIF orientation mismatches, and 0 normalization bugs**. Instead, the `76.0%` Recall / `78.2%` mAP50 / `43.0%` mAP50–95 plateau is driven by **three concrete, fixable factors**:

1. **Loose Bounding-Box Localization on `SIGNATURE` (32.5% of all FNs; 53.8% of `SIGNATURE` FNs):** `25` of `77` FNs (`21` `SIGNATURE`, `4` `LOGO`) are detected in the right region with the right class, but with `0.10 <= IoU < 0.50`. This also collapses `SIGNATURE` AP75 to `0.2411` and mAP50–95 to `0.3370`.
2. **Class Confusion on `SEAL_OR_STAMP` (60.0% of all `SEAL_OR_STAMP` FNs):** `12` of `20` `SEAL_OR_STAMP` FNs are misclassified as `SIGNATURE` (`8`, typically doctor/signatory stamps overlapping signatures) or `LOGO` (`4`, circular institutional seals).
3. **Suboptimal Training Configuration (`batch=2`, `erasing=0.4`, `mosaic=0.0`, `scale=0.15`):**
   - `erasing=0.4` randomly erases `40%` of images during training, wiping out thin signatures and faint dry seals.
   - `batch=2` introduces noisy BatchNorm statistics and early overfitting (peak mAP50 at epoch 39).
   - `scale=0.15` with `imgsz=640` leaves `<16 px` objects at `50.0%` Recall (`8/16`) and `16–32 px` objects at `71.6%` Recall (`78/109`) vs. `80.2%`–`80.7%` Recall for `>=32 px` objects.

---

## 1. Comprehensive Annotation Inspection (`472` Train + `113` Val)

- **EXIF orientation != 1:** `0` images.
- **Format / normalization / class-ID errors:** `0` lines.
- **Stale caches:** `train.cache` (`149,881` bytes) and `val.cache` (`36,597` bytes) are current and consistent.
- **Flagged items in `ANNOTATIONS_REQUIRING_CORRECTION.csv`:** Only `10` items total (`1` HIGH-priority duplicate `SIGNATURE` in `train/photo_a_047.jpg` with `IoU=0.90`, and `9` MEDIUM-priority `SIGNATURE`+`SEAL_OR_STAMP` overlaps with `IoU=0.50–0.72` for visual confirmation).
- **Training preprocessing verification:** See `contact_sheets/01_letterbox_640_preprocessing_overlays.jpg` — letterbox alignment at `640×640` matches ground truth exactly.

---

## 2. Frozen Checkpoint Per-Class Metrics (`val`, `imgsz=640`, CPU)

| Class | Precision | Recall | F1 | AP50 | AP75 | mAP50–95 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **All Classes** | **0.7783** | **0.7598** | **0.7689** | **0.7819** | **0.4018** | **0.4298** | **242** | **61** | **77** |
| `SIGNATURE` | 0.7231 | 0.7324 | 0.7277 | 0.7163 | 0.2411 | 0.3370 | 103 | 36 | 39 |
| `SEAL_OR_STAMP` | 0.7780 | 0.7201 | 0.7479 | 0.7793 | 0.3634 | 0.4306 | 53 | 12 | 20 |
| `LOGO` | 0.8338 | 0.8269 | 0.8304 | 0.8501 | 0.6010 | 0.5218 | 86 | 13 | 18 |

### False Negative Root-Cause Breakdown (`77` Total FNs)

| Failure Category | Count | Share of FNs | Primary Affected Class |
|---|---:|---:|---|
| `poor_localization` (`0.10 <= IoU < 0.50`) | **25** | **32.5%** | `SIGNATURE` (21), `LOGO` (4) |
| `completely_missed` | **19** | **24.7%** | `SIGNATURE` (11), `LOGO` (7), `SEAL_OR_STAMP` (5) |
| `low_confidence` (`0.05 <= conf < 0.25`) | **17** | **22.1%** | `SIGNATURE` (7), `LOGO` (7), `SEAL_OR_STAMP` (3) |
| `wrong_class (SIGNATURE)` | **8** | **10.4%** | `SEAL_OR_STAMP` -> `SIGNATURE` (8) |
| `wrong_class (LOGO)` | **4** | **5.2%** | `SEAL_OR_STAMP` -> `LOGO` (4) |
| `small_object (<16px@640)` | **4** | **5.2%** | Small signatures/seals |

Visual comparisons are saved in `contact_sheets/02_gt_vs_pred_failures_sheet1.jpg` and `contact_sheets/03_gt_vs_pred_failures_sheet2.jpg`.

---

## 3. Small-Object & Multi-Resolution Frozen Inference (`val` Only)

| Size Bucket (min dim at 640) | Val GT | TP | FN | Recall (`640` model) |
|---|---:|---:|---:|---:|
| `<16 px` | 16 | 8 | 8 | **50.0%** |
| `16–32 px` | 109 | 78 | 31 | **71.6%** |
| `32–64 px` | 136 | 109 | 27 | **80.1%** |
| `64–128 px` | 57 | 46 | 11 | **80.7%** |
| `>=128 px` | 1 | 1 | 0 | **100.0%** |

- At `640`, objects `<32 px` (`125` instances, `39.2%` of val) account for `39/77` (`50.6%`) of all FNs.
- **Frozen inference without retraining** at higher resolutions:
  - `imgsz=640`: `mAP50=0.7819`, `R=0.7598`, `mAP50–95=0.4298`
  - `imgsz=800`: `mAP50=0.7720`, `R=0.6980`, `mAP50–95=0.4311` (`SIGNATURE` AP50 **improved** `0.7163 -> 0.7389`, `SEAL_OR_STAMP` AP75 **improved** `0.3634 -> 0.4236`, while overall Recall dipped due to 640-only training scale mismatch)
  - `imgsz=960`: `mAP50=0.7281`, `R=0.7127`, `mAP50–95=0.3990` (confirms that **fine-tuning at 960 is required** — zero-shot 960 inference suffers scale shift).

---

## 4. Prioritized Corrective Action Recommendation

To move toward the **90% mAP50** target without unnecessary full re-annotation:

1. **Improved Training Configuration + High-Resolution (`960`) Fine-Tuning (Highest Impact):**
   - Fine-tune from `yolo11s_v1/weights/best.pt` at `imgsz=960, batch=2` (already VRAM-verified at `1,299 MiB` on RTX 3050 4 GB).
   - **Disable `erasing` (`erasing=0.0`, down from `0.4`)** so thin signatures and faint dry seals are not randomly erased.
   - Increase `scale` (`0.3`–`0.4`) and keep `fliplr=0.0, flipud=0.0, mosaic=0.0`, with `lr0=1e-4`, `AdamW`, FP16 AMP.
   - Use **gradient accumulation (`nbs=64`)** (Ultralytics automatically accumulates gradients over `32` steps when `batch=2, nbs=64`), stabilizing updates.
2. **Selective Annotation Tightening (Targeted, High ROI):**
   - Use the newly implemented **Auto-Fit Bounding Box (`Alt+F`)** tool only on loose `SIGNATURE` boxes and review the `9` overlapping `SIGNATURE`+`SEAL_OR_STAMP` pairs in `ANNOTATIONS_REQUIRING_CORRECTION.csv`.
3. **Class Representation (`SEAL_OR_STAMP`):**
   - Verify consistent annotation of doctor/signatory stamps vs. overlapping signatures so `SEAL_OR_STAMP -> SIGNATURE` confusion (`8` FNs) is eliminated.
