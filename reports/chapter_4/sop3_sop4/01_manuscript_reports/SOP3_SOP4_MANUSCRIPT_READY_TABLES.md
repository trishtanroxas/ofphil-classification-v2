# Chapter 4 SOP 3 & SOP 4 — Manuscript-Ready Tables

## Table 4.x. 10-Fold Stratified Group CV Performance (27-Predictor V2 Calibrated)

| Model | Accuracy (Mean ± SD) | Precision | Recall | F1-Score | ROC-AUC | Brier | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| CatBoost | 0.9439 ± 0.0807 | 0.9317 | 0.9728 | 0.9492 ± 0.0702 | 0.9883 | 0.0459 | 0.0769 |
| EBM | 0.9303 ± 0.1101 | 0.9433 | 0.9324 | 0.9278 ± 0.1192 | 0.9833 | 0.0531 | 0.1136 |
| Soft-Voting Ensemble | 0.9453 ± 0.0817 | 0.9343 | 0.9728 | 0.9505 ± 0.0711 | 0.9823 | 0.0436 | 0.0907 |

## Table 4.x. Pooled Out-of-Fold Performance (n = 733; 27-Predictor V2 vs. 23-Predictor Ablation)

| Model | Schema | Accuracy | Precision | Recall | F1-Score | ROC-AUC | Brier | ECE | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| CatBoost | 27-predictor V2 (Calibrated) | 0.9441 | 0.9203 | 0.9728 | 0.9458 | 0.9814 | 0.0458 | 0.0393 | 334 / 31 / 10 / 358 |
| EBM | 27-predictor V2 (Calibrated) | 0.9304 | 0.9295 | 0.9321 | 0.9308 | 0.9816 | 0.0529 | 0.0620 | 339 / 26 / 25 / 343 |
| Soft-Voting Ensemble | 27-predictor V2 (Calibrated) | 0.9454 | 0.9227 | 0.9728 | 0.9471 | 0.9804 | 0.0435 | 0.0581 | 335 / 30 / 10 / 358 |
| CatBoost | 23-predictor V2 Ablation (Calibrated) | 0.9345 | 0.9188 | 0.9538 | 0.9360 | 0.9826 | 0.0459 | 0.0419 | 334 / 31 / 17 / 351 |
| EBM | 23-predictor V2 Ablation (Calibrated) | 0.9100 | 0.9171 | 0.9022 | 0.9096 | 0.9786 | 0.0528 | 0.0688 | 335 / 30 / 36 / 332 |
| Soft-Voting Ensemble | 23-predictor V2 Ablation (Calibrated) | 0.9372 | 0.9215 | 0.9565 | 0.9387 | 0.9818 | 0.0447 | 0.0512 | 335 / 30 / 16 / 352 |
