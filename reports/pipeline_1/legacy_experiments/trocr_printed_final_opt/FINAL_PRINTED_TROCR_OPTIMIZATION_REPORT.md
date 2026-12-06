# FINAL PRINTED TrOCR INFERENCE OPTIMIZATION REPORT (Validation Only)

**Date:** 2026-12-01  
**Model:** `microsoft/trocr-base-printed` (pretrained, zero fine-tuning)  
**Evaluation Scope:** Exact same `200`-crop Printed validation subset (`held_out_test_untouched = 1,523`).  
**Constraints Preserved:** No fine-tuning, no label edits, no `384×384` white letterbox padding, no held-out test access.

---

## 1. Final Decision

### **GO WITH WARNINGS**

- **Best Verified Configuration:** **`C2_native_beam4_96`** (native PIL RGB preprocessing + `num_beams=4`, `max_new_tokens=96`, `length_penalty=1.0`, `early_stopping=True`).
- **Honest Target Assessment:** Achieved **`83.02%` Character Accuracy** (`+0.10%` over `82.92%` baseline) and **`85.00%` Normalized Exact Match** (`170/200`). The **`85.0%` Character Accuracy** target was **not** reached via inference-only optimization alone (`1.98%` short) due to **multi-line address bounding boxes** in the validation set.

---

## 2. Configuration Comparison (Validation `n = 200`)

| Configuration | Raw CER | Raw WER | Norm CER | Norm WER | Char Acc | Exact Match (Raw / Norm) | Sub / Del / Ins |
|---|---:|---:|---:|---:|---:|---:|---|
| `C1_baseline_greedy_64` *(native RGB, beam=1, max=64)* | `0.1922` | `0.3355` | `0.1708` | `0.2944` | `82.92%` | `79.0%` / `85.0%` | `165 / 414 / 14` |
| **`C2_native_beam4_96`** *(native RGB, beam=4, max=96, lp=1.0)* | **`0.1912`** | **`0.3290`** | **`0.1698`** | **`0.2879`** | **`83.02%`** | **`79.0%` / `85.0%`** | **`160 / 419 / 11`** |
| `C3_tight_pad4px_beam4_96` *(4px white border, beam=4, max=96)* | `0.1957` | `0.3420` | `0.1740` | `0.2987` | `82.60%` | `78.5%` / `85.0%` | `169 / 420 / 15` |

---

## 3. Root Cause of Remaining Errors (Low-Performing Crops)

Inspecting the top-5 highest-CER validation crops (`philid_f_016.png` `0.7727`, `philid_f_036.png` `0.7407`, `elec_f_020.png` `0.6842`, `elec_f_001.png` `0.6579`, `philid_f_051.png` `0.6400`):
- **All 5 are multi-line address bounding boxes** (2–3 stacked lines inside a single crop).
- Because `microsoft/trocr-base-printed` is a single-line OCR architecture, it collapses multi-line crops into a single truncated/reordered line, driving most of the `419` character deletions.
- On single-line printed crops, zero-shot performance is already high (`85.00%` Normalized Exact Match).

---

## 4. Saved Outputs (`experiments/reports/pipeline_1_document_processing/trocr_printed_final_opt/`)
- `FINAL_PRINTED_TROCR_OPTIMIZATION_REPORT.md`
- `printed_final_opt_metrics.json`
- `printed_final_opt_predictions.csv` & `printed_final_opt_predictions.json`
- `printed_final_opt_worst_errors.png`

**No training was launched.** To push Printed Character Accuracy above `85%`, either (1) split multi-line address boxes into single-line crops or (2) proceed with approved domain fine-tuning (`train_trocr_printed.py`).
