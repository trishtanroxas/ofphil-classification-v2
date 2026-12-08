# OFPHIL — YOLO11s Dataset Preparation & Training Readiness Report

**Preparation Date:** 2026-12-08  
**Versioned Dataset:** `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/`  
**Dataset YAML:** `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml`  
**Locked Manifest:** `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/yolo11s_v1_manifest.csv`  
**Final Training Readiness Verdict:** **READY**

---

## 1. Final Dataset Counts & Partitions (`N = 689`)

All 689 images and annotations from the existing YOLO11n dataset were copied (never moved or deleted; existing YOLO11n dataset and checkpoint remain completely untouched).

| Partition | Images | Partition % | `SIGNATURE` (0) | `SEAL_OR_STAMP` (1) | `LOGO` (2) | Total Boxes |
|---|---:|---:|---:|---:|---:|---:|
| **Train** | 472 | 68.51% | 505 | 260 | 452 | 1,217 |
| **Validation** | 113 | 16.40% | 142 | 73 | 104 | 319 |
| **Test (Holdout)** | 104 | 15.09% | 117 | 62 | 97 | 276 |
| **Total** | **689** | **100.00%** | **764** | **395** | **653** | **1,812** |

---

## 2. Physical-Document Grouping & Leakage Audit

| Audit Check | Result | Status |
|---|---:|---|
| Genuine JPEG encoding (`\xff\xd8\xff` magic bytes) | 689 / 689 (100%) | **PASS** |
| Missing or corrupted images | 0 | **PASS** |
| Missing or empty label files / malformed bboxes | 0 / 0 / 0 | **PASS** |
| Unique physical-document groups (`dHash Hamming <= 6` + stem + SHA-256) | 582 | **PASS** |
| Images reassigned (`train -> val`) to eliminate cross-split near-duplicates | 6 | **PASS** |
| Prior `test` holdout preserved verbatim | 104 / 104 (100%) | **PASS** |
| Cross-split exact SHA-256 leakage | **0** | **PASS** |
| Cross-split `group_id` leakage | **0** | **PASS** |
| Cross-split perceptual near-duplicate leakage (`dHash Hamming <= 6`) | **0** *(2 prior pairs resolved)* | **PASS** |

---

## 3. Annotation Validation & Representative Overlays

- **Classes Retained (3):** `0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO` (no extra classes added).
- **Multi-Element Documents:** `426 / 689` (`61.8%`) contain $\ge 2$ annotated elements.
- **Small-Object Representation (`area < 1%` of image):** `SIGNATURE = 465`, `LOGO = 410`, `SEAL_OR_STAMP = 161` (`1,036 / 1,812` boxes = `57.2%`), strongly motivating the upgrade from `YOLO11n` to `YOLO11s` with `imgsz=640` and no destructive flips/mosaic.
- **Representative Overlays Generated (`reports/pipeline_1/yolo11s_overlays/`):**
  - `overlay_train_1_elec_a_021.jpg`, `overlay_train_2_ind_a_001.jpg`
  - `overlay_val_1_ind_f_020.jpg`, `overlay_val_2_med_a_063.jpg`
  - `overlay_test_1_ind_a_005.jpg`, `overlay_test_2_ind_a_009.jpg`

---

## 4. Proposed Training Configuration & GPU Smoke Test

- **Model:** `yolo11s.pt` (pretrained weights enabled, `18.4 MB` downloaded and verified)
- **Device:** `NVIDIA GeForce RTX 3050 Laptop GPU` (`4,096 MB` VRAM)
- **GPU Memory Smoke Test (`batch=2`, `imgsz=640`, FP16 AMP):** **PASSED** — `peak_alloc = 130.6 MB`, `peak_reserved = 188.0 MB` (< 5% of 4 GB VRAM).
- **Hyperparameters:** `imgsz=640`, `batch=2`, `epochs=100`, `patience=15`, `amp=True`, `fliplr=0.0`, `flipud=0.0`, `mosaic=0.0`, `mixup=0.0`, `copy_paste=0.0`, `degrees=3.0`, `scale=0.15`, `hsv_v=0.2` (document-appropriate augmentation only).

---

## 5. Final Verdict

**VERDICT: `READY`** — Ready to start `YOLO11s` training on `data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml` upon researcher approval.
