# Stage 4A & Stage 4B — Leakage Correction, Optimization & Robustness Report

## 1. Comprehensive Leakage & Modality Audit Findings
- **Stage 4A (`443` images → `318` v2 groups):** Historical split contained **93** cross-split near-duplicate pairs (`dHash <= 10`) and **1** cross-split same-card pair (`lic_p_001.jpg` vs `lic_p_002.jpg`). Modality confound: Authentic = `45.75%` grayscale / `100%` JPG / `52.94%` EXIF vs. Synthetic = `0.0%` grayscale / `97.24%` PNG / `0.0%` EXIF.
- **Stage 4B (`670` images → `323` v2 groups):** Historical split contained **732** cross-split near-duplicate pairs (`dHash <= 10`). Modality confound: Authentic = `45.82%` grayscale / `100%` JPG / `49.50%` EXIF vs. Synthetic = `2.43%` grayscale / `21.83%` PNG / `0.0%` EXIF.
- **Corrected v2 Splits (`stage4a_corrected_manifest_v2.csv`, `stage4b_corrected_manifest_v2.csv`):** **0** cross-split exact SHA-256 duplicates, **0** cross-split near-duplicates (`dHash <= 10`), **0** cross-split group overlap.

## 2. Historical vs. Leakage-Controlled Test Results (Not Directly Equivalent — Different Test Splits)
| Stage | Experiment | `n_test` | Accuracy (95% CI) | Macro-F1 (95% CI) | ROC-AUC | PR-AUC | TP / TN / FP / FN |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stage 4A** | Exp A: Historical (Leaked) | 66 | 0.9848 | 0.9831 | 1.0000 | — | Historical archive |
| **Stage 4A** | Exp B: Corrected (No Aug) | 74 | **0.9459** `[0.8919, 0.9865]` | **0.9396** `[0.8738, 0.9853]` | 0.9944 | 0.9971 | `47/23/3/1` |
| **Stage 4A** | Exp C: Corrected (+ Aug) | 74 | **0.9324** `[0.8784, 0.9865]` | **0.9221** `[0.8433, 0.9846]` | 0.9736 | 0.9831 | `48/21/5/0` |
| **Stage 4B** | Exp A: Historical (Leaked) | 101 | 1.0000 | 1.0000 | 1.0000 | — | Historical archive |
| **Stage 4B** | Exp B: Corrected (No Aug) | 92 | **0.8261** `[0.7391, 0.9022]` | **0.8134** `[0.7243, 0.8907]` | 0.9938 | 0.9923 | `26/50/0/16` |
| **Stage 4B** | Exp C: Corrected (+ Aug) | 92 | **0.837** `[0.7609, 0.913]` | **0.828** `[0.7434, 0.9035]` | 0.9857 | 0.9818 | `28/49/1/14` |

## 3. Experiment D — Degradation Robustness (Exp C Held-Out Test)
- **Stage 4A:** Clean `93.24%` | Blur `93.24%` | JPEG Q35 `93.24%` | Grayscale `93.24%` | Low-Res+Dim `93.24%`
- **Stage 4B:** Clean `83.70%` | Blur `84.78%` | JPEG Q35 `81.52%` | Grayscale `77.17%` | Low-Res+Dim `86.96%`

## 4. Limitations & Defense Framing
- Augmentation reduces color/compression shortcuts but does not eliminate the underlying acquisition-modality gap (authentic photocopies vs. digital synthetic renders).
- Results measure **synthetic-document classification**, not real-world counterfeit detection (0 real-world counterfeit samples in the dataset).
- All experiments ran on CPU (0 GPU VRAM) to preserve the concurrently running Mask R-CNN job.
