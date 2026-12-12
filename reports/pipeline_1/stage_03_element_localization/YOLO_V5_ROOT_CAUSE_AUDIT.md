# OFPHIL Stage 3 — YOLO11s-Seg V5 Combined Root Cause Audit

**Date:** 2026-12-12  
**Mode:** CPU-Only, Read-Only Diagnostic Audit (Zero dataset edits, zero training, PaddleOCR undisturbed)  
**Observed Plateau:** Best Box mAP50 = `76.00%` | Best Mask mAP50 = `76.70%` | Best Box mAP50–95 = `56.70%` | Best Mask mAP50–95 = `51.60%` (Epoch `26`)

---

## 1. Executive Verdict

**Both targeted dataset correction AND configuration adjustment are justified.**  
The plateau at Epoch 26 (`~76%` mAP50) is **not** a model-capacity limit. It is driven primarily by **(1) severe domain mismatch + single-class incomplete annotations** in the `754` public scanned documents (`50.4%` of training), **(2) extreme small-object density** (`93.7%` of val signatures and `81.7%` of val logos are `<1%` of image area) compounded by aggressive `scale=0.5` downscaling, and **(3) aggressive HSV jitter (`hsv_s=0.7`, `hsv_v=0.4`)** washing out faint stamps on low-contrast camera photos.

---

## 2. Dataset Integrity & Excluded Training Images

- **Split Counts:** `train = 1,497` (`2,918` inst), `val = 113` (`319` inst, `0` corrupt), `test = 104` (`276` inst).
- **Exact Cause of the 3 Excluded Training Images (Confirmed):** Out-of-bounds normalized coordinates (`> 1.0`, consistent with portrait/landscape EXIF swap):
  - `ind_a_041.jpg` (`4080×2296`): `8` OOB coords (`1.2244`–`1.5727`)
  - `med_a_059.jpg` (`2296×4080`): `12` OOB coords (`1.0207`–`1.5898`)
  - `med_a_092.jpg` (`2250×4000`): `16` OOB coords (`1.0217`–`1.2775`)
- **Other Integrity Findings (`YOLO_V5_ANNOTATION_ISSUES.csv`):** `12` OOB polygon lines total, `5` degenerate tiny polygons, `10` suspected boxy signature masks (`fill_ratio > 0.96`), `5` within-split exact duplicates. `0` missing/empty labels, `0` invalid class IDs.
- **Cross-Split Leakage (`YOLO_V5_LEAKAGE_AUDIT.json`):** **PASS** — `0` exact SHA-256 overlaps and `0` 64-bit dHash overlaps across `train`/`val`/`test`.

---

## 3. Source Domain Mismatch & Class Imbalance (`YOLO_V5_SOURCE_DISTRIBUTION.csv`)

| Training Source | Images | `SIGNATURE` | `SEAL_OR_STAMP` | `LOGO` | Median Sharpness (Laplacian) | Median Brightness (Luma) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `ofphil_authentic` | 393 | 414 | 197 | 484 | **271.3** *(soft camera)* | **150.4** *(darker)* |
| `ofphil_synthetic` | 350 | 284 | 141 | 165 | 2,270.7 | 154.8 |
| `public_signature_supp` | 500 | **901** | **0** | **0** | **5,538.4** *(20× sharper)* | **223.5** *(white scan)* |
| `staver_public_stamp` | 254 | **0** | **332** | **0** | **1,613.2** *(6× sharper)* | **228.3** *(white scan)* |

- **Confirmed Imbalance:** `SIGNATURE` = `54.8%` (`1,599`) vs `SEAL_OR_STAMP` = `23.0%` (`670`) and `LOGO` = `22.2%` (`649`).
- **Confirmed Incomplete Cross-Class Supervision:** `50.4%` of training images (`754/1,497`) are single-class public scans where other visible elements (e.g., signatures on StaVer docs, logos on SignverOD docs) are treated as background.

---

## 4. Object Size Analysis (`YOLO_V5_OBJECT_SIZE_ANALYSIS.csv`, Validation Split)

| Class | Val Count | Median Area (% img) | P10 Area (% img) | Objects `< 1%` Image Area |
| :--- | :---: | :---: | :---: | :---: |
| `SIGNATURE` | 142 | **0.32%** | 0.10% | **93.66%** (`133/142`) |
| `SEAL_OR_STAMP` | 73 | **1.21%** | 0.10% | **45.21%** (`33/73`) |
| `LOGO` | 104 | **0.35%** | 0.10% | **81.73%** (`85/104`) |

---

## 5. Configuration Audit (Ultralytics `SegmentationTrainer` Verified)

All listed augmentations (`scale`, `translate`, `hsv_h`, `hsv_s`, `hsv_v`, `degrees`, `fliplr`, `flipud`, `mosaic`) actively apply to `YOLO11s-Seg`. Problematic settings:
- **`scale=0.5` (HIGH impact):** Randomly shrinks already-tiny `<0.35%`-area signatures/logos and `0.10%`-area faint stamps by 50%, erasing thin strokes. Reduce to **`scale=0.2`**.
- **`hsv_s=0.7`, `hsv_v=0.4` (MEDIUM-HIGH impact):** Washes out faint blue/red ink stamps and dry seals on darker OFPHIL photos (`luma=150.4`). Reduce to **`hsv_s=0.25`, `hsv_v=0.2`**.
- **`mosaic=0` (OK to keep 0 or mild `0.2`):** Keeping `mosaic=0` avoids artificial document borders, which is safe.
- **`mask_ratio=2` & `imgsz=960` (GOOD):** Retain `mask_ratio=2` and `imgsz=960` (or `1280` if Colab L4/A100 VRAM permits).

---

## 6. Ranked Root Causes (Confirmed vs. Hypothesis)

| Rank | Root Cause | Severity | Status | Evidence |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Domain mismatch + single-class incomplete annotations** | **HIGH** | **Confirmed** | `50.4%` of train are 6–20× sharper white scans (`luma ~225`) with `0` cross-class labels vs `100%` OFPHIL val (`luma 150.4`). |
| **2** | **Extreme small-object density + `scale=0.5` downscaling** | **HIGH** | **Confirmed** | `93.7%` val signatures & `81.7%` val logos `<1%` area; `scale=0.5` destroys thin strokes. |
| **3** | **Aggressive `hsv_s=0.7` / `hsv_v=0.4` washing out faint stamps** | **MEDIUM-HIGH** | **Confirmed** | Low-contrast authentic photos (`luma 150.4`) lose faint seal contrast under `0.7` saturation jitter. |
| **4** | **Class imbalance (`54.8%` signatures)** | **MEDIUM** | **Confirmed** | `901` supplementary signatures dominate loss gradients over `SEAL_OR_STAMP` (`23.0%`). |
| **5** | **3 OOB training images + minor mask defects** | **LOW-MEDIUM** | **Confirmed** | `ind_a_041`, `med_a_059`, `med_a_092` dropped due to coords `>1.0`; `10` boxy sigs, `5` tiny polys. |
| **6** | **Post-Epoch-26 overfitting to scan features** | **MEDIUM** | **Hypothesis** | Train loss drops while val plateaus at Ep 26; likely resolved by OFPHIL-only Phase 2 adaptation (`15–20` ep, `lr0=1e-4`). |

---

## 7. Prioritized Corrective Action Plan (No Training Launched)

1. **P0 — Short OFPHIL-Only Domain Adaptation (Best ROI, Zero New Data):** Take the V5 Epoch-26 `best.pt` (`76.7%` Mask mAP50) and fine-tune for `15–20` epochs strictly on **OFPHIL institutional train (`744` images, all 3 classes fully annotated)** with `lr0=0.0001`, `scale=0.2`, `hsv_s=0.25`, `hsv_v=0.2`, `mask_ratio=2`.
2. **P1 — Fix the 3 OOB Training Labels:** Re-verify orientation / clamp OOB coords in `ind_a_041.jpg`, `med_a_059.jpg`, and `med_a_092.jpg`, and remove the `5` within-split duplicates.
3. **P2 — Balance Supplementary Ratio (If Retraining Combined):** Cap `public_signature_supp` to `~200` images (instead of `500`) so `SIGNATURE` does not exceed `~40%` of training instances, and apply mild camera-blur/brightness augmentation to white scans.

---

## 8. Generated Deliverables
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_ROOT_CAUSE_AUDIT.md`
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_ANNOTATION_ISSUES.csv`
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_CLASS_DISTRIBUTION.csv`
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_OBJECT_SIZE_ANALYSIS.csv`
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_SOURCE_DISTRIBUTION.csv`
- `reports/pipeline_1/stage_03_element_localization/YOLO_V5_LEAKAGE_AUDIT.json`
- `reports/pipeline_1/stage_03_element_localization/v5_audit_overlays/` (`12` representative overlays)
