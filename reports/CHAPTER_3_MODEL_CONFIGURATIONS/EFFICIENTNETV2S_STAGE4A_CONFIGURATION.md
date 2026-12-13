# Stage 4A — EfficientNetV2-S Document Manipulation Detection Configuration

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
