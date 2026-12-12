# OFPHIL Pipeline 1 Stage 2 — PaddleOCR Handwritten V4 Repair & Diagnostic Report

**Date:** 2026-12-12  
**Mode:** CPU-Only Diagnosis, Compatibility Gate, and Implementation (Zero training launched; Epoch 1 run preserved untouched)

---

## 1. Root Causes Identified & Fixed

1. **442 vs. 441 NRTR Tensor Mismatch (FIXED — 968/968 Exact Match):**
   - `ppocrv5_en_dict.txt` (`436` chars) + `use_space_char=True` + CTC blank = `438` (`CHAR_NUM=438`, `CKPT_CTC=438`, `CKPT_NRTR=441`).
   - Upstream `MultiHead` adds `+1` internally to `NRTRLabelDecode`, building `[384, 442]` when `441` is passed, which caused the NRTR head to be randomly initialized in the broken Epoch 1 run.
   - **Fix:** Set `Architecture.Head.out_channels_list.NRTRLabelDecode: 440` in `configs/paddleocr_handwritten_v4_optimized.yaml` + fail-fast `968/968` tensor shape gate in `scripts/training/train_paddleocr_handwritten_v4.py`. Verified on CPU: **`968/968` matched (`0` mismatches)**, `CPU_FORWARD_OK: [2, 80, 438]`.
2. **5.31 s/batch DataLoader Bottleneck (FIXED — 33× Speedup):**
   - `IAM` crops (`3,500 / 4,010`) have `median_w = 2,104 px` (`max_w = 3,913 px`) vs. institutional crops (`median_w = 370 px`). Applying `RecConAug` (concatenating two ~2,100-px lines into ~4,200 px) + `RecAug` (CPU TIA elastic distortion) caused `5.8–7.5 s/batch` (`1.1–1.4 samples/s`).
   - **CPU Benchmark Results (`10` batches = `80` images):**
     - `nw=0, with RecConAug/RecAug`: `5.828 s/batch` (`1.4 samples/s`)
     - `nw=2, with RecConAug/RecAug`: `7.542 s/batch` (`1.1 samples/s`)
     - `nw=0, without RecConAug/RecAug`: **`0.240 s/batch` (`33.3 samples/s`)**
     - `nw=2, without RecConAug/RecAug`: **`0.228 s/batch` (`35.2 samples/s` — 33× faster!)**
   - **Fix:** Removed `RecConAug`/`RecAug` TIA distortion while preserving aspect-ratio resizing (`48×640`), `use_shared_memory: false`, `fix_bs: true`, `num_workers: 2`, and `Eval.loader.drop_last: false` (all `98` val crops evaluated).
3. **Functioning Early Stopping (`patience=5`):** Implemented a live early-stopping monitor in `scripts/training/train_paddleocr_handwritten_v4.py` that tracks validation `acc` per epoch and terminates cleanly after `5` non-improving epochs while preserving `best_accuracy.pdparams`.

---

## 2. Baseline vs. Broken Epoch 1 Evaluation (`handwritten_val_ofphil_98_verified.txt`, `n = 98`, CPU)

| Checkpoint | Raw Char Acc | Norm Char Acc | Raw CER | Norm CER | Raw WER | Raw Exact Match | Norm Exact Match | Norm Edit Sim |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `handoff_v7_baseline` | **51.75%** | **51.94%** | **0.4825** | **0.4806** | **0.7895** | **20.41%** | **20.41%** | **48.70%** |
| `v4_ep01_run` *(broken NRTR)* | 48.72% | 48.82% | 0.5128 | 0.5118 | 0.8053 | 19.39% | 19.39% | 45.30% |

*Why Epoch 1 dipped:* Randomly initialized NRTR projection head (`442` vs `441`) + IAM-to-OFPHIL length/domain shift (`87.3%` IAM prose lines vs short OFPHIL fields). After Phase 1 completes with the fixed `968/968` checkpoint, run Phase 2 OFPHIL-only adaptation (`510` institutional crops, `lr=1e-5`).

---

## 3. Deliverables & Exact Manual PowerShell Command

- **Corrected Trainer:** `scripts/training/train_paddleocr_handwritten_v4.py` (`--dry-run` verified)
- **Corrected Config:** `configs/paddleocr_handwritten_v4_optimized.yaml`
- **Compatibility Gate Script:** `scripts/auditing/verify_paddleocr_handwritten_v4_compat.py`
- **Separate Output Directory:** `models/pipeline_1/stage_02_ocr/staging_v4_handwritten_optimized` (preserves `staging_v4_handwritten_final` Epoch 1 run untouched)

```powershell
.\venv_paddle\Scripts\python.exe scripts\training\train_paddleocr_handwritten_v4.py --epochs 30 --patience 5 --batch-size 8 --lr 3e-5
```

**Final Readiness Verdict:** **READY FOR MANUAL EXECUTION** (`968/968` tensors verified, `33×` DataLoader speedup verified, `patience=5` early stopping active, all `98` val crops evaluated).
