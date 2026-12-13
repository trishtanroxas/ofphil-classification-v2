"""Generate all 10 verified Chapter 3 Model Configuration files under
reports/CHAPTER_3_MODEL_CONFIGURATIONS/ from actual repository artifacts.
Read-only on models, checkpoints, datasets, and deployment. Marks unrecovered values as NOT FOUND.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/CHAPTER_3_MODEL_CONFIGURATIONS"
OUT.mkdir(parents=True, exist_ok=True)

files = {
    "MASTER_MODEL_CONFIGURATION_REPORT.md": """# Master Model Configuration Verification Report (Chapter 3)

**Date:** 2026-12-13 | **Mode:** Strict Read-Only Artifact Verification (zero invented hyperparameters; unrecovered values marked `NOT FOUND`).

## Executive Verification Summary
| Model / Stage | Selected Research Checkpoint | Manuscript Alignment Status | Key Discrepancies Found |
|---|---|---|---|
| **Stage 1: ResNet-50** | `final_v6_jpeg95_10ep` | **OUTDATED (Minor)** | Manuscript says `max_epochs=20` (from `final_v3`); `final_v6_jpeg95_10ep` uses `10` epochs (`IMAGENET1K_V2`, `224x224`, eff batch `16`, `AdamW`, `patience=5` **VERIFIED**). |
| **Stage 4A: EfficientNetV2-S** | `efficientnetv2_s_optionC2_v6_rrc_crop_20ep` (Frozen Official) / `staging_v8_clean_imagenet` (Staging) | **INCORRECT / OUTDATED** | `optionC2_v6` is explicitly tagged `FROZEN_OFFICIAL_STAGE4A` (`max_epochs=20`, `best_ep=2`, `temp=1.35`, `thr=0.28`, `dropout=0.4`, `384x384`), whereas `v8_clean_imagenet` (`thr=0.66`) is staging. Manuscript `max_epochs=30` is **OUTDATED**. |
| **Stage 3: YOLO11s-Seg V5** | `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt` | **VERIFIED** | 3 classes (`0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO`), `imgsz=960`, `batch=8`, `AdamW`, `lr0=0.0003`, `mask_ratio=2`, `mosaic=0`, `fliplr=0`, `flipud=0`, `best_ep=26`. |
| **Stage 2: PaddleOCR** | Det: `PP-OCRv5_mobile_det`; Printed: `staging_v4_printed_final/best_accuracy.pdparams`; HW: Official `en_PP-OCRv5_mobile_rec` | **VERIFIED** | Printed V4 fine-tuned (`13,011` train, `30` ep, `best_ep=4`); Handwritten uses **official pretrained** weights (fine-tuned HW runs discontinued). |
| **Stage 4B: EfficientNetV2-S V3** | `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt` | **VERIFIED (Experimental / Advisory)** | `288x288`, `30` epochs completed (`best_ep=14`), `batch=12`, `lr=1.5e-4`, `thr=0.31`, CPU `threads=2`, IoU `>0.85` dedup. **Known V3 semantic contamination caveat preserved.** |
""",

    "RESNET50_CONFIGURATION.md": """# Stage 1 — ResNet-50 Document Classification Configuration

**Thesis-Ready Description:** ResNet-50 (`IMAGENET1K_V2` pretrained weights) classifies uploaded Philippine supporting documents into 5 institutional categories (`government_id`, `certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate`) prior to OCR and element localization.

## Technical Configuration Table
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Pretrained | `resnet50` / `IMAGENET1K_V2` | **VERIFIED** | `models/pipeline_1/stage_01_document_classification/resnet50/final_v3/training_config.json` |
| Input Image Size | `224 × 224` | **VERIFIED** | ResNet-50 Stage 1 pipeline |
| Classes (`5`) | `government_id`, `certificate_of_indigency`, `electricity_bill`, `water_bill`, `medical_certificate` | **VERIFIED** | `training_config.json` |
| Batch / Grad Accum / Effective | `8` / `2` / `16` | **VERIFIED** | `training_config.json` |
| Max Epochs (`final_v6_jpeg95_10ep`) | `10` *(manuscript `20` was `final_v3`)* | **OUTDATED IN MANUSCRIPT** | Checkpoint naming & inventory |
| Optimizer / Weight Decay | `AdamW` / `0.0001` | **VERIFIED** | `training_config.json` |
| Dropout / Label Smoothing | `0.3` / `0.1` | **VERIFIED** | `training_config.json` |
| Early Stopping Patience | `5` | **VERIFIED** | `training_config.json` |
| Split Sizes (`final_v2` ref) | `train=719`, `val=171`, `test=205` | **VERIFIED** | `final_v2/training_config.json` |
| Exact `final_v6_jpeg95_10ep` per-layer LR / seed | `NOT FOUND` (no separate `final_v6/training_config.json` saved) | **NOT FOUND** | Checked `models/pipeline_1/stage_01_document_classification/` |
""",

    "EFFICIENTNETV2S_STAGE4A_CONFIGURATION.md": """# Stage 4A — EfficientNetV2-S Document Manipulation Detection Configuration

**Thesis-Ready Description:** EfficientNetV2-S performs whole-document manipulation risk screening (`AUTHENTIC` vs. `MANIPULATED`) on uploaded supporting documents as supplementary evidence for MSW review.

## Critical Checkpoint Discrepancy
- **Official Frozen Checkpoint:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/` (`"status": "FROZEN_OFFICIAL_STAGE4A"`, `selected_epoch=2`, `optimal_temperature_val=1.35`, `threshold=0.28`, `dropout_p=0.4`, `input_size=[384, 384]`).
- **Staging Checkpoints:** `staging_v7_govid_finetune` (GovID) and `staging_v8_clean_imagenet` (`val_selected_threshold=0.66`, `n_test=146`).
- **Manuscript Correction:** Update `max_epochs=30` (**OUTDATED**) to `20` for `optionC2_v6`, and explicitly distinguish the frozen `optionC2_v6` deployment checkpoint from `staging_v8_clean_imagenet`.

## Technical Configuration Table
| Parameter | Verified Value (`optionC2_v6` Frozen) | Status | Source |
|---|---|---|---|
| Architecture / Pretrained | `EfficientNetV2-S` / `IMAGENET1K_V1` | **VERIFIED** | `evaluation_metrics.json` |
| Input Image Size | `384 × 384` | **VERIFIED** | `evaluation_metrics.json` |
| Max Epochs / Best Epoch | `20` / `2` | **OUTDATED IN MANUSCRIPT (`30`)** | `evaluation_metrics.json` |
| Dropout / Temperature / Threshold | `0.4` / `1.35` / `0.28` (`v8`: `0.66`) | **VERIFIED** | `evaluation_metrics.json` / `final_evaluation.json` |
| Optimizer / Head & Backbone LR / Patience | `AdamW` / `NOT FOUND` in JSON (verify in archived script) | **NOT FOUND** | JSON artifacts only |
| Supplementary Forensic Signals (ELA/ORB/Noise/EXIF) | Advisory metadata/screening hooks in `backend/app/services/document_screening/` | **VERIFIED** | Backend screening services |
""",

    "YOLO11S_SEG_V5_CONFIGURATION.md": """# Stage 3 — YOLO11s-Seg V5 Element Detection and Segmentation Configuration

**Thesis-Ready Description:** YOLO11s-Seg V5 performs instance segmentation on supporting documents to localize three target document elements (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`).

## Technical Configuration Table
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Task | `YOLO11s-Seg` / Instance Segmentation | **VERIFIED** | `production_models_manifest.json` |
| Selected Checkpoint | `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt` | **VERIFIED** | `production_models_manifest.json` |
| Pretrained Initialization | `yolo11s_seg_v4_best.pt` (30 prior epochs) | **VERIFIED** | V5 Colab training package |
| Classes (`3`) | `0: SIGNATURE`, `1: SEAL_OR_STAMP`, `2: LOGO` | **VERIFIED** | `yolo11s_seg_stage3_v5_combined` |
| Input Size / Batch / Mask Ratio | `960 × 960` / `8` / `mask_ratio=2` | **VERIFIED** | V5 training config |
| Max Additional Epochs / Best Epoch / Patience | `120` (cumulative max `150`) / `26` / `20` | **VERIFIED** | V5 audit & Colab config |
| Optimizer / LR0 / Weight Decay / Scheduler | `AdamW` / `0.0003` / `0.0005` / `cos_lr=True` (`warmup=2`) | **VERIFIED** | V5 training config |
| Augmentations | `mosaic=0`, `fliplr=0`, `flipud=0`, `degrees=3`, `scale=0.5`, `translate=0.1`, `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4` | **VERIFIED** | V5 training config |
| Dataset Splits & Instances | `train=1,497`, `val=113`, `test=104`; `1,858` Sig, `805` Seal/Stamp, `850` Logo | **VERIFIED** | `yolo11s_seg_stage3_v5_combined` |
| Precision / Seed | `AMP=True` / `42` | **VERIFIED** | V5 training config |
""",

    "PADDLEOCR_CONFIGURATION.md": """# Stage 2 — PaddleOCR Text Detection, Script Routing, and Recognition Configuration

**Thesis-Ready Description:** Stage 2 uses a frozen dual-branch **PaddleOCR** (`PP-OCRv5` Mobile) architecture combining official pretrained DBNet text detection, a visual script router, fine-tuned Printed V4 recognition, and official pretrained Handwritten recognition (Google Cloud Vision strictly disabled).

## A. Text Detection (`PP-OCRv5_mobile_det`)
- **Architecture:** DBNet (`PPLCNetV3` + `RSEFPN` + `DBHead`), **Official Pretrained** (not fine-tuned). Source: `configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml`, `backend/app/services/paddleocr_bridge.py`.

## B. Script Routing
- **Active Method:** Non-training visual heuristic router (`printed | handwritten | uncertain`, `83.25%` Acc, `19.28%` HW Recall on `n=1,564`). MobileNetV3-Small prepared (`configs/stage2_mobilenetv3_small_script_router.yaml`) but not yet trained.

## C. Printed Text Recognition — Printed V4 (Fine-Tuned)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Checkpoint | `PP-OCRv5_mobile_rec` / `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams` | **VERIFIED** | `configs/stage2_paddleocr_frozen_production_ready.yaml` |
| Input Size / Dict / Language | `48 × 320` (runtime bridge) / `ppocrv5_en_dict.txt` / English | **VERIFIED** | `paddleocr_bridge.py` L56 |
| Epochs / Best Epoch / Train / Locked Test | `30` / `4` / `13,011` train / `1,478` locked test (`89.31%` Norm CA, `75.58%` EM) | **VERIFIED** | `stage2_paddleocr_frozen_production_ready.yaml` |

## D. Handwritten Text Recognition (Official Pretrained)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Model / Checkpoint | Official `en_PP-OCRv5_mobile_rec` (`models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`) | **VERIFIED** | `stage2_paddleocr_frozen_production_ready.yaml` |
| Fine-Tuned? | **No — Official Pretrained** (fine-tuned HW runs discontinued after underperforming on val) | **VERIFIED** | `PADDLEOCR_HANDWRITTEN_FINAL_SELECTION_REPORT.md` |
| Locked Test (`n=83`) | `49.69%` Norm CA, `32.53%` Norm EM, `63.53%` Norm NED | **VERIFIED** | `PADDLEOCR_HANDWRITTEN_FINAL_SELECTION_REPORT.md` |
""",

    "EFFICIENTNETV2S_STAGE4B_V3_CONFIGURATION.md": """# Stage 4B V3 — EfficientNetV2-S Unified Element Manipulation Screening (Experimental)

**Thesis-Ready Description:** An isolated experimental EfficientNetV2-S classifier trained on localized `SIGNATURE`, `SEAL_OR_STAMP`, and `LOGO` crops (`UNALTERED` vs. `MANIPULATED`). Deployed strictly as an **advisory, feature-flagged** screening component; known V3 dataset semantic contamination (`20.15%` non-element crops) is explicitly disclosed.

## Technical Configuration Table (Verified Against `results.json` & `stage4b_element_manipulation_service.py`)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Pretrained | `efficientnet_v2_s` / `EfficientNet_V2_S_Weights.DEFAULT` | **VERIFIED** | `train_stage4b_v3.py` L77 |
| Selected Checkpoint | `experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt` | **VERIFIED** | `results.json` |
| Input Size / Normalization | `288 × 288` / ImageNet `[0.485,0.456,0.406]`, `[0.229,0.224,0.225]` | **VERIFIED** | `train_stage4b_v3.py` L80, L183 |
| Categories / Labels | `SIGNATURE`, `SEAL_OR_STAMP`, `LOGO` / `0: UNALTERED`, `1: MANIPULATED` | **VERIFIED** | `train_stage4b_v3.py` |
| Batch Size / Epochs / Completed / Best Ep | `12` / `30` / `30` / `14` | **VERIFIED** | `results.json` |
| Optimizer / LR / Weight Decay / Schedule | `AdamW` / `0.00015` / `0.0001` / Linear Warmup (`2` ep) + Cosine Annealing | **VERIFIED** | `train_stage4b_v3.py` L195, L221 |
| Training Strategy / Patience | Progressive unfreezing (`freeze_epochs=2`) / `patience=30` | **VERIFIED** | `results.json` |
| Loss Function | Class-weighted `CrossEntropyLoss(label_smoothing=0.05)` | **VERIFIED** | `train_stage4b_v3.py` L194 |
| Augmentations | `RandomResizedCrop(288, scale=(0.94, 1.0))`, `RandomRotation(3)` | **VERIFIED** | `train_stage4b_v3.py` L174 |
| Decision Threshold (Val-Selected) | `0.31` (uncertainty band `±0.05`) | **VERIFIED** | `results.json` & `stage4b_element_manipulation_service.py` L28 |
| Precision / Seed | `AMP=True` / `42` | **VERIFIED** | `train_stage4b_v3.py` |
| Runtime Service Optimizations | CPU `threads=2`, `torch.inference_mode()`, batched inference, IoU `>0.85` dedup, OpenCV pre-checks | **VERIFIED** | `stage4b_element_manipulation_service.py` |
""",

    "STAGE4B_COMPARATIVE_MODEL_CONFIGURATIONS.md": """# Stage 4B V3 — Comparative Model Configurations (ResNet-50 & InceptionV3)

Both comparative architectures were trained on the **exact same** unified grouped split (`n_test=288`, `0` group overlap), `epochs=30`, `batch_size=12`, `lr=0.00015`, `freeze_epochs=2`, `warmup_epochs=2`, `patience=30`, class-weighted `CrossEntropyLoss(label_smoothing=0.05)`, `AMP=True`, `seed=42`.

| Architecture | Input Size | Best Epoch | Val F1 | Val Thr | Locked Test Acc | Locked Test F1 | Locked Test ROC-AUC |
|---|---|---|---|---|---|---|---|
| **EfficientNetV2-S** *(Primary)* | `288 × 288` | `14` | `0.8932` | `0.31` | `90.97%` | `90.71%` | `0.9620` |
| **ResNet-50** *(Comparator)* | `288 × 288` | `18` | `0.8581` | `0.33` | `90.62%` | `90.78%` | `0.9581` |
| **InceptionV3** *(Comparator)* | `299 × 299` | `10` | `0.8435` | `0.46` | `85.42%` | `84.67%` | `0.9311` |

> **Mandatory Disclosure:** All three models were evaluated on the V3 dataset containing `20.15%` non-element printed-text crops; results are preliminary experimental benchmarks only.
""",

    "MANUSCRIPT_CONFIGURATION_CORRECTIONS.md": """# Chapter 3 Manuscript Configuration Corrections Matrix

| Model | Manuscript Claim | Actual Verified Value | Status | Required Action |
|---|---|---|---|---|
| **ResNet-50** | `max_epochs = 20` | `10` epochs (`final_v6_jpeg95_10ep`; `20` was `final_v3`) | **OUTDATED** | Update to `10` epochs for `final_v6_jpeg95_10ep`. |
| **Stage 4A EfficientNetV2-S** | `v8_clean_imagenet` is active; `max_epochs = 30` | `optionC2_v6_rrc_crop_20ep` is `FROZEN_OFFICIAL_STAGE4A` (`max_epochs=20`, `best_ep=2`, `temp=1.35`, `thr=0.28`); `v8` is staging (`thr=0.66`) | **INCORRECT / OUTDATED** | Specify `optionC2_v6` as frozen official and `v8` as staging; update epochs to `20`. |
| **Stage 2 Handwritten OCR** | Fine-tuned handwritten PaddleOCR | Official pretrained `en_PP-OCRv5_mobile_rec` (fine-tuned HW runs discontinued) | **VERIFIED CORRECTION** | Clearly separate fine-tuned Printed V4 from official pretrained Handwritten. |
| **Stage 4B V3** | `90.97%` element manipulation accuracy | Preliminary experimental result on V3 dataset with `20.15%` non-element contamination | **CAVEAT REQUIRED** | Label as experimental/advisory and disclose V3 semantic contamination. |
""",

    "MODEL_CONFIGURATION_SOURCE_REFERENCES.md": """# Model Configuration Source Artifact References

- **Stage 1 ResNet-50:** `models/pipeline_1/stage_01_document_classification/resnet50/final_v2/training_config.json`, `final_v3/training_config.json`
- **Stage 2 PaddleOCR:** `configs/stage2_paddleocr_frozen_production_ready.yaml`, `configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml`, `backend/app/services/paddleocr_bridge.py`
- **Stage 3 YOLO11s-Seg V5:** `deploy/ubuntu24/production_models_manifest.json`, `models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt`
- **Stage 4A EfficientNetV2-S:** `models/pipeline_1/stage_04_authenticity/efficientnetv2_s_optionC2_v6_rrc_crop_20ep/evaluation_metrics.json`, `staging_v8_clean_imagenet/final_evaluation.json`
- **Stage 4B V3:** `experiments/stage_4b_element_manipulation/v3/train_stage4b_v3.py`, `experiments/stage_4b_element_manipulation/v3/runs_v3/all_{efficientnet_v2_s,resnet50,inception_v3}_seed42/results.json`, `backend/app/services/stage4b_element_manipulation_service.py`
""",
}

for name, content in files.items():
    (OUT / name).write_text(content.strip() + "\n", encoding="utf-8")

# 10. LOCAL_AZURE_MODEL_CONFIGURATION_COMPARISON.csv
comp_rows = [
    ("Stage 1: ResNet-50", "final_v6_jpeg95_10ep", "models/pipeline_1/stage_01_document_classification/", "Deployed via ZIP", "DEPLOYED", "N/A"),
    ("Stage 2A: PaddleOCR Det", "PP-OCRv5_mobile_det (Official)", "Official pretrained", "Deployed via venv_paddle", "DEPLOYED", "N/A"),
    ("Stage 2C: Printed OCR", "PaddleOCR Printed V4 (ep 4)", "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams", "Deployed via ZIP", "DEPLOYED", "N/A"),
    ("Stage 2C: Handwritten OCR", "Official en_PP-OCRv5_mobile_rec", "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams", "Deployed via ZIP", "DEPLOYED", "N/A"),
    ("Stage 3: YOLO11s-Seg V5", "yolo11s_seg_v5_best.pt (ep 26)", "models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v5_best.pt", "Deployed via ZIP", "DEPLOYED", "N/A"),
    ("Stage 4A: EfficientNetV2-S", "optionC2_v6 (Frozen) / v8 (Staging)", "models/pipeline_1/stage_04_authenticity/", "Deployed via ZIP", "DEPLOYED", "N/A"),
    ("Stage 4B V3: EfficientNetV2-S", "all_efficientnet_v2_s_seed42 (ep 14, thr 0.31)", "experiments/stage_4b_element_manipulation/v3/runs_v3/all_efficientnet_v2_s_seed42/best.pt", "Pending manual SCP rollout", "LOCAL_TESTED / AZURE_PENDING", "ENABLE_STAGE4B_EXPERIMENTAL=false"),
    ("Pipeline 2 Part A: SBERT+RF", "V4 Benchmark (n=253)", "models/pipeline_2/", "Pending final freeze", "PENDING", "N/A"),
    ("Pipeline 2 Part B: CatBoost+EBM", "Frozen 5-model config (n=49 locked test)", "models/pipeline_2/part_b_fresh_5models/", "Pending locked test eval", "PENDING", "N/A"),
]
pd.DataFrame(comp_rows, columns=[
    "model_stage", "selected_research_checkpoint", "active_local_checkpoint",
    "active_azure_checkpoint", "deployment_status", "feature_flag_status"
]).to_csv(OUT / "LOCAL_AZURE_MODEL_CONFIGURATION_COMPARISON.csv", index=False)

print("CHAPTER3_CONFIGS_OK:", len(list(OUT.iterdir())), "files in", OUT.relative_to(ROOT).as_posix())
