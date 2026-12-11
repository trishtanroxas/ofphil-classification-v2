# OFPHIL Stage 3 — YOLO11s-Seg V5 Supplementary Dataset Expansion & Colab Package (Updated with StaVer Genuine Stamp Masks)

**Date:** 2026-12-11  
**Mode:** CPU-Only Acquisition, Mask Conversion & Verification (Zero training executed)  
**Initialization Checkpoint:** `runs/segment/models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v4_sam_expanded/weights/best.pt`

---

## 1. Datasets Downloaded vs. Auth-Gated Sources

| Source | Status | License / Terms | Images Accepted | Instances Added | Annotation Provenance |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **StaVer** (`adambozson/StaVer`, HF) | **Downloaded** | Academic / StaVer (Micenková & Beusekom) | 253 | **1,181 `SEAL_OR_STAMP`** | `genuine_staver_pixel_mask` (pixel-level GT) |
| **SignverOD** (`ondrs/signverod`, HF) | **Downloaded** | Apache-2.0 | 390 | **~714 `SIGNATURE`** | `auto_mobilesam_pseudo_label` |
| **Ultralytics Signature** (GitHub ZIP) | **Downloaded** | AGPL-3.0 | 110 | **~187 `SIGNATURE`** | `auto_mobilesam_pseudo_label` |
| **StampDet V10** (Roboflow) | **Auth-Gated** | Roboflow Universe (API key required) | 0 | 0 | Manual drop-in ready (`manual_drop/stampdet_v10/`) |
| **Tobacco-800** (Kaggle) | **Auth-Gated** | Kaggle / IIT-CDIP academic terms | 0 | 0 | Manual drop-in ready (`manual_drop/tobacco800/`) |

---

## 2. Final Public-Only V5 Distribution (`data/processed/yolo11s_seg_stage3_v5_public_supp/`)

- **Total Accepted Images:** **`753`** (`644` train / `109` val) — **zero institutional patient documents**.
- **Per-Class Distribution:**
  - `0: SIGNATURE`: **901** instances (`500` images preserved untouched; `100%` MobileSAM masks, `0` OpenCV fallbacks).
  - `1: SEAL_OR_STAMP`: **1,181** instances (`253` StaVer images; `100%` genuine ground-truth pixel masks; `1` duplicate & `46` non-stamp images rejected).
  - `2: LOGO`: **0** locally (requires user's Kaggle download of **Tobacco-800**; see Section 3).
- **Cross-Class Caution:** Public datasets annotate only their own target class (`StaVer` = stamps only; `SignverOD`/`Ultralytics` = signatures only). Add **Tobacco-800** (`LOGO`) before launching Colab Phase 1 if desired, and always run **Phase 2 Local OFPHIL Domain Adaptation** (up to 20 epochs) on all 3 classes.

---

## 3. Manual Download Instructions for Auth-Gated Datasets (No Auth Bypass)

1. **StampDet V10 (Roboflow):** Download in YOLOv11 format from `https://universe.roboflow.com/marcos-7aslt/stampdet/dataset/10` and extract to `data/raw/yolo_supplementary/manual_drop/stampdet_v10/`.
2. **Tobacco-800 (Kaggle):** Download from `https://www.kaggle.com/datasets/sprytte/tobacco-800-dataset` and extract to `data/raw/yolo_supplementary/manual_drop/tobacco800/`.
3. **One-Command Local Ingestion (CPU):**
   ```powershell
   .\venv312\Scripts\python.exe scripts\data_preparation\ingest_auth_gated_stamps_logos.py
   ```
   *(Or supply `ROBOFLOW_API_KEY` / `kaggle.json` directly in Cell 3 of the Colab notebook.)*

---

## 4. Fresh CPU-Only Institutional Validation Check (111 vs. 113 Root Cause)

Ran fresh CPU-only validation on V4 `best.pt` into a separate folder (`runs/segment/cpu_val_check_v4`, original artifacts untouched):
- **Root Cause Confirmed:** `elec_a_025.jpg` (`1.4333665 > 1.0`) and `med_a_085.jpg` (`1.052805 > 1.0`) were ignored by Ultralytics as corrupt due to out-of-bounds normalized coordinates, leaving `111` scored images (`317` instances).
- **Confirmed V4 Baseline (`111` images):**
  - `all`: Box P=`0.738`, R=`0.642`, mAP50=`0.708`, mAP50-95=`0.525` | Mask P=`0.790`, R=`0.640`, mAP50=`0.724`, mAP50-95=`0.475`
  - `SIGNATURE`: Box R=`0.667`, mAP50=`0.648` | Mask R=`0.674`, mAP50=`0.731`
  - `SEAL_OR_STAMP`: Box R=`0.493`, mAP50=`0.634` | Mask R=`0.479`, mAP50=`0.588`
  - `LOGO`: Box R=`0.767`, mAP50=`0.844` | Mask R=`0.767`, mAP50=`0.852`

---

## 5. Revised 150-Cumulative-Epoch Training Plan (`mask_ratio=2`)

- **Completed Local V4:** `30` epochs
- **Phase 1 (Google Colab — Public-Only Supplementary):** Up to **`100`** epochs (`patience=20`, `imgsz=960`, `mask_ratio=2`, `batch=8`, `AdamW`, `lr0=0.0005`, `cos_lr=True`, `fliplr=0.0`, `flipud=0.0`, `degrees=3.0`) via `notebooks/ofphil_yolo11s_seg_v5_colab.ipynb`.
- **Phase 2 (Local RTX 3050 — OFPHIL Institutional Domain Adaptation):** Up to **`20`** epochs (`patience=6`, `imgsz=960`, `mask_ratio=2`, `batch=2`, `workers=0`, `amp=True`, `lr0=0.0002`, `cos_lr=True`):
```powershell
.\venv312\Scripts\yolo.exe segment train `
  model=models/pipeline_1/stage_03_element_localization/staging/v5_colab_phase1_best.pt `
  data=data/processed/yolo11s_seg_stage3_v4_sam_expanded/dataset.yaml `
  epochs=20 patience=6 imgsz=960 mask_ratio=2 batch=2 workers=0 amp=True `
  optimizer=AdamW lr0=0.0002 lrf=0.01 cos_lr=True warmup_epochs=2 `
  fliplr=0.0 flipud=0.0 degrees=3.0 mosaic=0.3 close_mosaic=5 seed=42 `
  project=models/pipeline_1/stage_03_element_localization/staging `
  name=yolo11s_seg_v5_ofphil_phase2
```
