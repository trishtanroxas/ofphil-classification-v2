# FINAL OCR TRAINING READINESS REPORT — TrOCR Handwritten & Printed

**Date:** 2026-12-01  
**Repository:** `ofphil-classification-v2`  
**Target Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,095.5 MB` dedicated VRAM)  
**Execution Mode:** Full readiness audit, leakage repair, and 1-batch GPU smoke tests. **No full 50-epoch training was launched.** Held-out test data remains completely untouched.

---

## 1. Final Readiness Decisions

| Model | Dataset Integrity | Split Leakage (`doc / exact / near`) | Config & Script Trace | 1-Batch GPU Smoke Test | Final Decision |
|---|---|---|---|---|---|
| **TrOCR Handwritten** | **PASS** (`607` crops, `96` docs, `56` groups; `0` missing/corrupt/empty) | **`0 / 0 / 0`** | **PASS** (`50` epochs, `lr=2e-5`, `max_len=64`) | **PASS** (`2,620 MB` peak alloc / `2,698 MB` reserved, `0` OOM) | **GO WITH WARNINGS** |
| **TrOCR Printed** | **PASS** (`9,906` crops, `1,064` docs, `887` groups; `0` missing/corrupt/empty) | **`0 / 0 / 0`** *(repaired from `0 / 16 / 69`)* | **PASS** (`50` epochs, `lr=1.5e-5`, `max_len=64`) | **PASS** (`2,620 MB` peak alloc / `2,708 MB` reserved, `0` OOM) | **GO WITH WARNINGS** |

*(Both models pass all critical checks and real GPU forward/backward/checkpoint smoke tests. Minor non-blocking warnings are documented in Section 4.)*

---

## 2. Dataset Integrity & Split Leakage Verification

All machine-readable audit artifacts are saved in `experiments/reports/pipeline_1_document_processing/trocr_audit/`:
- `handwritten_dataset_audit.json`
- `printed_dataset_audit.json`
- `handwritten_split_leakage_report.json`
- `printed_split_leakage_report.json`
- `effective_config_report.json`
- `training_smoke_test_report.json`

### Summary Table

| Metric | TrOCR Handwritten | TrOCR Printed |
|---|---:|---:|
| Total verified crops | `607` | `9,906` |
| Unique source documents | `96` | `1,064` |
| Unique parent document groups | `56` | `887` |
| Missing / corrupted images | `0` / `0` | `0` / `0` |
| Empty / missing labels | `0` | `0` |
| Non-ASCII labels | `4` | `128` |
| Max label char length | `407` | `174` |
| Labels likely exceeding `max_target_len=64` | `2` | `0` |
| Train / Val / Held-Out Test (crops) | `442` / `104` / `61` | `6,838` / `1,567` / `1,501` |
| Train / Val / Held-Out Test (documents) | `67` / `13` / `16` | `736` / `166` / `162` |
| `cross_split_document_leakage` | **`0`** | **`0`** |
| `cross_split_exact_image_duplicates` | **`0`** | **`0`** |
| `cross_split_near_duplicates` (`EXIF dHash <= 2`) | **`0`** | **`0`** |
| `held_out_test_used_for_selection` | `false` | `false` |

---

## 3. Effective YAML Configuration & Code Trace

Verified end-to-end from `trocr_handwritten.yaml` / `trocr_printed.yaml` → `train_trocr_*.py` → `trocr_common.py:run_trocr_training()`:

| Parameter | Handwritten | Printed | Verified Used in Training Loop |
|---|---:|---:|---|
| `model_id` | `microsoft/trocr-base-handwritten` | `microsoft/trocr-base-printed` | Yes (`from_pretrained`) |
| `freeze_encoder` | `true` | `true` | Yes (`model.encoder` frozen; `247.3M / 333.9M` trainable) |
| `epochs` | `50` | `50` | Yes (`max_epochs`) |
| `learning_rate` | `2e-5` | `1.5e-5` | Yes (`AdamW`) |
| `batch_size` / `grad_accum_steps` | `1` / `8` | `1` / `8` | Yes (effective BS = `8`) |
| `weight_decay` | `0.01` | `0.01` | Yes (`AdamW`) |
| `warmup_ratio` | `0.10` | `0.10` | Yes (`get_linear_schedule_with_warmup`) |
| `early_stopping_patience` | `10` | `10` | Yes (`val_char_acc_pct`) |
| `max_target_len` | `64` | `64` | Yes (`tokenizer` truncation + `model.generate`) |
| `mixed_precision` | `true` | `true` | Yes (`autocast` + `GradScaler` + safe `sched.step()`) |
| `label_padding_mask` | `-100` | `-100` | Yes (`TrOCRCropDataset.__getitem__`) |
| `gradient_checkpointing` | Enabled | Enabled | Yes (`model.decoder.gradient_checkpointing_enable()`) |
| `checkpoint_dir` | `stage2_trocr_handwritten` | `stage2_trocr_printed` | Isolated per model |

---

## 4. Detailed Findings & Corrections

### Finding 1 — Cross-Split `_p_`/`_s_` Counterpart & Duplicate Image Leakage (**CRITICAL — FIXED**)
- **File:** `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py` (`split_by_document`)
- **Evidence:** Original `split_by_document()` split by exact `file_name`, leaking `78` `_p_`/`_s_` pairs in Printed and `17` in Handwritten. Even after stem grouping, Printed still had `16` cross-split exact SHA-256 duplicates and `69` EXIF `dHash <= 2` near-duplicates across different synthetic filenames (e.g., `elec_f_001.png` vs `elec_f_020.png`).
- **Correction Performed:** Replaced `split_by_document()` with Union-Find connected-component grouping over `(_p_/_s_ parent stem, exact SHA-256, EXIF dHash <= 2)`.
- **Verification Result:** **PASS** — `0 / 0 / 0` leakage confirmed on both Handwritten and Printed.

### Finding 2 — Suboptimal TrOCR Hyperparameters (**MEDIUM — FIXED**)
- **Files:** `experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml`, `trocr_printed.yaml`
- **Evidence:** Prior config used `epochs=20`, `lr=5e-6` (too low for decoder-only fine-tuning), `patience=5`, `weight_decay=1e-4`, `max_target_len=48`.
- **Correction Performed:** Updated to `epochs=50`, `lr=2e-5` (Handwritten) / `1.5e-5` (Printed), `patience=10`, `weight_decay=0.01`, `warmup_ratio=0.10`, `max_target_len=64`, `split_by=parent_document_stem`.
- **Verification Result:** **PASS** — Verified via `--dry-run` and 1-batch GPU smoke test.

### Finding 3 — Non-Blocking Operational Warnings (**LOW — DOCUMENTED**)
- **File:** `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py` (`run_trocr_training`)
- **Evidence:**
  1. `training_history.json` is written at the end of training rather than flushed after each epoch.
  2. No CLI `--resume` flag is implemented (though `best_model/` is saved via `save_pretrained` and verified reloadable).
  3. Per-epoch validation generation caps `eval_rows` at `128` samples for Printed (`1,567` total val crops) for speed; full validation/test evaluation is performed via `evaluate_trocr.py`.
  4. `2` Handwritten labels exceed `max_target_len=64` (multi-line paragraph crops documented in `multiline_bbox_record_level_review.md`).

---

## 5. Modified & Created Files

### Modified
- `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py`
- `experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml`
- `experiments/configs/pipeline_1_document_processing/trocr_printed.yaml`

### Created
- `experiments/reports/pipeline_1_document_processing/trocr_audit/TROCR_TRAINING_READINESS_REPORT.md`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/handwritten_dataset_audit.json`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/printed_dataset_audit.json`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/handwritten_split_leakage_report.json`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/printed_split_leakage_report.json`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/effective_config_report.json`
- `experiments/reports/pipeline_1_document_processing/trocr_audit/training_smoke_test_report.json`

---

## 6. Exact Training Commands (Awaiting Explicit Approval)

```powershell
# 1. TrOCR Handwritten (50 epochs, RTX 3050 4 GB VRAM verified)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\ocr\train_trocr_handwritten.py

# 2. TrOCR Printed (50 epochs, RTX 3050 4 GB VRAM verified)
.\venv312\Scripts\python.exe experiments\scripts\pipeline_1_document_processing\ocr\train_trocr_printed.py
```

**Held-Out Test Confirmation:** The held-out test sets (`61` Handwritten crops / `1,501` Printed crops) were never used for gradient updates, hyperparameter tuning, early stopping, or checkpoint selection.
