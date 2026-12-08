# OFPHIL — Revised Dataset Split Feasibility Report (Target 70:20:10)

**Status:** Read-Only Feasibility Analysis & Proposed Manifests Generated (existing approved datasets untouched; no training launched).  
**Proposed Manifests:**
- `reports/pipeline_1/dataset_70_20_10_proposal/proposed_resnet50_70_20_10_manifest.csv`
- `reports/pipeline_1/dataset_70_20_10_proposal/proposed_efficientnetv2s_70_20_10_manifest.csv`

---

## 1. Exact Counts, Percentages & Closest Feasible 70:20:10 Allocation

| Dataset | Current Approved Locked Split | Target 70:20:10 | Proposed Stratified Group-Aware Split | Group Leakage |
|---|---|---|---|---:|
| **ResNet-50** (`1,254` imgs, `963` groups) | **`878 / 171 / 205`** (`70.02% / 13.64% / 16.35%`) | `878 / 251 / 125` | **`833 / 263 / 158`** (`66.43% / 20.97% / 12.60%`) | **0** |
| **EfficientNetV2-S** (`1,322` imgs, `1,028` groups) | **`758 / 184 / 380`** (`57.34% / 13.92% / 28.74%`) | `926 / 264 / 132` | **`873 / 290 / 159`** (`66.04% / 21.94% / 12.03%`) | **0** |

- Both proposed manifests jointly stratify by **`document_category` + `capture_type`** (and **`authenticity_label`** for EfficientNetV2-S), preserve all acquisition modalities across every split, and keep every `verified_group_id` 100% atomic (`0` cross-split group leakage).

---

## 2. Explicit Locked Test-Set Conflicts

**A 10% test target (`125` for ResNet-50; `132` for EfficientNetV2-S) directly conflicts with the existing locked test sets:**

| Dataset | Existing Locked Test | Target 10% Test | Excess Locked Test Images | Images Forced Out of Locked Test into Train/Val |
|---|---:|---:|---:|---:|
| **ResNet-50** | `205` (`16.35%`) | `125` (`10.0%`) | **`+80`** | **`126`** (with `79` retained in test) |
| **EfficientNetV2-S (Option C2)** | `380` (`28.74%`) | `132` (`10.0%`) | **`+248`** | **`221`** (with `159` retained in test) |

Moving previously locked test images back into `train` or `val` violates strict holdout integrity if any prior model selection or evaluation has already inspected those test partitions.

---

## 3. Final Recommendation: **NO GO** on Replacing Locked Test Splits

- **Recommendation: `NO GO` for shrinking/overwriting the existing locked test sets to 10%.**
  - **ResNet-50:** Already has `878` training images (`70.02%`) and a stronger `205`-image locked test set (`16.35%`). Shrinking `test` to `125` weakens statistical power and breaks holdout continuity for zero training-data gain.
  - **EfficientNetV2-S:** Moving `221` previously locked Option C2 test images into `train`/`val` compromises holdout integrity unless Option C2 is formally retired.
- **Conditional `GO` (Only if formally retiring prior locked splits):** If you explicitly authorize retiring all prior test benchmarks and starting a brand-new clean benchmark version, the proposed manifests (`833 / 263 / 158` for ResNet-50, max `10` epochs; `873 / 290 / 159` for EfficientNetV2-S, max `20` epochs) are group-leakage-free (`0` leakage) and modality-balanced.
