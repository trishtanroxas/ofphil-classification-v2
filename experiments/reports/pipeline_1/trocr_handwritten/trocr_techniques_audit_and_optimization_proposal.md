# TrOCR Handwritten OCR — Technical Audit & Optimization Proposal

**Date:** 2026-11-30  
**Project:** OFPHIL Pipeline 1 — Stage 2B Handwritten Text Recognition  
**Command Audited:** `python experiments/scripts/pipeline_1_document_processing/run_training.py --stage trocr_handwritten`  
**Hardware Target:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,095.5 MB` dedicated VRAM)  
**Audit Mode:** Strictly read-only. No scripts, configs, datasets, or checkpoints were modified, and no training was launched.

---

## 1. Executive Summary

The current handwritten TrOCR fine-tuning pipeline (`microsoft/trocr-base-handwritten`) exhibits classic **severe small-data overfitting combined with visual-domain distortion**: training loss decreases while validation loss stagnates around `~5.9`, yielding `~17.83%` Character Accuracy (`0.8217` CER, `0.935` WER, `~10%` Exact Match).

Source-code inspection of `trocr_common.py`, `train_trocr_handwritten.py`, and `trocr_handwritten.yaml` alongside a live audit of the `312` verified handwritten crops (`247` train / `30` val / `35` test across `52` documents) reveals **six concrete, evidence-backed bottlenecks**:

1. **Zero Data Augmentation on a Tiny Dataset (`247` train crops / `36` docs):** The decoder memorizes exact training strings while failing to generalize to the `7` unseen validation documents (`30` crops).
2. **Severe Aspect-Ratio Distortion (`W/H` median `3.50`, p95 `10.76`, max `22.51`):** `TrOCRProcessor` stretches wide horizontal handwritten lines directly into `384x384` squares without aspect-ratio-preserving padding, destroying stroke geometry.
3. **Frozen ViT Encoder (`freeze_encoder: true`):** Prevents visual feature adaptation to Philippine medical certificate handwriting, ALL-CAPS clinical notes, form gridlines, and smartphone/photocopy contrast.
4. **Target Sequence Truncation (`max_target_len: 48`):** `25` crops (`8.0%`) exceed `48` characters (up to `407` chars / `69` words), causing silent truncation during training and generation.
5. **Greedy-Only Decoding:** `model.generate(pv, max_new_tokens=max_len)` uses default greedy decoding (`num_beams=1`) with no beam search, no `no_repeat_ngram_size`, no `length_penalty`, and no explicit `eos_token_id` assignment.
6. **VRAM Spillover on 4 GB RTX 3050:** `microsoft/trocr-base-handwritten` peaks at `5,104.30 MB` allocated VRAM (exceeding `4,095.5 MB` dedicated VRAM by `~1.0 GB`).

---

## 2. Current Architecture & Configuration Summary

- **Launcher:** `experiments/scripts/pipeline_1_document_processing/run_training.py` (`STAGES["trocr_handwritten"]`, lines 67–73)
- **Entrypoint:** `experiments/scripts/pipeline_1_document_processing/ocr/train_trocr_handwritten.py` (`main()`, lines 11–34)
- **Core Pipeline:** `experiments/scripts/pipeline_1_document_processing/ocr/trocr_common.py` (`run_trocr_training()`, lines 218–395)
- **Config:** `experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml`
  - `model_id: microsoft/trocr-base-handwritten`
  - `freeze_encoder: true`
  - `epochs: 20`, `batch_size: 1`, `grad_accum_steps: 8` (effective batch size `8`), `early_stopping_patience: 5`
  - `learning_rate: 5e-6`, `weight_decay: 1e-4`, `warmup_ratio: 0.20`, `grad_clip_norm: 1.0`, `mixed_precision: true`, `max_target_len: 48`, `seed: 42`

---

## 3. Comprehensive Technique Audit (Task 1 & Task 2)

Classification legend: **IMPLEMENTED** | **PARTIALLY IMPLEMENTED** | **NOT IMPLEMENTED** | **RECOMMENDED**

### A. TrOCR Architecture
| Technique | Status | Exact Source / Verification |
|---|---|---|
| VisionEncoderDecoder architecture | **IMPLEMENTED** | `trocr_common.py:237` (`VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-handwritten")`) |
| ViT image encoder (patch + positional embeddings) | **IMPLEMENTED** (Frozen) | Inherited from `microsoft/trocr-base-handwritten`; frozen at `trocr_common.py:242-244` (`p.requires_grad = False`) |
| Transformer text decoder + cross-attention + autoregressive generation | **IMPLEMENTED** | Inherited from `microsoft/trocr-base-handwritten` RoBERTa decoder; gradient checkpointing enabled at `trocr_common.py:245-246` |
| Pretrained encoder & decoder weights | **IMPLEMENTED** | Loaded via `from_pretrained(model_id)` at `trocr_common.py:236-237` |

### B. Data Preprocessing
| Technique | Status | Exact Source / Verification |
|---|---|---|
| EXIF orientation & RGB conversion | **IMPLEMENTED** | `trocr_common.py:187-195` (`_crop_pil`: `ImageOps.exif_transpose(im).convert("RGB")`) |
| Image resizing & normalization | **PARTIALLY IMPLEMENTED** | `trocr_common.py:210` (`self.processor(img, return_tensors="pt")`) — resizes directly to `384x384` **without** aspect-ratio-preserving padding |
| Image quality / blur / contrast handling | **NOT IMPLEMENTED** | No contrast normalization, deskewing, or quality filtering in `_crop_pil()` |
| Text normalization | **IMPLEMENTED** | `trocr_common.py:25-27` (`normalize_ocr_text`: case-sensitive, punctuation-preserving, whitespace-collapsed) |
| Tokenization, padding & truncation | **IMPLEMENTED** | `trocr_common.py:211-214` (`padding="max_length"`, `max_length=48`, `truncation=True`, `pad_token_id -> -100`) |
| Special token handling | **PARTIALLY IMPLEMENTED** | `trocr_common.py:238-240` sets `decoder_start_token_id`, `pad_token_id`, `vocab_size`, but does **not** explicitly set `eos_token_id` |
| Maximum target sequence length | **PARTIALLY IMPLEMENTED** | Fixed at `max_target_len: 48` (`trocr_handwritten.yaml:25`), which truncates `25/312` (`8.0%`) longer clinical notes |

### C. Data Augmentation
| Technique | Status | Exact Source / Verification |
|---|---|---|
| Rotation / perspective / slant | **NOT IMPLEMENTED** (**RECOMMENDED**) | `TrOCRCropDataset.__getitem__` (`trocr_common.py:207-215`) applies zero geometric transforms |
| Brightness / contrast / color jitter | **NOT IMPLEMENTED** (**RECOMMENDED**) | Absent from `TrOCRCropDataset` |
| Gaussian noise / blur / scan degradation | **NOT IMPLEMENTED** (**RECOMMENDED**) | Absent from `TrOCRCropDataset` |
| Handwriting variation (elastic / morphological stroke thickness) | **NOT IMPLEMENTED** (**RECOMMENDED**) | Absent from `TrOCRCropDataset` |

### D. Training Techniques
| Technique | Status | Exact Source / Verification |
|---|---|---|
| Transfer learning & fine-tuning | **PARTIALLY IMPLEMENTED** | Decoder-only fine-tuning because `freeze_encoder: true` (`trocr_handwritten.yaml:5`) |
| AdamW optimizer & weight decay | **IMPLEMENTED** | `trocr_common.py:255-259` (`lr=5e-6`, `weight_decay=1e-4`) |
| Linear LR scheduling with warmup | **IMPLEMENTED** | `trocr_common.py:262-264` (`get_linear_schedule_with_warmup`, `warmup_ratio=0.20`) |
| Gradient accumulation | **IMPLEMENTED** | `trocr_common.py:249, 304, 307` (`grad_accum_steps=8`) |
| Gradient clipping | **IMPLEMENTED** | `trocr_common.py:309` (`clip_grad_norm_=1.0` after `scaler.unscale_`) |
| Mixed precision (AMP `fp16`) | **IMPLEMENTED** | `trocr_common.py:265-266, 303-315` (`torch.amp.autocast("cuda")` + `GradScaler`) |
| Early stopping & best-checkpoint selection | **IMPLEMENTED** | `trocr_common.py:373-385` (monitors `val_char_acc_pct`, `patience=5`, saves `best_model/` + SHA-256) |
| Training/validation/VRAM monitoring | **IMPLEMENTED** | `trocr_common.py:345-371` (per-epoch train/val loss, LR, CharAcc, CER, WER, Exact Match, VRAM) |

### E. Loss and Optimization
| Technique | Status | Exact Source / Verification |
|---|---|---|
| Cross-entropy loss & teacher forcing | **IMPLEMENTED** | Handled internally by `model(pixel_values=pv, labels=lbl).loss` (`trocr_common.py:304`) with `-100` pad masking |
| Decoder causal attention masking | **IMPLEMENTED** | Handled internally by `VisionEncoderDecoderModel` |
| Label smoothing | **NOT IMPLEMENTED** (**RECOMMENDED**) | Standard unweighted CE loss only; label smoothing (`0.05–0.10`) is absent |
| Differential / layer-wise learning rates | **NOT IMPLEMENTED** (**RECOMMENDED**) | Single parameter group (`trocr_common.py:255-259`) |

### F. Inference and Decoding
| Technique | Status | Exact Source / Verification |
|---|---|---|
| Greedy decoding | **IMPLEMENTED** | `trocr_common.py:341` (`model.generate(pv, max_new_tokens=max_len)` defaults to `num_beams=1`) |
| Beam search | **NOT IMPLEMENTED** (**RECOMMENDED**) | Not passed to `model.generate()` |
| Repetition / n-gram / length penalties | **NOT IMPLEMENTED** (**RECOMMENDED**) | Repetition is *detected* post-hoc (`has_repeated_token_loop`, line 59) but not prevented during decoding |
| Special token filtering | **IMPLEMENTED** | `trocr_common.py:342` (`skip_special_tokens=True`) |
| Confidence estimation | **NOT IMPLEMENTED** | `return_dict_in_generate` / `output_scores` not used |

### G. Evaluation
| Technique | Status | Exact Source / Verification |
|---|---|---|
| Character Accuracy, CER, WER, Exact Match | **IMPLEMENTED** | `trocr_common.py:75-116` (`compute_ocr_metrics`) |
| Validation loss | **IMPLEMENTED** | `trocr_common.py:329-335` |
| Best checkpoint evaluation | **IMPLEMENTED** | `evaluate_trocr.py` + `trocr_common.py:373-380` |
| Per-sample prediction error analysis | **NOT IMPLEMENTED** (**RECOMMENDED**) | Aggregate metrics only; no per-sample `(ref, hyp, cer)` error dump saved |

---

## 4. Dataset & Root-Cause Bottleneck Analysis (Task 3)

Live audit of `load_verified_ocr_crops("handwritten", ...)` (`seed=42`):
- **Total Verified Handwritten Crops:** `312` across `52` unique documents (`247` train / `36` docs, `30` val / `7` docs, `35` untouched test / `9` docs).
- **Text Length Distribution:** `min = 1`, `median = 13.0`, `p95 = 68.0`, `max = 407` chars (`max = 69` words). **`25` crops (`8.0%`) exceed `48` characters** (clinical multi-line notes).
- **Crop Geometry:** `median W = 371 px`, `median H = 89 px`, **`W/H` aspect ratio median = `3.50`, p95 = `10.76`, max = `22.51`**.
- **Train vs. Val Domain Shift:** Training samples include mixed-case names/dates/diagnoses (`"Edgardo P. Marilao"`, `"1) Diabetes Mellitus Type 2, Controlled"`), while validation includes ALL-CAPS medical notes (`"CARDIO PULMONARY CLEARANCE"`, `"HYPERTENSION; PULMONARY FIBROSIS (R)"`).

### Why Character Accuracy Is ~17.83% (CER ~0.8217) & Val Loss Stays ~5.9
1. **Aspect-ratio squashing (`3.5:1` to `22.5:1` → `1:1`):** Destroys handwritten stroke proportions before the frozen ViT even sees the image.
2. **Frozen ViT encoder + zero augmentation on `247` crops:** The ViT cannot adapt to Philippine clinical handwriting or form lines, while the unregularized RoBERTa decoder rapidly memorizes the `247` training strings (`train_loss` drops, `val_loss` stays `~5.9`).
3. **Truncation & greedy decoding:** `max_target_len=48` clips long clinical notes, and greedy decoding (`num_beams=1`) amplifies early character errors into high CER/WER.

---

## 5. Proposed Optimized Configuration (Task 4 — RTX 3050 4 GB Safe)

### Prioritized Improvements (Highest Impact First)
1. **Aspect-Ratio-Preserving Pad-to-Square Preprocessing (before `TrOCRProcessor`):**
   - Resize longest side to `384` (maintaining aspect ratio) and pad top/bottom with median background color (or white) to `384x384`. Eliminates 3.5x–22.5x vertical stretching immediately.
2. **Training-Only Handwriting Augmentation (`TrOCRCropDataset`):**
   - Mild rotation (`±3°`), mild perspective (`0.05`, `p=0.3`), `ColorJitter(brightness=0.2, contrast=0.2)`, light `GaussianBlur` (`p=0.2`), and mild random padding jitter (`±4–8 px` around crop). No flips.
3. **Partial Encoder Unfreezing (or `microsoft/trocr-small-handwritten`) for 4 GB VRAM:**
   - **Option A (Recommended for 4 GB VRAM):** Keep `microsoft/trocr-base-handwritten`, enable gradient checkpointing on **both** encoder and decoder, and unfreeze only the **last 2 ViT encoder blocks** with differential LR (`encoder_lr = 1e-5`, `decoder_lr = 3e-5`), `label_smoothing = 0.05`.
   - **Option B (Strict <3.5 GB VRAM):** Evaluate `microsoft/trocr-small-handwritten` (DeiT-small + MiniLM decoder, ~62M params) with full fine-tuning (`lr = 3e-5`), which fits comfortably inside 4 GB VRAM with `batch_size = 2` or `4` and is far less prone to overfitting on `247` samples!
4. **Increase `max_target_len` to `96` (or filter >128-char multi-line paragraphs for line-level OCR):**
   - Covers `>97%` of handwritten crops without truncation.
5. **Improved Decoding Configuration:**
   - Explicitly set `model.config.eos_token_id = processor.tokenizer.sep_token_id`.
   - Use `model.generate(pv, max_new_tokens=96, num_beams=4, early_stopping=True, no_repeat_ngram_size=3, length_penalty=1.0)`.
6. **Per-Sample Validation Error Logging:**
   - Save `val_predictions_best.csv` (`file_name, ref, hyp, cer, wer, exact`) at the best checkpoint to inspect actual failure modes.

### Proposed Hyperparameters Table
| Parameter | Current (`trocr_handwritten.yaml`) | Proposed Experiment A (Base + Pad + Aug + Top-2 ViT) | Proposed Experiment B (Small + Pad + Aug + Full FT) |
|---|---|---|---|
| `model_id` | `microsoft/trocr-base-handwritten` | `microsoft/trocr-base-handwritten` | `microsoft/trocr-small-handwritten` |
| Aspect-ratio pad | None (squashed `384x384`) | **Pad-to-square (`384x384`)** | **Pad-to-square (`384x384`)** |
| Train augmentation | None | **Mild rotate/persp/jitter/blur** | **Mild rotate/persp/jitter/blur** |
| `freeze_encoder` | `true` (all frozen) | **Unfreeze last 2 ViT layers** | **`false` (full fine-tune)** |
| `learning_rate` | `5e-6` | `1e-5` (enc) / `3e-5` (dec) | `3e-5` |
| `warmup_ratio` | `0.20` | `0.10` | `0.10` |
| `weight_decay` | `1e-4` | `0.01` | `0.01` |
| `max_target_len` | `48` | `96` | `96` |
| `batch_size` / `grad_accum` | `1` / `8` | `1` / `8` | `2` / `4` |
| Decoding | Greedy (`num_beams=1`) | **Beam search (`num_beams=4`, `no_repeat_ngram_size=3`)** | **Beam search (`num_beams=4`, `no_repeat_ngram_size=3`)** |
| Est. Peak VRAM | `~5.1 GB` (shared spillover) | `~3.8–4.2 GB` (w/ enc+dec ckpt) | **`~1.8–2.4 GB` (strictly <4 GB)** |

---

## 6. Recommended Experiment Sequence (Approval Gate)

1. **Step 1 (Zero-Training Diagnostic):** Evaluate pretrained `microsoft/trocr-base-handwritten` on validation **with** aspect-ratio pad-to-square + beam search (`num_beams=4`) to measure immediate zero-shot gain before any fine-tuning.
2. **Step 2 (Experiment B — `trocr-small-handwritten`):** Fast, strictly `<4 GB` VRAM baseline with pad-to-square + augmentation + beam search (`~3–5 min`).
3. **Step 3 (Experiment A — `trocr-base-handwritten`):** Unfreeze top-2 ViT layers + pad-to-square + augmentation + differential LR (`1e-5` / `3e-5`) + beam search.
4. **Step 4:** Compare all runs against the preserved current checkpoint on validation, then run one-time evaluation on the untouched `35`-crop held-out test set.

**Awaiting explicit user approval before modifying any TrOCR script/config or starting any new experiment.**
