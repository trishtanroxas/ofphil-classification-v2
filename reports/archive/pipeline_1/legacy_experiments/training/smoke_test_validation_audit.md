# OFPHIL Pipeline 1 — Smoke-Test Validation Audit (Stage 4B & Stage 4A)

**Audit Date:** 2026-11-30  
**Mode:** Read-only validation audit (no datasets, labels, or checkpoints modified; no retraining or full training launched).

---

## 1. Stage 4B — EfficientNetV2-S Supporting Documents Audit

- **Checkpoint Verified:** `experiments/checkpoints/pipeline_1/smoke_test/stage4b/smoke_epoch1.pth`  
  SHA-256: `f5cbeb834125f31db79bde8af0a4bc110637f862b1e4fbf9c4035165958b84e3`
- **Exact Sample Counts:** `365` train / `78` validation / `81` held-out test (untouched). All `78/78` validation samples were evaluated.
- **Validation Confusion Matrix (`[0=AUTHENTIC, 1=SYNTHETIC_MANIPULATED]`):**

| True \ Pred | AUTHENTIC (0) | SYNTHETIC_MANIPULATED (1) | Support |
|---|---:|---:|---:|
| **AUTHENTIC (0)** | **29** | **0** | 29 |
| **SYNTHETIC_MANIPULATED (1)** | **0** | **49** | 49 |

- **Per-Class Metrics:**
  - `AUTHENTIC`: Precision `1.0000`, Recall `1.0000`, F1 `1.0000` (`support = 29`)
  - `SYNTHETIC_MANIPULATED`: Precision `1.0000`, Recall `1.0000`, F1 `1.0000` (`support = 49`)
  - **Macro-F1:** `1.0000` | **FP32 Validation Loss:** `0.038658` (finite)

### Stage 4B Audit Findings

| Check | Status | Evidence & Explanation |
|---|---|---|
| All 78 validation samples evaluated & both classes predicted | **VERIFIED** | `val_gt_counts = {AUTHENTIC: 29, SYNTHETIC_MANIPULATED: 49}`, `val_pred_counts = {AUTHENTIC: 29, SYNTHETIC_MANIPULATED: 49}`. No single-class collapse. |
| Exact `SHA-256` train/val & train/test separation | **VERIFIED** | `sha256_train_val_overlap = 0`, `sha256_train_test_overlap = 0`. |
| Perceptual `dHash` train/val separation | **ISSUE FOUND** | `dhash_train_val_overlap = 2`. Grouping by `SHA-256` alone allowed 2 perceptually identical near-duplicate images to cross between train and val. **Action:** Upgrade Stage 4B splitter to group by combined `SHA-256` + `dHash` connected components before full 20-epoch training. |
| Scientific validity of 100% validation accuracy | **VERIFIED (with domain-gap caveat)** | The 100% score on 78 samples is genuine and reproducible (not a bug), driven by strong visual domain separation between real camera-captured authentic documents and clean digital synthetic renders. It must NOT be over-interpreted as real-world forgery generalization. |

---

## 2. Stage 4A — EfficientNetV2-S ID Forgery Audit (FP32 Val-Loss Fix)

- **Checkpoint Verified:** `experiments/checkpoints/pipeline_1/smoke_test/stage4a/smoke_epoch1.pth`  
  SHA-256: `639ee0b668800df162c1b93ab48431713f72b6a3956785f7a5ba3287bbc96efb`
- **Exact Sample Counts:** `260` train / `56` validation / `56` held-out test (untouched). All `56/56` validation samples were evaluated without retraining.
- **Validation Confusion Matrix (`[0=AUTHENTIC, 1=SYNTHETIC_MANIPULATED]`):**

| True \ Pred | AUTHENTIC (0) | SYNTHETIC_MANIPULATED (1) | Support |
|---|---:|---:|---:|
| **AUTHENTIC (0)** | **9** | **0** | 9 |
| **SYNTHETIC_MANIPULATED (1)** | **1** | **46** | 47 |

- **Per-Class Metrics:**
  - `AUTHENTIC`: Precision `0.9000`, Recall `1.0000`, F1 `0.9474` (`support = 9`)
  - `SYNTHETIC_MANIPULATED`: Precision `1.0000`, Recall `0.9787`, F1 `0.9892` (`support = 47`)
  - **Macro-F1:** `0.9683` | **FP32 Validation Loss:** **`285.377231`** (`finite = True`)

### Stage 4A Audit Findings

| Check | Status | Evidence & Explanation |
|---|---|---|
| FP32 `val_loss` outside FP16 `autocast` | **VERIFIED** | Re-evaluating `CrossEntropyLoss(model(x).float(), y)` without retraining eliminated the FP16 `NaN` (`fp32_val_loss = 285.377231`, finite). The large finite value comes from 1 high-confidence misclassified sample after epoch 1, which previously overflowed FP16 `exp()`. |
| Exact `SHA-256` & perceptual `dHash` train/val separation | **VERIFIED** | `sha256_train_val_overlap = 0`, `sha256_train_test_overlap = 0`, `dhash_train_val_overlap = 0`. |
| Photocopy-vs-digital-render modality confound | **VERIFIED (Preserved)** | `72/82` (`87.8%`) of authentic IDs are photocopies vs. `100%` digital color renders for synthetic IDs; explicitly preserved in config and reports. |

---

## 3. General Verification

- **Held-out test set isolation:** **VERIFIED** (`81` Stage 4B test samples and `56` Stage 4A test samples were never evaluated or touched).
- **Smoke-test checkpoint integrity:** **VERIFIED** (both checkpoints loaded cleanly with exact SHA-256 hashes recorded above).
""",Overwrite:true,Path: