# Stage 1 — ResNet-50 Document Classification Configuration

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
