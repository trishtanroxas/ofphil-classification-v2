# TrOCR Memory & Full-Validation Accuracy Audit

**Date:** 2026-11-30  
**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,095.5 MB` dedicated VRAM)

---

## 1. Validation Sample Count Audit
- **Confirmed:** The earlier `16`-sample TrOCR evaluation was a **preliminary smoke subset** (out of `1,215` printed val and `47` handwritten val samples).
- **Full Handwritten Validation Executed (`47/47` samples, `microsoft/trocr-base-handwritten`, `BS=1`, `elapsed = 12.62s`):**
  - **Character Accuracy:** **`25.93%`** (`CER = 0.7407`, `WER = 1.0613`, **`Exact Match = 6.38%`**)
  - **Empty Predictions:** `0` | **Repeated-Token Loops:** `0` | **Avg Pred Len:** `16.68`
  - **Correct Chars:** `327 / 1,045` (`401` subs, `317` dels, `56` ins)

## 2. Dedicated vs. Shared GPU Memory Audit (`nvidia-smi` + PyTorch)

| Mode | Dedicated VRAM Total | PyTorch Peak Allocated | PyTorch Peak Reserved | `nvidia-smi` Used | Fits 4 GB Dedicated VRAM? |
|---|---:|---:|---:|---:|---|
| `trocr-base` Inference (`BS=1`, 47 samples) | `4,095.5 MB` | **`1,328.64 MB`** | **`1,384.00 MB`** | **`1,489 MB`** | **YES (`False` spillover)** |
| `trocr-base` Training (`BS=2`, Frozen Encoder) | `4,095.5 MB` | `5,104.30 MB` | `>5,104 MB` | Spilled to shared RAM | **NO (~1.0 GB shared RAM spillover)** |

- **Recommendation:** Use **`BS=1` + gradient accumulation (`grad_accum_steps=8`) + frozen encoder + gradient checkpointing** for any `trocr-base` training on the 4 GB RTX 3050, and evaluate all `1,215` printed val samples during full training.
