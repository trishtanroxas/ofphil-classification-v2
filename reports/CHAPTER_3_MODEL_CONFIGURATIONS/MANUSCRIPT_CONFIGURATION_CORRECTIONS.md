# Chapter 3 Manuscript Configuration Corrections Matrix

| Model | Manuscript Claim | Actual Verified Value | Status | Required Action |
|---|---|---|---|---|
| **ResNet-50** | `max_epochs = 20` | `10` epochs (`final_v6_jpeg95_10ep`; `20` was `final_v3`) | **OUTDATED** | Update to `10` epochs for `final_v6_jpeg95_10ep`. |
| **Stage 4A EfficientNetV2-S** | `v8_clean_imagenet` is active; `max_epochs = 30` | `optionC2_v6_rrc_crop_20ep` is `FROZEN_OFFICIAL_STAGE4A` (`max_epochs=20`, `best_ep=2`, `temp=1.35`, `thr=0.28`); `v8` is staging (`thr=0.66`) | **INCORRECT / OUTDATED** | Specify `optionC2_v6` as frozen official and `v8` as staging; update epochs to `20`. |
| **Stage 2 Handwritten OCR** | Fine-tuned handwritten PaddleOCR | Official pretrained `en_PP-OCRv5_mobile_rec` (fine-tuned HW runs discontinued) | **VERIFIED CORRECTION** | Clearly separate fine-tuned Printed V4 from official pretrained Handwritten. |
| **Stage 4B V3** | `90.97%` element manipulation accuracy | Preliminary experimental result on V3 dataset with `20.15%` non-element contamination | **CAVEAT REQUIRED** | Label as experimental/advisory and disclose V3 semantic contamination. |
