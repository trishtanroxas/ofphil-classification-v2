# OFPHIL Consolidated Model Comparison Inventory (Pipeline 1 & Pipeline 2)

**Date:** 2026-12-12  
**Mode:** Read-Only Repository-Wide Audit *(zero training launched; zero checkpoints modified; zero metrics fabricated)*

---

## Executive Summary Matrix

| Pipeline / Stage | Selected Current Model | Alternative Models Discovered | Comparison Status |
|---|---|---|---|
| **P1 Stage 1: Doc Classification** | ResNet-50 (`final_v6_jpeg95_10ep`) | ResNet-50 ablations (`v2`, `v3`, `v4_jpeg95`, `v5_balanced`, `archive_c8`), EdgeNeXt-XXS (metadata only, untrained) | **`READY FOR COMPARISON`** *(ResNet-50 ablations)* / **`NO EXISTING RESULTS`** *(non-ResNet classifiers)* |
| **P1 Stage 2A: Text Detection** | `PP-OCRv5_mobile_det` (DBNet) | None evaluated on full-doc GT (`baseline_960` vs. `optimized_960`/`1280` prepared) | **`NO EXISTING RESULTS`** *(pending 30-val / 30-test human polygon GT)* |
| **P1 Stage 2B: Script Routing** | MobileNetV3-Small *(prepared, not yet trained)* | Non-training visual heuristic router (`83.25%` Acc, `19.28%` HW Rec, `10.88%` HW F1 on `n=1,564`) | **`RETRAINING REQUIRED`** *(MobileNetV3-Small ready for manual launch)* |
| **P1 Stage 2C: Text Recognition** | Printed: PaddleOCR V4 (`89.31%` CA, `75.58%` EM)<br>Handwritten: Official `en_PP-OCRv5_mobile_rec` (`49.69%` CA, `32.53%` EM) | Handoff V7 Printed (`85.38%` CA, `59.47%` EM), Official Pretrained Printed (`88.90%` CA, `70.37%` EM), Handwritten V4 Run3 (`38.38%` val CA) & FP32 (`33.60%` val CA), Historical TrOCR figure (`stage2_trocr_comparison.png`) | **`READY FOR COMPARISON`** *(PaddleOCR variants)* / **`RE-EVALUATION ONLY`** *(TrOCR if re-scored on locked 1,561)* |
| **P1 Stage 3: Element Localization** | YOLO11s-Seg V5 (`76.79%` Box mAP50, `74.87%` Mask mAP50 on `n=113` val) | YOLO11s-Seg V6 (`74.18%` Box / `73.26%` Mask mAP50), YOLO11n V2–V5 (`73.29%` Box mAP50 on V5 test), YOLOv8s-Seg V1 (ckpt present), Mask R-CNN ResNet-50-FPN (`47.3%` Sig F1, `20.0%` Seal F1 on `n=35` legacy test) | **`READY FOR COMPARISON`** *(V5 vs. V6)* / **`RE-EVALUATION ONLY`** *(YOLOv8s-Seg & YOLO11n on V6 val/test)* / **`RETRAINING REQUIRED`** *(Mask R-CNN weak-box legacy split)* |
| **P1 Stage 4: Manipulation Detection** | EfficientNetV2-S (`v8_clean_imagenet` / `optionC2_v6_rrc`) | EfficientNetV2-S ablations (`v3`, `v4`, `v4_mitigated`, `v5_direct_q95`, `v7_govid_finetune`), InceptionV3 Stage 4B Signature | **`READY FOR COMPARISON`** *(EfficientNetV2-S ablations)* / **`NO EXISTING RESULTS`** *(other CNN/ViT backbones on identical split)* |
| **P2 Part A: Interview Assessment** | SBERT + 4-Feature Random Forest (`84.19%` Acc, `84.17%` Macro F1, `0.9237` ROC-AUC on `n=253` locked test) | Part A V4 3-way (`part_a_v4_separate_3way_metrics.json`), Part A V5 diagnostics | **`READY FOR COMPARISON`** *(Part A versions)* / **`NO EXISTING RESULTS`** *(Logistic Regression standalone on `n=253`)* |
| **P2 Part B: Eligibility Classifier** | 16-Feature CatBoost + EBM Equal Soft-Voting Ensemble (dev 10-fold OOF: `96.99%` Acc, `97.25%` F1, `0.9839` ROC-AUC) | CatBoost standalone (`96.39%` Acc, `96.72%` F1), EBM standalone (`96.99%` Acc, `97.25%` F1, `0.9884` ROC-AUC), Unbalanced vs. SMOTENC (`smotenc_dev_benchmark.json`), Legacy `eligibility_model_report.md` (310-row cohort) | **`READY FOR COMPARISON`** *(CatBoost vs. EBM vs. Soft-Voting & SMOTENC)* / **`NO EXISTING RESULTS`** *(XGBoost / RF / LR on 16-feature MSW-confirmed split)* |

---

## Detailed Model Comparison Findings

### Pipeline 1
1. **Stage 1 (Document Classification):**
   - **Recorded Results:** ResNet-50 progression (`archive_c8`, `final_v2`, `final_v3`, `final_v4_jpeg95`, `final_v5_jpeg95_balanced`, `final_v6_jpeg95_10ep`) with checkpoints in `models/pipeline_1/stage_01_document_classification/resnet50/` and `models/archive/pipeline_1/resnet50/`.
   - **Alternative Architecture:** `models/archive/edgedoc/edgenext_xxs_metadata.json` is an ImageNet metadata stub only (no trained OFPHIL checkpoint or evaluation).
   - **Status:** ResNet-50 ablations **`READY FOR COMPARISON`**; alternative backbones **`NO EXISTING RESULTS`**.
2. **Stage 2 (Text Detection, Script Routing, Text Recognition):**
   - **Text Detection:** `PP-OCRv5_mobile_det` (DBNet) has no full-document GT metrics yet (`30-val` / `30-test` human annotation templates ready) → **`NO EXISTING RESULTS`**.
   - **Script Routing:** Non-training visual heuristic evaluated on `n=1,564` (`83.25%` Acc, `19.28%` HW Rec, `10.88%` HW F1); MobileNetV3-Small prepared for manual launch → **`RETRAINING REQUIRED`**.
   - **Text Recognition:** Printed (`n=1,478`: V4 `89.31%` CA / `75.58%` EM vs. Official `88.90%` / `70.37%` vs. Handoff V7 `85.38%` / `59.47%`) and Handwritten (`n=98` val: Official `40.11%` CA / `17.35%` EM vs. V4 Run3 `38.38%` / `14.29%` vs. V4 FP32 `33.60%` / `12.24%`) → **`READY FOR COMPARISON`**. Historical TrOCR comparison figure exists (`reports/defense/defense_final/figures/stage2_trocr_comparison.png`), but not evaluated on the locked 1,561-sample split → **`RE-EVALUATION ONLY`** (if TrOCR weights are re-run on `1,561`).
3. **Stage 3 (Document Element Localization):**
   - **YOLO11s-Seg V5 vs. V6:** Directly comparable on V6 institutional val (`n=113`): V5 `76.79%` Box / `74.87%` Mask mAP50 vs. V6 `74.18%` / `73.26%` → **`READY FOR COMPARISON`**.
   - **YOLO11n (`v2`, `v3`, `v4`, `v5`) & YOLOv8s-Seg (`v1`):** Checkpoints exist in `models/pipeline_1/stage_03_element_localization/yolo/`, but were evaluated on earlier splits (e.g., YOLO11n V5 `73.29%` Box mAP50 on `v5_test_1024.json`). Can be re-evaluated on V6 val/test without retraining → **`RE-EVALUATION ONLY`**.
   - **Mask R-CNN (ResNet-50-FPN):** `models/archive/maskrcnn/training_metrics.json` (`n=35` held-out test, weak rectangular box masks, 2 classes: Signature F1 `47.30%`, Seal F1 `20.00%`; plus `stage3_maskrcnn_3class_metrics.json`). Not directly comparable due to legacy 35-image split and weak box masks → **`RETRAINING REQUIRED`** (or report as historical baseline with explicit split caveat).
4. **Stage 4 (Document Manipulation Detection):**
   - **EfficientNetV2-S Ablations:** Full progression (`v3`, `v4`, `v4_mitigated`, `v5_direct_q95`, `optionC2_v6_rrc`, `v7_govid_finetune`, `v8_clean_imagenet`) in `models/pipeline_1/stage_04_authenticity/` and `models/archive/pipeline_1/efficientnetv2_s/` → **`READY FOR COMPARISON`**.
   - **Alternative Backbones (e.g., ConvNeXt, Swin, ResNet):** **`NO EXISTING RESULTS`** on the clean Stage 4 split.

### Pipeline 2
1. **Part A (Interview Assessment):**
   - **SBERT + 4-Feature RF (`part_a_locked_test_253_metrics.json`):** `n_dev=1,013`, `n_test=253`, `template_family_overlap=0` (note: `pid_overlap=124` documented as cross-template patient reuse), `84.19%` Acc, `84.66%` Bal Acc, `84.17%` Macro F1, `0.9237` ROC-AUC, `0.9338` PR-AUC → **`READY FOR COMPARISON`** across Part A versions (`v4` vs. `v5`). Standalone Logistic Regression on `n=253`: **`NO EXISTING RESULTS`**.
2. **Part B (16-Feature Charity Eligibility Assessment):**
   - **CatBoost vs. EBM vs. Soft-Voting Ensemble (`smotenc_dev_benchmark.json`):** Directly comparable on identical 10-fold `StratifiedGroupKFold` (`n=332` dev, `0` patient leakage): CatBoost `96.39%` Acc / `96.72%` F1 / `0.9656` ROC-AUC; EBM `96.99%` Acc / `97.25%` F1 / `0.9884` ROC-AUC; Equal Soft-Voting Ensemble `96.99%` Acc / `97.25%` F1 / `0.9839` ROC-AUC → **`READY FOR COMPARISON`** *(pending final MSW 244-record label confirmation for locked test evaluation)*.
   - **XGBoost / Random Forest / Logistic Regression on 16-Feature Split:** **`NO EXISTING RESULTS`** (legacy `eligibility_model_report.md` used an older 310-row cohort and is not directly comparable).
