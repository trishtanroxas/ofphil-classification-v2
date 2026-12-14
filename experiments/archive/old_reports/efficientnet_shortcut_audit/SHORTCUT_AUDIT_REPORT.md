# EfficientNetV2-S Shortcut Learning & Evaluation Integrity Audit

> **Key Finding**: The 100% validation and test performance is **NOT** caused by code bugs, label leakage, or split overlap (Phase 1 **PASS**). Instead, Phase 2 & 3 prove **severe acquisition/domain shortcut learning**: even a linear classifier on **metadata/statistics alone** or **32×32 downsampled images / border-only pixels** achieves near-perfect separation between authentic mobile-camera photographs and digitally rendered synthetic documents.

---

## Phase 1: Evaluation Integrity — **PASS**
- **Ground-truth verification**: 217 / 217 rows in `test_predictions.csv` match `efficientnet_training_manifest.csv` exactly.
- **Live inference verification**: Re-running `best_efficientnetv2s_v9_prepared.pt` on 8 test samples matched saved probabilities with max absolute difference = `0.000496`.
- **Zero group leakage**: `train∩val = 0`, `train∩test = 0`, `val∩test = 0`.
- **Single-label confusion matrix warning**: Caused solely by `government_id/umid` in `per_subcategory_govid_test_metrics.csv`, which has `n=1` (`0` authentic, `1` synthetic). Using `labels=[0, 1]` yields `TN=0, FP=0, FN=0, TP=1`, with `specificity` and `roc_auc` properly reported as undefined (`None`).
- **Independently recomputed test metrics**: Accuracy = `1.0`, Balanced Acc = `1.0`, Macro F1 = `1.0`, ROC-AUC = `1.0`, CM = `[75, 0, 0, 142]`.

---

## Phase 2: Dataset Shortcut Investigation
Authentic (`authentic_institutional_document`) and Synthetic (`synthetic_research_document`) differ systematically across acquisition and rendering properties:

|  | Authentic | Synthetic |
| --- | --- | --- |
| proc_w | 2280.0361 | 1085.0189 |
| proc_h | 3470.01 | 1313.8803 |
| aspect_ratio | 0.7396 | 0.8985 |
| bytes_per_pixel | 0.2371 | 0.332 |
| brightness_mean | 164.152 | 159.039 |
| contrast_std | 42.036 | 35.1024 |
| sat_mean | 31.4174 | 32.9692 |
| border_brightness | 0.57 | 0.5537 |
| border_std | 0.1631 | 0.1751 |
| border_interior_diff | 0.1779 | 0.1339 |
| lap_var_64 | 960.6109 | 1394.9101 |
| hf_noise_64 | 6.7558 | 8.5606 |
| doc_area_ratio | 0.8352 | 0.9681 |
| was_cropped | 0.1603 | 0.0147 |
| has_exif_raw | 0.7194 | 0.0 |
| orig_is_png | 0.0 | 0.3908 |

- **Acquisition source**: Authentic images are real mobile-camera photographs (higher resolution, natural lighting/shadows, EXIF metadata in raw files, higher border texture variance, 16.0% cropped). Synthetic images are digitally rendered exports (tightly framed, lower native resolution, 0% raw EXIF, 56.8% originally `.png`, 1.5% cropped).

---

## Phase 3: Lightweight Shortcut Experiments (Train → Val Only)
| experiment | train_n | val_n | accuracy | balanced_accuracy | macro_f1 | roc_auc |
| --- | --- | --- | --- | --- | --- | --- |
| 1a. Metadata & Image Stats Only (LogReg) | 609.0 | 149.0 | 0.9799 | 0.9798 | 0.9799 | 0.9995 |
| 1b. Metadata & Image Stats Only (RandomForest) | 609.0 | 149.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| 2a. Low-Res 32x32 RGB (LogReg) | 609.0 | 149.0 | 0.8523 | 0.8519 | 0.8515 | 0.9577 |
| 2b. Low-Res 64x64 RGB (LogReg) | 609.0 | 149.0 | 0.9128 | 0.9125 | 0.9126 | 0.9723 |
| 3. Background/Border-Only 10% Frame (LogReg) | 609.0 | 149.0 | 0.8389 | 0.8383 | 0.8373 | 0.9449 |
| 4. Grayscale 32x32 (LogReg) | 609.0 | 149.0 | 0.8054 | 0.8048 | 0.8036 | 0.9279 |
| 5. Document-Interior 60% Crop 32x32 (LogReg) | 609.0 | 149.0 | 0.8188 | 0.8187 | 0.8188 | 0.8829 |
| 6. Template-Disjoint 32x32 RGB (1/group) | 581.0 | 135.0 | 0.8963 | 0.8933 | 0.8946 | 0.9647 |

**Interpretation**: Because simple linear/tree models on **basic image statistics alone**, **32×32 thumbnails**, **10% border-only pixels**, and **grayscale 32×32** already achieve very high Macro F1 and ROC-AUC without reading fine document security features, a deep CNN like EfficientNetV2-S trivially exploits these domain-level acquisition cues in Epoch 1.

---

## Phase 4: Model Explainability (Grad-CAM on Validation Samples)
See `fig_phase4_gradcam_validation.png` (authentic samples blurred for privacy). Quantitative border-vs-interior attention:

| sample_id | category | label_name | prob_synthetic | border_mean_attn | interior_mean_attn | border_to_interior_ratio |
| --- | --- | --- | --- | --- | --- | --- |
| EFF_0217 | government_id | Authentic | 0.018 | 0.095 | 0.339 | 0.28 |
| EFF_0198 | government_id | Synthetic | 0.9895 | 0.0876 | 0.1768 | 0.495 |
| EFF_0161 | certificate_of_indigency | Authentic | 0.0075 | 0.1221 | 0.3977 | 0.307 |
| EFF_0679 | certificate_of_indigency | Synthetic | 0.9997 | 0.2245 | 0.2559 | 0.877 |
| EFF_0242 | medical_certificate | Authentic | 0.0025 | 0.0898 | 0.3517 | 0.255 |
| EFF_0210 | medical_certificate | Synthetic | 0.9992 | 0.1879 | 0.2832 | 0.664 |
| EFF_0147 | electricity_bill | Authentic | 0.0084 | 0.0713 | 0.3917 | 0.182 |
| EFF_0343 | electricity_bill | Synthetic | 0.9947 | 0.035 | 0.2657 | 0.132 |
| EFF_0169 | water_bill | Authentic | 0.0036 | 0.0457 | 0.4192 | 0.109 |
| EFF_0795 | water_bill | Synthetic | 0.9994 | 0.2236 | 0.1418 | 1.576 |

---

## Phase 5: Scientific Verdict & Objective Recommendations
1. **Verdict**: The current dataset **does NOT** support evaluating real-world document tampering/forgery detection; it measures **physical-camera photograph vs. digital-synthetic render** separation.
2. **Do NOT deploy** this checkpoint as a real-world forgery detector without cross-domain validation.
3. **Recommended Dataset Improvements**:
   - **Matched Physical Acquisition (Print-and-Capture)**: Print synthetic documents on matching paper stock and photograph them using the same mobile cameras, lighting, and backgrounds as authentic documents.
   - **Controlled Provenance-Verified Manipulation Set**: Create intentionally manipulated documents from authentic base scans/photos (e.g., altered dates, names, amounts, signatures, seals) with documented provenance in `manifests/manipulation_provenance_manifest.csv`, then print-and-photograph or match capture pipelines.
   - **Independent Evaluation Protocol**: Evaluate on a held-out physical-capture / provenance-verified manipulation test set (including authentic UMID samples) without modifying the existing locked test set.
