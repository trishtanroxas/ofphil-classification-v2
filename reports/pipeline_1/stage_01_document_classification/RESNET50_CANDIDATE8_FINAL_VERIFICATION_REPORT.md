# OFPHIL — Pipeline 1 Stage 1 ResNet-50 Candidate 8 Final Scientific Verification Report

## 1. Executive Summary & Final Verdict

**Final Acceptance Verdict: `VALID WITH DOCUMENTED LIMITATIONS — READY TO LOCK FOR CHAPTER 4`**

We audited the existing ResNet-50 implementation (Candidates 5–7 and `backend/app/services/document_screening/classification/resnet_classifier.py`), resolved a critical **5-class index mapping mismatch** between Candidate 7 (alphabetical) and the production backend, unified the full `data/raw/supporting document/physical/` corpus (`1,176` images across all 5 categories), enforced strict source-group-aware splitting (`895` independent groups, `0` cross-split leakage), and trained **ResNet-50 Candidate 8** from clean ImageNet-V2 weights on an **NVIDIA RTX 3050 4 GB GPU**.

All historical ResNet-50 checkpoints (Candidates 5–7), raw images, annotations, and Stage 2/3/4A/4B artifacts were preserved untouched.

---

## 2. Critical Implementation Deficiencies Resolved in Candidate 8

1. **Backend Class Mapping Alignment**: Candidate 7 used alphabetical class indices (`0=certificate_of_indigency, ...`), which conflicted with `backend/app/services/document_screening/classification/resnet_classifier.py`. Candidate 8 is trained and saved with the **exact backend mapping**:
   - `0: government_id`, `1: certificate_of_indigency`, `2: electricity_bill`, `3: water_bill`, `4: medical_certificate`.
2. **Unified Dataset & Leakage Elimination (`prepare_resnet50_candidate8.py`)**:
   - Total images: **`1,176`** (`0` corrupted, `33` exact SHA-256 duplicate pairs grouped).
   - Source-document grouping (within-category only: exact `SHA-256`, normalized stem, `dHash-64 <= 4`, `pHash-64 <= 4`, rotated `dHash-64 <= 2`): **`895` unique groups** (`max_group_size = 34`).
   - Cross-split leakage: **`0` group overlaps**, **`0` SHA-256 overlaps**.
   - Locked Manifest SHA-256: `b77608a3c1801cfd7ff5904b5c1f6b5ebcd2fd2ddd4229a79c6960578a373de7`.
3. **Optimization & Calibration Fixes (`train_resnet50_candidate8.py`)**:
   - Primary checkpoint selection on `val_macro_f1` with `val_loss` tie-breaker (`best_epoch = 22`, early stopped at Ep `29`, `val_macro_f1 = 0.9781`, `val_loss = 0.1340`).
   - Phase 1 (Ep 1–4): frozen backbone (`BatchNorm` in `eval()`), `fc lr = 3e-4`. Phase 2 (Ep 5–30): `layer4 + fc` unfrozen (`conv1–layer3` `BatchNorm` in `eval()`), 2-epoch warmup (Ep 5–6), zero-lag cosine decay (`fc=1e-4, layer4=2e-5`), class-weighted `CrossEntropyLoss(label_smoothing=0.05)`, `eff_batch = 16`, `peak_vram = 344.7 MB`.
   - Validation-only multiclass temperature scaling (`T = 0.4333`) reduced Test **ECE 5×** (`0.08400 → 0.01702`) and **Brier** (`0.06047 → 0.04516`).

---

## 3. Dataset Distribution (Candidate 8 Locked Manifest)

| Category (Backend Index) | Train (Imgs / Grps) | Val (Imgs / Grps) | Test (Imgs / Grps) | Test Auth / Synth |
| :--- | :---: | :---: | :---: | :---: |
| `0: government_id` | 347 / 319 | 80 / 69 | **74 / 69** | 33 / 41 |
| `1: certificate_of_indigency` | 160 / 86 | 29 / 19 | **31 / 19** | 17 / 14 |
| `2: electricity_bill` | 134 / 77 | 20 / 16 | **21 / 16** | 12 / 9 |
| `3: water_bill` | 124 / 57 | 14 / 12 | **17 / 13** | 10 / 7 |
| `4: medical_certificate` | 89 / 88 | 18 / 18 | **18 / 18** | 8 / 10 |
| **Total** | **854 / 627** | **161 / 134** | **161 / 135** | **80 / 81** |

---

## 4. Final Locked Test Evaluation (`N = 161`, FP32, Calibrated `T = 0.4333`)

### Overall Multiclass Metrics
- **Accuracy**: **`97.52%`** (`157 / 161`) · **Balanced Accuracy**: **`95.65%`**
- **Macro Precision / Recall / F1**: **`0.9666` / `0.9565` / `0.9607`**
- **Weighted Precision / Recall / F1**: **`0.9759` / `0.9752` / `0.9750`**
- **Macro OvR ROC-AUC**: **`0.9866`** · **Weighted OvR ROC-AUC**: **`0.9920`** · **Macro PR-AUC**: **`0.9735`**
- **Calibrated ECE**: **`0.01702`** *(Uncalibrated: `0.08400`)* · **Multiclass Brier**: **`0.04516`**
- **Inference Latency**: **`6.54 ms/img`** · **Model Size**: **`90.02 MB`** · **Peak Train VRAM**: **`344.7 MB`**

### Per-Class Performance
| Document Category | Precision | Recall | F1-Score | Support | Errors |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `government_id` | 1.0000 | 1.0000 | **1.0000** | 74 | 0 |
| `certificate_of_indigency` | 0.9394 | 1.0000 | **0.9688** | 31 | 0 |
| `electricity_bill` | 0.9524 | 0.9524 | **0.9524** | 21 | 1 → `water_bill` |
| `water_bill` | 0.9412 | 0.9412 | **0.9412** | 17 | 1 → `electricity_bill` |
| `medical_certificate` | 1.0000 | 0.8889 | **0.9412** | 18 | 2 → `certificate_of_indigency` |

### Subgroup & Shortcut-Learning Diagnostics
- **Authentic Only (`n=80`)**: `95.00%` Accuracy / `0.9237` Macro F1 · **Physical/Scan (`n=69`)**: `94.20%` Acc · **Photocopy (`n=11`)**: `100.00%` Acc · **Synthetic (`n=81`)**: `100.00%` Acc.
- **Shortcut Ablations**:
  - **Full Image**: `97.52%` Acc / `0.9607` Macro F1 / `0.9866` ROC-AUC
  - **`center_crop_70` (document interior only)**: **`93.17%` Acc / `0.9060` Macro F1 / `0.9771` ROC-AUC**
  - **`jpeg50_blur` (heavy compression + blur)**: **`95.65%` Acc / `0.9404` Macro F1 / `0.9962` ROC-AUC**
  - **`background_only_70` (central 70% blacked out)**: drops to **`59.01%` Acc / `0.4837` Macro F1** (confirming primary reliance on internal document structure rather than external backgrounds).

### Documented Limitations for Chapter 4
1. **Repeated Physical ID Captures**: Without acquisition-time `physical_id_holder_id` metadata, repeated smartphone captures of the same physical ID card could not be deterministically collapsed beyond perceptual/filename grouping.
2. **Mixed Authentic + Synthetic Corpus**: Approximately half of the test set (`81/161`) consists of synthetic documents; authentic-only accuracy (`95.00%`, Macro F1 `0.9237`) is therefore reported separately alongside overall metrics.

---

## 5. Saved Candidate 8 Deliverables
- **Scripts**: `experiments/scripts/prepare_resnet50_candidate8.py` · `experiments/scripts/train_resnet50_candidate8.py`
- **Dataset**: `data/processed/classification/resnet50_candidate8/manifest_candidate8_locked.csv` · `data/processed/classification/resnet50_candidate8/dataset_audit_summary.json`
- **Model & Metrics**: `models/phase_01/resnet50_candidate8/best_model.pt` · `models/phase_01/resnet50_candidate8/training_config.json` · `models/phase_01/resnet50_candidate8/training_metrics.csv` · `models/phase_01/resnet50_candidate8/test_predictions.csv` · `models/phase_01/resnet50_candidate8/evaluation_metrics.json`
- **300-DPI Figures**: `models/phase_01/resnet50_candidate8/resnet50_c8_evaluation_300dpi.png` · `models/phase_01/resnet50_candidate8/resnet50_c8_gradcam_300dpi.png`
