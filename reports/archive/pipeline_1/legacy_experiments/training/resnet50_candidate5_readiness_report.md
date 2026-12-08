# ResNet-50 Candidate 5 (`seed=505`, `SHA-256 + dHash <= 2`) — Full-Training Readiness Report

**Date:** 2026-11-30  
**Final Verdict:** **`READY WITH LIMITATIONS`** (Waiting for explicit approval before launching full 20-epoch training).

---

## 1. Final Manifest Verification
- **Candidate 5 Manifest:** `data/interim/document_processing/ground_truth_annotations/group_split_manifest_resnet50_candidate5_seed505_dhash2.csv` (canonical `group_split_manifest_resnet50.csv` preserved untouched).
- **Verified Readable Images:** `824 / 824` (`lic_f_098.png` excluded only from Candidate 5 manifest; `0` silent skips).
- **Connected Components (`SHA-256 + dHash <= 2`):** `719` independent groups.
- **Cross-Split Leakage:** **`0` `SHA-256`** and **`0` `dHash <= 2`** cross-split pairs.

## 2. Residual-Pair Investigation
- `199` cross-split pairs exist in the broader `dHash 3–6` range (predominantly shared synthetic utility-bill / certificate templates and a small number of visually similar authentic layouts). Because tightening to `dHash <= 6` severely distorted split balance (`60` electricity bills in `val`), `dHash <= 2` is retained as the balanced compromise with residual template similarity transparently documented.

## 3. Training Configuration (`resnet50_candidate5_seed505.yaml`)
- `ResNet-50` (`224×224`, EXIF-aware), `epochs=20`, `patience=5`, `BS=16`, `AdamW(lr=1e-4, wd=1e-4)`, `CosineAnnealingLR`, `ClassWeightedCrossEntropyLoss` (justified by `medical_certificate` minority count: `19` train vs. `260` `government_id`), `AMP=True`, `seed=505`. Historical configs and production checkpoints untouched.

## 4. Data-Loader & Per-Class Split Validation

| Document Category | Train (`582`) | Val (`127`) | Held-Out Test (`115`) |
|---|---:|---:|---:|
| `government_id` | 260 | 58 | 53 |
| `certificate_of_indigency` | 115 | 28 | 17 |
| `electricity_bill` | 97 | 19 | 22 |
| `water_bill` | 91 | 18 | 19 |
| `medical_certificate` | 19 | 4 | 4 |

## 5. Controlled 1-Epoch GPU Smoke Test & VRAM
- **Train Loss:** `1.1516` | **Val Loss:** `0.4295` | **Val Accuracy:** `89.76%` | **Val Macro-F1:** `0.7245`
- **Elapsed Time:** `51.30 s` | **Peak GPU VRAM:** **`1,040.22 MB`** (RTX 3050 4 GB VRAM)
- **Checkpoint Save & Reload:** Verified (`experiments/checkpoints/pipeline_1/smoke_test/resnet50_candidate5/smoke_epoch1.pth`); held-out test (`115`) untouched.

## 6. Known Dataset Limitations & Verdict
- `medical_certificate` has only `4` validation and `4` test samples; `199` residual `dHash 3–6` template-level pairs remain across splits.
- **Final Verdict:** **`READY WITH LIMITATIONS`**.
