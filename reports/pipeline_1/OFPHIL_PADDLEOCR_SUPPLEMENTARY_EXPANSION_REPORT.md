# OFPHIL Pipeline 1 — PaddleOCR Supplementary Dataset Expansion & Final Training Package (V4 Corrected)

**Date:** 2026-12-11  
**Mode:** CPU-Only Verification & Packaging (Zero training executed)  
**Launcher:** `scripts/training/train_paddleocr_specialist_line_v3.py` (Native PaddlePaddle 3.0 / PaddleX `TextRecTrainer`)

---

## 1. Corrections Applied

1. **Restored 510 Institutional Handwritten Samples (`4,010` Total):** Replaced the 470-line subset with all `510` eligible institutional handwritten crops (`handwritten_train_expanded.txt`, `0` missing files, `0` OOV chars) + `3,500` IAM lines = **`4,010`** (`handwritten_train_expanded_v4.txt`).
2. **Dictionary & CTC Recognition-Head Verification (`ppocrv5_en_dict.txt` vs `unified_dict.txt`):**
   - `ppocrv5_en_dict.txt` (identical in both `printed/` and `handwritten/` handoff directories): **`436` characters**, no literal space line (`use_space_char: true` appends space -> `437`, plus CTC blank at index 0 -> **`438` CTC classes**).
   - Verified directly against both specialist checkpoints (`best_model.pdparams`, `968` tensors): `head.ctc_head.fc.weight` = **`[120, 438]`** and `head.gtc_head.tgt_word_prj.weight` = **`[384, 441]`**.
   - `unified_dict.txt` (`100` lines) is **incompatible** with the pretrained specialist heads and is **not used**. All `6,000` printed synth, `3,500` IAM handwritten, and `510` institutional handwritten lines have **`0` OOV characters** against `ppocrv5_en_dict.txt` (`use_space_char: true`).
3. **IAM Usage Terms & Attribution:**
   - The `Teklia/IAM-line` HuggingFace Parquet mirror redistributes the FKI IAM Handwriting Database (`train` split only). Public mirror availability does **not** override upstream FKI terms: IAM is restricted to **non-commercial academic research**, requires citing Marti & Bunke (2002), and recommends registering at `https://fki.tic.heia-fr.ch/databases/iam-handwriting-database` to formally accept the FKI license. Source provenance is preserved in `handwritten_supp_provenance.csv`.
4. **Explicit Specialist Checkpoint Initialization:** Both specialists initialize from their existing trained `staging_en_ppocrv5_v7_clean_handoff/{printed,handwritten}/best_model.pdparams` checkpoints (never from scratch).
5. **Path-Normalized Manifests (`0` Missing Files):** Normalized all relative split-line paths (`289` printed train, `56` printed val, `2` handwritten val) to repo-root-relative paths and updated `train_paddleocr_specialist_line_v3.py` (`dataset_dir: str(ROOT)` + per-image existence & CTC-head assertion in `--dry-run`).
6. **CPU-Only Dry-Run Passed:** Both Printed (`13,011` train / `1,475` val, `0` missing) and Handwritten (`4,010` train / `98` val, `0` missing) passed `--dry-run` with exit code `0`.

---

## 2. Final Two-Phase Training Configurations (RTX 3050 4 GB VRAM Safe)

| Specialist | Phase | Train Manifest | Samples | Val Manifest | Init Checkpoint | Epochs | Patience | Batch | LR (AdamW + Cosine) | Weight Decay | AMP |
| :--- | :---: | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Printed** | Phase 1 | `printed_train_expanded_v4.txt` | 13,011 | `printed_val_ofphil_v4_verified.txt` (1,475) | `handoff/printed/best_model.pdparams` | 30 | 5 | 8 | `5e-5` | `1e-4` | Yes |
| **Printed** | Phase 2 | `printed_train_ofphil_v4_verified.txt` | 7,011 | `printed_val_ofphil_v4_verified.txt` (1,475) | `staging_v4_printed_phase1/best_model.pdparams` | 15 | 4 | 8 | `1e-5` | `1e-4` | Yes |
| **Handwritten** | Phase 1 | `handwritten_train_expanded_v4.txt` | 4,010 | `handwritten_val_ofphil_98_verified.txt` (98) | `handoff/handwritten/best_model.pdparams` | 30 | 5 | 4 | `3e-5` | `5e-4` | Yes |
| **Handwritten** | Phase 2 | `handwritten_train_ofphil_510_verified.txt` | 510 | `handwritten_val_ofphil_98_verified.txt` (98) | `staging_v4_handwritten_phase1/best_model.pdparams` | 12 | 4 | 4 | `1e-5` | `5e-4` | Yes |

*Anti-forgetting / domain-mismatch safeguards:* Conservative fine-tuning LRs (`3e-5`/`5e-5` Phase 1 -> `1e-5` Phase 2), higher weight decay (`5e-4`) for handwritten, institutional validation-only checkpoint selection, and mandatory Phase 2 OFPHIL domain adaptation.

---

## 3. Exact Manual PowerShell Commands

> Run sequentially from repo root **only when RTX 3050 GPU VRAM is free**.

### Step 0 — Establish Existing Specialist Validation Baseline (Before Training)
```powershell
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/paddleocr_supplementary/printed_val_ofphil_v4_verified.txt']"

.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt']"
```

### Step 1 — Printed Specialist (Phase 1 -> Phase 2)
```powershell
# Phase 1: Expanded (13,011 samples)
.\venv_paddle\Scripts\python.exe scripts\training\train_paddleocr_specialist_line_v3.py --modality printed --train-manifest data\processed\paddleocr_supplementary\printed_train_expanded_v4.txt --val-manifest data\processed\paddleocr_supplementary\printed_val_ofphil_v4_verified.txt --output-dir models\pipeline_1\stage_02_ocr\staging_v4_printed_phase1 --epochs 30 --patience 5 --batch-size 8 --lr 5e-5

# Phase 2: OFPHIL Domain Adaptation (7,011 institutional samples)
.\venv_paddle\Scripts\python.exe scripts\training\train_paddleocr_specialist_line_v3.py --modality printed --train-manifest data\processed\paddleocr_supplementary\printed_train_ofphil_v4_verified.txt --val-manifest data\processed\paddleocr_supplementary\printed_val_ofphil_v4_verified.txt --init-checkpoint models\pipeline_1\stage_02_ocr\staging_v4_printed_phase1\best_model.pdparams --output-dir models\pipeline_1\stage_02_ocr\staging_v4_printed_phase2 --epochs 15 --patience 4 --batch-size 8 --lr 1e-5
```

### Step 2 — Handwritten Specialist (Phase 1 -> Phase 2)
```powershell
# Phase 1: Expanded (4,010 samples = 510 institutional + 3,500 IAM)
.\venv_paddle\Scripts\python.exe scripts\training\train_paddleocr_specialist_line_v3.py --modality handwritten --train-manifest data\processed\paddleocr_supplementary\handwritten_train_expanded_v4.txt --val-manifest data\processed\paddleocr_supplementary\handwritten_val_ofphil_98_verified.txt --output-dir models\pipeline_1\stage_02_ocr\staging_v4_handwritten_phase1 --epochs 30 --patience 5 --batch-size 4 --lr 3e-5

# Phase 2: OFPHIL Domain Adaptation (510 institutional samples)
.\venv_paddle\Scripts\python.exe scripts\training\train_paddleocr_specialist_line_v3.py --modality handwritten --train-manifest data\processed\paddleocr_supplementary\handwritten_train_ofphil_510_verified.txt --val-manifest data\processed\paddleocr_supplementary\handwritten_val_ofphil_98_verified.txt --init-checkpoint models\pipeline_1\stage_02_ocr\staging_v4_handwritten_phase1\best_model.pdparams --output-dir models\pipeline_1\stage_02_ocr\staging_v4_handwritten_phase2 --epochs 12 --patience 4 --batch-size 4 --lr 1e-5
```

### Step 3 — Export, Fresh Validation & Final Locked-Test Evaluation
```powershell
# Export Inference Models
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\export_model.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.pretrained_model=models/pipeline_1/stage_02_ocr/staging_v4_printed_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/ppocrv5_en_dict.txt -o Global.save_inference_dir=models/pipeline_1/stage_02_ocr/staging_v4_printed_inference
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\export_model.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.pretrained_model=models/pipeline_1/stage_02_ocr/staging_v4_handwritten_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/ppocrv5_en_dict.txt -o Global.save_inference_dir=models/pipeline_1/stage_02_ocr/staging_v4_handwritten_inference

# Fresh Validation Evaluation
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_v4_printed_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/paddleocr_supplementary/printed_val_ofphil_v4_verified.txt']"
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_v4_handwritten_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt']"

# Final Locked-Test Evaluation (Run ONCE after model selection is finalized)
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_v4_printed_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/pipeline_1_paddleocr_line_v3/printed_test_locked.txt']"
.\venv_paddle\Scripts\python.exe tools\PaddleOCR\tools\eval.py -c configs\paddleocr_stage2_line_v3_en_ppocrv5.yaml -o Global.checkpoints=models/pipeline_1/stage_02_ocr/staging_v4_handwritten_phase2/best_model -o Global.character_dict_path=models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/ppocrv5_en_dict.txt -o Eval.dataset.data_dir=. -o Eval.dataset.label_file_list="['data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt']"
```

---

## 4. Remaining Blockers
- **Technical Blockers:** **None.** Both launchers passed CPU dry-run verification with `0` missing images and exact `438`-class CTC head alignment.
- **Compliance Note:** Register at `https://fki.tic.heia-fr.ch/databases/iam-handwriting-database` to formally record FKI IAM academic license acceptance for thesis documentation.
