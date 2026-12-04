# OFPHIL — Final Stage 4A & Stage 4B V3 Scientific Verification Report

This is a **read-only empirical verification** of the remodeled `EfficientNetV2-S` V3 models (`stage4a_efficientnetv2s_v3` and `stage4b_efficientnetv2s_v3`). No raw images, annotations, locked manifests, or checkpoints were modified, and no additional training was initiated.

All raw metrics and audit tables are stored in `reports/stage4ab_v3_scientific_verification.json`, with supporting 300-DPI figures in `reports/stage4a_v3_calibration_300dpi.png` and `reports/stage4ab_v3_gradcam_300dpi.png`.

---

## 1. Source Identity Grouping & Historical Exposure Audit

### Stage 4A V3 (`493` images → `387` reported groups)
- **Group size distribution**: `356` singleton groups, `31` multi-image groups (median size `1.0`, max `24`), `0` cross-split `group_id` overlaps.
- **Per-split counts**:
  - **Train**: `297` imgs / `223` groups (`126` Auth [`111` grps], `171` Manip [`114` grps])
  - **Val**: `98` imgs / `77` groups (`42` Auth [`37` grps], `56` Manip [`40` grps])
  - **Test**: `98` imgs / `87` groups (`42` Auth [`38` grps], `56` Manip [`49` grps])
- **Newly Collected Physical IDs (Critical Finding)**:
  - `philid`: `120` imgs → `100` groups (`Train: 68, Val: 35, Test: 17`)
  - `license`: `146` imgs → `97` groups (`Train: 90, Val: 29, Test: 27`)
  - `umid`: `40` imgs → `39` groups (`Train: 21, Val: 10, Test: 9`)
  - `passport`: `116` imgs → `88` groups (`Train: 76, Val: 12, Test: 28`)
  - **Conclusion**: Relying on sequential filename stems (`lic_p_001.jpg`, `lic_p_002.jpg`, …) + `dHash-64 <= 10` did **not** collapse repeated captures, front/back sides, or angle/lighting variations of the same physical ID card into a single holder group. Without explicit physical ID-holder provenance metadata, independent ID-holder counts cannot be guaranteed to equal `387`.
- **Historical V2 Exposure**: Of the `98` Stage 4A V3 test images, **`54` were in V2 Train**, `24` in V2 Val, and `20` in V2 Test. The V3 test split is therefore **not** genuinely unseen relative to historical V2 development.

### Stage 4B V3 (`650` images → `176` reported groups)
- **Group size distribution**: `82` singleton groups, `94` multi-image groups (median size `2.0`, **max group size `324`**), `0` cross-split `group_id` overlaps.
- **Historical V2 Exposure**: Of the `72` Stage 4B V3 test images, **`36` were in V2 Train**, `15` in V2 Val, and `21` in V2 Test.

---

## 2. Shortcut-Learning Audit (V2 vs. V3 Empirical Comparison)

| Ablation Mode (Locked Test Set) | Stage 4A V3 ROC-AUC | Stage 4A V3 Acc / F1 | Stage 4B V3 ROC-AUC | Stage 4B V3 Acc / F1 |
| :--- | :---: | :---: | :---: | :---: |
| **Full V3 Cropped Image** | 0.9796 | 97.96% / 0.9821 | 1.0000 | 100.00% / 1.0000 |
| **Background-Only (Center 70% Masked)** | **0.5089** *(V2: 0.7147)* | 43.88% / 0.0351 | **1.0000** *(V2: 0.9971)* | **100.00% / 1.0000** |
| **Document-Only Center Crop (Inner 70%)** | **0.9932** | 96.94% / 0.9735 | 1.0000 | 100.00% / 1.0000 |
| **JPEG Q=50 + Gaussian Blur (5×5)** | 0.9724 | 88.78% / 0.8932 | 1.0000 | 100.00% / 1.0000 |

### Empirical Conclusions
- **Stage 4A V3 — Background Shortcut Genuinely Eliminated**: Masking the central 70% drops ROC-AUC from `0.7147` (V2) to **`0.5089`** (chance level; `TN=42, FP=0, FN=55, TP=1`), whereas keeping only the inner 70% document interior yields **`0.9932` ROC-AUC**. Under `JPEG Q=50 + Blur`, recall drops (`0.9821 → 0.8214`, `FN: 1 → 10`), indicating partial reliance on high-frequency forensic/synthetic cues.
- **Stage 4B V3 — Shortcut Learning NOT Reduced**: Even with the central 70% completely blacked out, Stage 4B V3 still achieves **`1.0000` ROC-AUC and `100.00%` accuracy** (`TN=41, FP=0, FN=0, TP=31`), and `boundary_detected` fired asymmetrically (`59.37%` Manipulated vs. `35.64%` Authentic). Domain harmonization (`512px JPEG Q=90`) did **not** eliminate outer-border/layout/synthetic-generation shortcuts in Stage 4B.
- **Grad-CAM Visual Evidence**: Saved at `reports/stage4ab_v3_gradcam_300dpi.png`.

---

## 3. Stage 4B Evaluation Coverage Investigation

- **Why Test Dropped from `130` (V2) to `72` (V3)**: Perceptual chaining (`dHash <= 10`) merged `324` template-similar documents into a single giant connected component (`max_group_size = 324`), which was placed in Train (`506` Train imgs vs. `72` Val and `72` Test).
- **Per-Category Class & Group Coverage**:

| Document Category | Train (Auth / Manip imgs [grps]) | Val (Auth / Manip imgs [grps]) | Test (Auth / Manip imgs [grps]) |
| :--- | :---: | :---: | :---: |
| `certificate_of_indigency` | 66 / 87 [18 / 6] | 28 / 7 [13 / 1] | 26 / 3 [11 / 1] |
| `electricity_bill` | 63 / 70 [14 / 8] | 6 / 3 [3 / 3] | 6 / 7 [3 / 4] |
| `medical_certificate` | 54 / 28 [12 / 28] | **0** / 22 [**0** / 18] | **0** / 20 [**0** / 20] |
| `water_bill` | 39 / 99 [9 / 2] | 6 / **0** [2 / **0**] | 9 / **1** [5 / **1**] |

- **Recommended Group-Aware Evaluation Strategy**: Do not move individual images across splits. Instead, break the `324`-image false-positive template chain using stricter source provenance + `pHash/dHash` verification, and run **5-fold Stratified Group K-Fold** across development data so every document category has both authentic and manipulated groups evaluated out-of-fold.

---

## 4. Stage 4A Probability Calibration (Validation-Only Temperature Scaling)

- **Root Cause of High Uncalibrated ECE (`0.24169`)**: At best epoch `5`, logits were under-confident (`val median |logit| = 1.1639`, `test median |logit| = 1.1165`) plus one extreme negative outlier logit (`min = -3681.76` on a single test image).
- **Temperature Scaling Fit on Val Only**: Optimal temperature **`T = 0.1461`**, validation-selected calibrated threshold **`0.77`**.

| Metric (Stage 4A V3 Locked Test, N=98) | Uncalibrated (`thresh=0.55`) | Temperature-Scaled (`T=0.1461, thresh=0.77`) |
| :--- | :---: | :---: |
| **Accuracy / Balanced Acc** | 97.96% / 97.92% | **97.96% / 97.92%** |
| **Precision / Recall / F1** | 0.9821 / 0.9821 / 0.9821 | **0.9821 / 0.9821 / 0.9821** |
| **ROC-AUC / PR-AUC** | 0.9796 / 0.9903 | **0.9796 / 0.9903** |
| **Brier Score** | 0.08495 | **0.03284** *(2.6× better)* |
| **ECE** | 0.24167 | **0.03673** *(6.6× better)* |
| **NLL (BCE Loss)** | 0.46846 | **0.25803** |
| **Confusion Matrix** | `TN=41, FP=1, FN=1, TP=55` | `TN=41, FP=1, FN=1, TP=55` |

- **Reliability Diagram & Confidence Distribution**: Saved at `reports/stage4a_v3_calibration_300dpi.png`.

---

## 5. Numerical & Training Curve Verification

- **Stage 4A V3 Confusion Matrix**: Recomputed from `test_predictions.csv` and fresh FP32 inference → **`TN=41, FP=1, FN=1, TP=55`** (verified exact match). Training curve: best epoch `5/12` (`train_loss=0.3853, val_loss=0.2998, val_pr_auc=1.0000`, no overfitting at checkpoint).
- **Stage 4B V3 Confusion Matrix**: Recomputed from `test_predictions.csv` and fresh FP32 inference → **`TN=41, FP=0, FN=0, TP=31`** (verified exact match). Training curve: best epoch `14/21` (`train_loss=0.0943, val_loss=0.0805, val_pr_auc=1.0000`).

---

## 6. Final Acceptance Verdicts

- **Stage 4A V3 (ID Forgery Detection)**: **`VALID WITH DOCUMENTED LIMITATIONS`**
  - *Justification*: Background shortcut was genuinely reduced to chance (`0.7147 → 0.5089`), inner-document ROC-AUC is `0.9932`, numerical metrics are verified exact, and validation-only temperature scaling (`T=0.1461`) reduces ECE from `0.2417` to `0.0367`. Chapter 4 must explicitly disclose: (1) physical ID-holder provenance was not available to collapse all repeated captures (`387` groups for `493` images), (2) `54/98` V3 test images were previously in V2 Train, and (3) manipulated IDs are synthetic.
- **Stage 4B V3 (Document Manipulation Detection)**: **`REQUIRES CRITICAL CORRECTION`**
  - *Justification*: (1) `background_only_70` ROC-AUC is **`1.0000`** (`100%` accuracy with the central 70% blacked out), proving severe border/layout/synthetic shortcut learning persists; (2) a single `324`-image perceptual chain collapsed the test set to `72` images and left `medical_certificate` with **`0` authentic test samples** (`0/20`) and `water_bill` with only `1` manipulated test sample; and (3) `36/72` V3 test images were previously in V2 Train.
