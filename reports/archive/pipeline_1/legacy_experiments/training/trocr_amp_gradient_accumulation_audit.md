# TrOCR AMP & Gradient Accumulation Audit

**Date:** 2026-11-30  
**Configuration:** `BS=1`, `grad_accum_steps=8`, `AMP=True`, `lr=5e-6`, `warmup_ratio=0.20`, `epochs=20`.

- **Accumulation Boundaries:** Optimizer updates execute at `step % accum == 0` and on the incomplete final group (`step == len(tr_loader)`), yielding `math.ceil(231 / 8) = 29` updates/epoch.
- **AMP Overflow Safety:** `scaler.unscale_(opt)` → `clip_grad_norm_(1.0)` → `scaler.step(opt)` → `scaler.update()` → conditional `sched.step()` only if `scaler.get_scale() >= old_scale`.
- **Encoder Pooler Warning (`encoder.pooler.dense.weight/bias`):** Verified harmless. `VisionEncoderDecoderModel` feeds `encoder.last_hidden_state` (patch sequence) to decoder cross-attention; `encoder.pooler` is unused in OCR forward/inference and remains frozen.
