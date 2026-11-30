# Stage 4B — Corrected 1-Epoch Smoke Test & Modality Confounding Report

**Date:** 2026-11-30  
**Final Status:** **`CLEAN_WITH_LIMITATIONS`**  
**Historical Reference:** Previous `SHA-256`-only smoke test (`100%` on 78 val samples) is retained strictly as a historical record due to `dHash` near-duplicate leakage.

---

## 1. Corrected 1-Epoch GPU Smoke-Test Results (Zero-Leakage Split)

- **Splits:** `377` train / `70` val / `77` untouched held-out test (`0` SHA-256, `0` dHash `<= 4`, `0` component leakage)
- **Train Loss:** `0.3857` | **FP32 Val Loss:** `0.0291`
- **Val Accuracy:** `1.0000` | **Val Macro-F1:** `1.0000`
- **Elapsed Time:** `58.99 s` | **Peak GPU VRAM:** `814.70 MB`
- **Temporary Smoke Checkpoint:** `experiments/checkpoints/pipeline_1/smoke_test/stage4b_corrected/smoke_epoch1.pth`

### Confusion Matrix (`val`, `n = 70`)

| True \ Pred | AUTHENTIC (0) | SYNTHETIC_MANIPULATED (1) | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| **AUTHENTIC (0)** | **23** | **0** | 1.0000 | 1.0000 | 1.0000 |
| **SYNTHETIC_MANIPULATED (1)** | **0** | **47** | 1.0000 | 1.0000 | 1.0000 |

### Per-Document-Type Validation Breakdown

| Document Type | Val Count | Accuracy | Macro-F1 |
|---|---:|---:|---:|
| `certificate_of_indigency` | 15 | 1.0000 | 1.0000 |
| `electricity_bill` | 22 | 1.0000 | 1.0000 |
| `medical_certificate` | 14 | 1.0000 | 1.0000 |
| `water_bill` | 19 | 1.0000 | 1.0000 |

---

## 2. Phase 5 — Overfitting & Acquisition/Modality Confounding Analysis

| Class | Count | File Formats | Median Resolution (W × H) | Mean Luminance |
|---|---:|---|---:|---:|
| `AUTHENTIC` | 153 | `.jpg`: 125, `.jpeg`: 28 (`.png`: 0) | **`2296 × 4032`** | `140.41` |
| `SYNTHETIC_MANIPULATED` | 371 | `.jpg`: 290, **`.png`: 81** | **`864 × 1333`** | `154.04` |

### Scientific Conclusion
- **Leakage is eliminated (`0` overlap across all splits).**
- However, `AUTHENTIC` supporting documents are predominantly **high-resolution phone camera photographs** (`2296 × 4032`, 100% JPEG), whereas `SYNTHETIC_MANIPULATED` documents are **lower-resolution digital renders** (`864 × 1333`, including 81 lossless PNGs).
- Therefore, the rapid 1-epoch `100%` validation accuracy is **genuine on the clean split**, but strongly reflects **acquisition-source / modality separation** (camera photo vs. digital render) rather than guaranteed detection of subtle real-world print-and-scan forgeries.
- **Final Status:** **`CLEAN_WITH_LIMITATIONS`**.
""",Overwrite:true,Path: