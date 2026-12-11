# OFPHIL Repository Cleanup & Structural Organization Report

**Date:** 2026-12-11  
**Mode:** Non-Destructive, Stability-First Cleanup (Zero deletions, zero training, zero dataset regeneration)

---

## 1. Files & Directories Relocated (SHA-256 Verified)

| Old Path | New Canonical Path | Reason |
| :--- | :--- | :--- |
| `mobile_sam.pt` | `models/pretrained/mobile_sam.pt` | Pretrained MobileSAM weights moved from root to canonical `models/pretrained/` |
| `notebooks/ofphil_yolo11s_seg_v5_colab.ipynb` | `notebooks/colab/ofphil_yolo11s_seg_v5_colab.ipynb` | Cloud training notebook moved to canonical `notebooks/colab/` |
| `runs/segment/runs/segment/cpu_val_check_v4` | `reports/pipeline_1/stage_03_element_localization/cpu_val_check_v4` | Flattened nested CPU val check output into `reports/pipeline_1/` |
| `data/raw/yolo_supplementary` | `data/raw/supplementary/yolo` | Raw supplementary YOLO archives moved to canonical `data/raw/supplementary/` |

**Rollback Script:** `scripts/maintenance/rollback_repo_cleanup_20261211.ps1`  
**Migration Manifest:** `reports/system_audit/REPOSITORY_PATH_MIGRATION.csv`  
**Final Structure:** `reports/system_audit/REPOSITORY_FINAL_STRUCTURE.txt`

---

## 2. Preserved Active Directories (Stability-First)

To prevent breaking active manifest paths, backend model loaders, and training checkpoints, the following directories were intentionally preserved in place:
- `data/processed/paddleocr_supplementary/` (`13,011` printed + `4,010` handwritten V4 manifests)
- `data/processed/yolo11s_seg_stage3_v4_sam_expanded/` and `data/processed/yolo11s_seg_stage3_v5_public_supp/` (`753` public images: `901` signatures + `1,181` StaVer genuine stamp masks)
- `runs/segment/models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v4_sam_expanded/` (active V4 `best.pt`)
- `models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/` (active PaddleOCR printed & handwritten checkpoints)
- `backend/`, `frontend/`, `configs/`, `storage/`, `security/`, `venv312/`, `venv_paddle/`, `.env`, `.gitignore`, `tools/`

---

## 3. Dependent References Updated

- `scripts/data_preparation/download_yolo_supplementary.py`
- `scripts/data_preparation/prepare_yolo11s_seg_v5_supp.py`
- `scripts/data_preparation/add_staver_masks_to_v5.py`
- `scripts/data_preparation/ingest_auth_gated_stamps_logos.py`

---

## 4. Post-Cleanup CPU Verification (`REPOSITORY_PATH_VALIDATION.json`)

- **All 13 Critical Path Checks:** **PASS** (`all_passed: true`)
  - Pretrained weights (`mobile_sam.pt`, `yolo11s-seg.pt`): Verified
  - YOLO11s-Seg V4 `best.pt`, V4 YAML, V5 Public YAML, Colab Notebook: Verified
  - PaddleOCR Printed & Handwritten handoff checkpoints, V4 manifests, and `train_paddleocr_specialist_line_v3.py`: Verified
  - Backend (`backend/app/main.py`) and Frontend (`frontend/package.json`): Verified
- **Unresolved References / Remaining Blockers:** None.
