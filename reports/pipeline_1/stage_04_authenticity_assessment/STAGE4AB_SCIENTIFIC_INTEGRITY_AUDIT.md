# OFPHIL — Stage 4A & Stage 4B Critical Scientific Integrity & Shortcut-Learning Audit

- **Date**: 2026-12-04
- **Audit Mode**: Strictly read-only (no raw images, annotations, or locked checkpoints modified; no retraining launched).
- **Raw Audit JSON**: `reports/stage4ab_scientific_integrity_audit.json`

---

## 1. Separate Scientific Verdicts

- **Stage 4A (ID Forgery — EfficientNetV2-S v2)**: **`SOURCE GROUPING ERROR` + `DATASET BIAS DETECTED`**
- **Stage 4B (Document Manipulation — EfficientNetV2-S v2)**: **`DATA LEAKAGE DETECTED` + `DATASET BIAS DETECTED`**

> **Key Takeaway**: The `96.94%` (4A) and `100.00%` (4B) locked-test accuracies are **inflated by source-group / near-duplicate leakage and capture-condition shortcuts** (resolution, aspect ratio, file format, and outer-border background). They must **not** be reported as unbiased real-world generalization without documenting these limitations or applying controlled resolution/border normalization and verified identity-level grouping.

---

## 2. Source-Grouping & Cross-Split Near-Duplicate Leakage

| Stage | Total Images | Reported Unique Groups | Cross-Split dHash Near-Duplicates (`Hamming <= 10`) | Root Cause |
|---|---:|---:|---:|---|
| **Stage 4A** | 493 | **493** (1:1 bug) | **47** | `prepare_stage4ab_datasets.py` appended `dhash[:8]` to every filename, assigning each photograph of the same physical ID its own `group_id`. |
| **Stage 4B** | 650 | **500** | **134** | Shared source templates and synthetic derivatives across Train and Val/Test were not clustered by perceptual similarity. |

---

## 3. Dataset Bias & Capture-Condition Distribution

| Stage & Class | Count | Median Resolution (`W × H`) | Median Size (KB) | Median Border Std | File Extensions |
|---|---:|---|---:|---:|---|
| **4A — AUTHENTIC** | 210 | `2256 × 4000` (portrait) | `2,518.6` | `39.66` | `.jpg` (182), `.jpeg` (28) |
| **4A — MANIPULATED** | 283 | `1536 × 1024` (landscape) | `3,209.2` | `46.51` | `.png` (275), `.jpg` (8) |
| **4B — AUTHENTIC** | 303 | `2296 × 4000` | `2,513.1` | `31.83` | `.jpg` (251), `.jpeg` (52) |
| **4B — MANIPULATED** | 347 | `864 × 1333` (~3× lower res) | `248.6` (~10× smaller) | `58.53` | `.jpg` (286), `.png` (61) |

---

## 4. Background Shortcut-Learning Diagnostic (Test Set)

Evaluated the trained `EfficientNetV2-S v2` checkpoints on identical locked test images under three conditions:
1. **Original**: Full-frame image.
2. **Center Crop**: Outer 15% border removed (document interior only).
3. **Background Only**: Center **70% of the document masked out** with solid gray (`128`), leaving **only the outer 15% border/background**.

| Stage | Condition | ROC-AUC | PR-AUC | Acc@0.5 | Raw ECE | Temp-Scaled ECE (Val-Only `T`) |
|---|---|---:|---:|---:|---:|---:|
| **Stage 4A** | Original | `0.9974` | `0.9981` | `95.92%` | `0.19489` | **`0.04281`** (`T=0.2011`) |
| **Stage 4A** | Center Crop (no border) | `1.0000` | `1.0000` | `90.82%` | `0.26068` | `0.08380` |
| **Stage 4A** | **Background Only (doc erased)** | **`0.7147`** | **`0.7737`** | `44.90%` | `0.23776` | `0.47871` |
| **Stage 4B** | Original | `1.0000` | `1.0000` | `96.15%` | `0.16125` | **`0.03748`** (`T=0.1771`) |
| **Stage 4B** | Center Crop (no border) | `0.9979` | `0.9982` | `90.77%` | `0.27598` | `0.10602` |
| **Stage 4B** | **Background Only (doc erased)** | **`0.9971`** | **`0.9977`** | **`94.62%`** | `0.20455` | `0.06477` |

- **Critical Finding (Stage 4B)**: Even with **70% of the document completely erased**, Stage 4B achieves **`0.9971` ROC-AUC and `94.62%` accuracy** — proving strong reliance on outer-border background, resolution, and compression shortcuts.
- **Calibration Finding**: Raw ECE (`0.195` / `0.161`) was caused by early-stopping under-confidence; validation-only Temperature Scaling reduces test ECE to **`0.0428`** (4A) and **`0.0375`** (4B) without touching test labels.

---

## 5. Mandatory Corrective Actions Before Final Thesis Claim
1. **Cluster by perceptual similarity (`dHash` Hamming `<= 10`) + physical ID identity** so all captures of the same physical ID/template stay in the same split.
2. **Harmonize capture/format domain** before training (standardize orientation, apply matched JPEG recompression / downsampling augmentation to both classes, and crop to document boundary) so the model cannot separate classes via resolution, aspect ratio, or background border.
3. **Apply validation-only Temperature Scaling** for calibrated probability outputs.
