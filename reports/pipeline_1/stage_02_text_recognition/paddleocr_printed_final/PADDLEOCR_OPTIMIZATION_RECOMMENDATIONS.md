# PaddleOCR Printed Text Recognition — Optimization Recommendations

Based on the read-only diagnostic audit (`{'exact_match': 940, 'substitution_or_deletion': 388, 'long_sequence_gt40': 142, 'low_resolution_crop': 10, 'empty_prediction': 1}`):

1. **Extract Fresh Crops from `manifest_printed_v2_clean.csv` (Highest Priority):**
   - Generate verified crops for the 9,686 verified rows in `manifest_printed_v2_clean.csv` after fixing its 14 overlapping `source_document_id` groups so train/val/test are 100% leak-free and aligned with the latest cleaned annotations.
2. **Fix Fine-Tuning Learning Rate & Initialization:**
   - Initialize directly from `en_PP-OCRv5_mobile_rec_pretrained.pdparams` (not from an already-plateaued V4 checkpoint) with a higher initial head LR (`1e-4` -> cosine decay to `1e-6`) and backbone LR (`2e-5` after 3 warmup epochs), rather than `1e-5` / `2e-6` which stalled at Epoch 1.
3. **Address Dominant Error Modes:**
   - **Substitutions/Deletions (388 cases):** Improve crop padding/deskewing and apply mild contrast/sharpening normalization.
   - **Long Sequences > 40 chars (142 cases):** Increase max width or split multi-word lines during detection/cropping to avoid CTC sequence compression.
   - **OOV Characters (0 cases):** Audit ground-truth punctuation/symbols against `en_dict.txt`.
