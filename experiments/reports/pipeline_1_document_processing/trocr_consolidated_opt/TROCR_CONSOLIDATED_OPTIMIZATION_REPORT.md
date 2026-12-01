# TrOCR Consolidated Optimization Report (Validation Only)

**Date:** 2026-12-01  
**Experiment Type:** Single Consolidated Optimization Run (Inference-Only on Validation Sets — NOT a per-component ablation study).  
**Held-Out Test Set:** **UNTOUCHED** (`1,523` Printed / `99` Handwritten crops never accessed).  
**Training / Retraining:** **NONE** (no fine-tuning launched; original datasets, manifests, configs, and checkpoints preserved).

---

## 1. Data Integrity & `9,888` vs. `9,906` Printed Count Reconciliation

- **Verified Live Printed Count:** **`9,888`** crops (`18` fewer than the earlier `9,906` audit).
- **Root Cause:** `18` `FORM_SECTION`/`TABLE_CELL` rows contained bracket-only placeholders (e.g., `[unreadable]`, `[stamp]`) that were stripped to empty strings during ground-truth cleanup and therefore excluded by `load_verified_ocr_crops()`.
- **Verified Live Handwritten Count:** **`680`** crops (`85` validation crops evaluated; `99` held-out test crops untouched).

---

## 2. Validation Results Comparison (Baseline vs. Combined Optimization)

> **Baseline:** Native `TrOCRProcessor` RGB crop + greedy decoding (`num_beams=1`, `max_new_tokens=64`).  
> **Combined Optimization:** Conservative RGB + mild CLAHE (`clipLimit=1.5`) + mild deskew (`1–8°`) + aspect-ratio white padding to `384×384` + beam search (`num_beams=4`, `max_new_tokens=96`, `length_penalty=1.2`, `early_stopping=True`).

### Printed TrOCR (`microsoft/trocr-base-printed`, Validation `n = 200`)

| Metric | Baseline (Val) | Combined Optimized (Val) | Delta |
|---|---:|---:|---:|
| **Raw CER** | **`0.1922`** | `0.4096` | `+0.2174` *(worse)* |
| **Raw WER** | **`0.3355`** | `0.7186` | `+0.3831` *(worse)* |
| **Normalized CER** | **`0.1708`** | `0.3937` | `+0.2229` *(worse)* |
| **Normalized WER** | **`0.2944`** | `0.6926` | `+0.3982` *(worse)* |
| **Character Accuracy** | **`82.92%`** | `60.63%` | `-22.29%` |
| **Exact Match (Raw / Norm)** | **`79.0%` / `85.0%`** | `43.0%` / `47.5%` | `-36.0%` / `-37.5%` |
| **Substitutions / Deletions / Insertions** | `165 / 414 / 14` | `586 / 656 / 22` | `+421 / +242 / +8` |

### Handwritten TrOCR (`microsoft/trocr-base-handwritten`, Validation `n = 85`)

| Metric | Baseline (Val) | Combined Optimized (Val) | Delta |
|---|---:|---:|---:|
| **Raw CER** | **`0.7914`** | `1.0068` | `+0.2154` *(worse)* |
| **Raw WER** | **`1.0894`** | `1.3089` | `+0.2195` *(worse)* |
| **Normalized CER** | **`0.7319`** | `0.9581` | `+0.2262` *(worse)* |
| **Normalized WER** | **`1.0285`** | `1.2927` | `+0.2642` *(worse)* |
| **Character Accuracy** | **`26.81%`** | `4.19%` | `-22.62%` |
| **Exact Match (Raw / Norm)** | **`4.71%` / `10.59%`** | `4.71%` / `8.24%` | `0.00%` / `-2.35%` |
| **Substitutions / Deletions / Insertions** | `513 / 445 / 214` | `709 / 380 / 402` | `+196 / -65 / +188` |

---

## 3. Error Analysis & Key Takeaway

1. **Why the combined optimization regressed sharply on both models:** Pretrained TrOCR ViT encoders expect tight line-level crops resized directly by `TrOCRProcessor`. Adding `384×384` white letterbox padding shrinks wide, thin text lines vertically into a narrow band in the center of the image, severely degrading patch-level legibility (`CharAcc` dropped `-22.29%` on Printed and `-22.62%` on Handwritten). Additionally, `length_penalty=1.2` increased hallucinated insertions on Handwritten (`214 → 402`).
2. **Baseline error patterns:**
   - **Printed:** Mostly deletions (`414`) from long/multi-line form sections and trailing words.
   - **Handwritten:** High substitutions (`513`) and deletions (`445`) due to domain mismatch (Filipino names, addresses, cursive medical notes) and multi-line crops.

---

## 4. Final Decisions & Training Recommendations

- **Printed TrOCR:** **GO WITH WARNINGS** for **baseline native preprocessing + domain fine-tuning** (`85.0%` zero-shot norm exact match is already strong; **DO NOT** use `384×384` white letterbox padding).
- **Handwritten TrOCR:** **GO WITH WARNINGS** for **baseline native preprocessing + domain fine-tuning** (`26.81%` zero-shot CharAcc confirms fine-tuning is necessary; **DO NOT** use `384×384` white letterbox padding or `length_penalty > 1.0`).

*(Because this was a single combined experiment, individual preprocessing/decoder effects were not isolated.)*
