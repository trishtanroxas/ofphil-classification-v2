# Consolidated Pipeline 1 Dataset Readiness Report (Corrected)

**Audit Date:** 2026-12-08 | **Mode:** CPU-only, read-only verified file inspection (no training started; no datasets modified).

| Component | Dataset / Manifest | Verified Images | Missing / Corrupt | Cross-Split Leakage | Readiness Status |
|---|---|---:|---:|---|---|
| **Stage 1 — ResNet-50** | `data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv` | **1,254 / 1,254** | 0 / 0 | `SHA256=0`, `Group=0`, `dHash<=4: 13` | **READY WITH LIMITATIONS** |
| **Stage 2 — PaddleOCR (Printed)** | `data/processed/pipeline_1_paddleocr_printed` | **9,885** labeled (`10,930` on disk) | 0 / 0 | `SHA256=0`, `SourceGroup=0` | **READY** |
| **Stage 2 — PaddleOCR (Handwritten)** | `data/processed/pipeline_1_paddleocr_handwritten_v1` | **680** labeled (`734` on disk) | 0 / 0 | `SHA256=0`, `SourceGroup=0` | **READY** |
| **Stage 3 — YOLO11n** | `data/processed/pipeline1_final_v2/stage3_yolo11n/images` | **689 / 689** | 0 / 0 | `SHA256=0`, `Stem=0`, `dHash<=4: 2` | **READY WITH LIMITATIONS** |
| **Stage 4 — EfficientNetV2-S** | `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/manifest_locked.csv` | **1,322 / 1,322** | 0 / 0 | `SHA256=0`, `Group=0`, `GovH10=0`, `SuppH4=0` | **READY WITH LIMITATIONS** |

See individual component reports (`01_`–`04_`) and `dataset_audit_raw.json` for full details.
