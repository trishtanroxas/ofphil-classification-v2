# TrOCR Scheduler Fix — Unit Test Report

**Date:** 2026-11-30  
**Command:** `.\venv312\Scripts\pytest.exe tests/test_trocr_scheduler_fix.py -v`  
**Result:** **`5 passed` in `5.59s`**

1. `test_01_optimizer_scheduler_order_no_warning` — **PASSED** (zero PyTorch `lr_scheduler.step()` warnings)
2. `test_02_grad_accum_and_incomplete_final_group` — **PASSED** (`ceil(231/8)=29`, `580` total, `116` warmup)
3. `test_03_amp_skipped_step_does_not_advance_scheduler` — **PASSED**
4. `test_04_warmup_reaches_exact_5e6_peak` — **PASSED** (`max(lr) == 5e-6` at step 116)
5. `test_05_loss_masking_ignores_minus_100` — **PASSED**
