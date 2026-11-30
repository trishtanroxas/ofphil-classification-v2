# TrOCR Loss Configuration Audit

**Date:** 2026-11-30  
**Model:** `VisionEncoderDecoderModel` (`microsoft/trocr-base-handwritten` / `printed`)

- **Label Preparation & Padding Masking:** `TrOCRCropDataset` replaces `processor.tokenizer.pad_token_id` with `-100`.
- **Loss Function (`ForCausalLMLoss`):** Standard autoregressive cross-entropy with `ignore_index=-100` over shifted decoder logits. **Verified appropriate** — no change required.
- **Unit Test:** `test_05_loss_masking_ignores_minus_100` confirmed `-100` positions are completely excluded from loss reduction.
