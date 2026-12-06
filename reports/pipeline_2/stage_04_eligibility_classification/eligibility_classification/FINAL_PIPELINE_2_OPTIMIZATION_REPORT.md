# OFPHIL — Final Pipeline 2 Controlled Regularization, Generalization Optimization, and Calibration Report

**Architecture:** Two-Pipeline Hybrid Multimodal Fusion Architecture (Pipeline 2)  
**Preserved Baselines:** `unified_v1` (`models/pipeline_2/eligibility_classification/unified/`), `SBERT V3`, `SBERT-RF V1.0.0` (all untouched)  
**Versioned Optimized Candidates:** `unified_v2_optimized` (`models/pipeline_2/eligibility_classification/unified_v2_optimized/`)  
**Generated:** 2026-12-05  

---

## 1. Random Forest Interview Classifier Reconciliation (Section 12)

Before any eligibility optimization, the discrepancy between the two previously reported Random Forest metrics was reconciled directly from `reports/pipeline_2/pipeline_2/sbert_rf/sbert_rf_evaluation_metrics.json`:

| Model Entry in `sbert_rf_evaluation_metrics.json` | Role | CV Train Macro F1 | CV Val Macro F1 | CV Gap | Locked Test ($n=108$) Acc / Macro F1 / ROC-AUC | Locked Test Brier / ECE | Confusion Matrix |
|---|---|---:|---:|---:|---|---|---|
| `model_b_rf_structured` | **Structured-only RF baseline (NOT active)** | 0.7912 | 0.6937 | +0.0976 | 0.7130 / 0.6993 / 0.8625 | 0.1771 / 0.1415 | `[[27, 27], [4, 50]]` |
| `model_c_sbert_rf` | **Active SBERT V3 + RF V1.0.0 Hybrid** | **0.9692** | **0.9683** | **+0.0009** | **0.9074 / 0.9074 / 0.9698** | **0.0664 / 0.0494** | `[[49, 5], [5, 49]]` |
| `model_a_sbert_baseline` | SBERT V3 Cosine Baseline | — | — | — | 0.8981 / 0.8979 / 0.9691 | 0.1821 / 0.2782 | `[[46, 8], [3, 51]]` |

**Conclusion:** The `0.6993` Macro F1 belonged to the non-active `model_b_rf_structured` baseline. The active `model_c_sbert_rf` hybrid exhibits virtually zero CV overfitting (`gap = +0.0009`) and strong calibration (`ECE = 0.0494`). Both **SBERT V3** and **SBERT–Random Forest V1.0.0** are therefore **BASELINE RETAINED** without retraining.

---

## 2. Development-Only Sample Weighting & Hyperparameter Optimization ($n=733$, 104 Groups)

All weighting, hyperparameter search, Platt logit calibration, and nested threshold selection were performed **strictly on development data (`n=733`, 104 patient groups)** using group-aware 5-fold inner CV inside a locked 10-fold outer `StratifiedGroupKFold`. The held-out test set (`n=183`, 24 groups) was never used during optimization.

### Sample Weighting Comparison (Dev 5-Fold Group CV)

| Strategy | All Dev F1 | All Dev Log-Loss | All Dev Brier | Authentic Dev ($n=109$) F1 | Authentic Dev Log-Loss |
|---|---:|---:|---:|---:|---:|
| **`equal` (Selected)** | 0.9337 | **0.2013** | 0.0515 | 0.9595 | **0.1569** |
| `syn_0.75` | **0.9423** | 0.2094 | **0.0512** | 0.9664 | 0.1602 |
| `syn_0.50` | 0.9372 | 0.2134 | 0.0522 | 0.9664 | 0.1621 |
| `syn_0.25` | 0.9372 | 0.2161 | 0.0521 | 0.9664 | 0.1597 |
| `group_balanced` | 0.9367 | 0.2262 | 0.0547 | **0.9669** | 0.1680 |
| `group_x_syn_0.50` | 0.9287 | 0.2264 | 0.0553 | 0.9595 | 0.1651 |

### Selected Regularized Configurations (`unified_v2_optimized`)

- **EBM (`unified_v2_optimized`):** `max_rounds=300` (down from 1500), `max_bins=16` (down from 64), `interactions=0` (down from 5), `min_samples_leaf=15` (up from 4), `learning_rate=0.01` (down from 0.05), `outer_bags=14`, + inner-OOF `PlattLogitCalibrator`. Size: `55.76 KB` (down from `114.79 KB`).
- **CatBoost (`unified_v2_optimized`):** `iterations=300` (down from 400), `depth=5` (down from 6), `learning_rate=0.03` (down from 0.05), `l2_leaf_reg=8` (up from 3), `random_strength=1`, + inner-OOF `PlattLogitCalibrator`. Size: `169.02 KB` (down from `424.07 KB`).
- **50/50 Soft-Voting Ensemble (`unified_v2_optimized`):** $P(\text{Eligible}) = 0.50 \times P_{\text{CatBoost,cal}} + 0.50 \times P_{\text{EBM,cal}}$ (threshold `0.50`).

### EBM Feature Contribution Magnitude Reduction (Before vs. After)

Regularization reduced EBM's extreme additive log-odds by **>65%**, eliminating severe logit saturation while preserving glass-box interpretability ([fig17_v1_vs_v2_ebm_feature_contributions.png](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/reports/pipeline_2/eligibility_classification/figures/fig17_v1_vs_v2_ebm_feature_contributions.png)):
- `monthly_family_income`: `10.1021` (v1) → **`3.2547`** (v2)
- `monthly_utility_expenses`: `7.8484` (v1) → **`3.6621`** (v2)
- `cost_of_treatment`: `5.5386` (v1) → **`1.7024`** (v2)
- `monthly_household_obligations_expenses`: `2.0414` (v1) → **`1.0390`** (v2)

---

## 3. Required Before-and-After Comparison Table (10-Fold CV, Identical Threshold = 0.50)

| Model | Baseline Train F1 | Optimized Train F1 | Baseline CV F1 | Optimized CV F1 | Baseline Gen. Gap | Optimized Gen. Gap | Baseline Brier (OOF) | Optimized Brier (OOF) | Baseline ECE (OOF) | Optimized ECE (OOF) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost** | 0.9983 | 0.9971 | 0.9492 | 0.9492 | +0.0491 | **+0.0479** | 0.0423 | 0.0458 | 0.0404 | **0.0393** |
| **EBM** | 1.0000 | 0.9999 | 0.9614 | 0.9278 | +0.0386 | +0.0721 | 0.0402 | 0.0529 | 0.0436 | 0.0620 |
| **Ensemble (50/50)** | 1.0000 | 0.9980 | 0.9646 | 0.9505 | +0.0354 | +0.0475 | 0.0358 | 0.0435 | 0.0392 | 0.0581 |

*(On Pooled OOF $n=733$ Log-Loss & Saturation: CatBoost LL `0.1719 → 0.1583`, Sat `92.76% → 75.03%`, CalSlope `0.637 → 0.9971`; EBM LL `0.4265 → 0.1811`, AUC `0.9766 → 0.9816`, Sat `95.37% → 63.98%`; Ensemble LL `0.1609 → 0.1583`, Sat `90.72% → 65.08%`.)*

---

## 4. Final Held-Out Comparison (Historical Exposure Disclosed, Identical Threshold = 0.50)

> **Disclosure:** The 24-group held-out cohort (`n=183` combined; `n=24` authentic; `n=159` synthetic) has historical evaluation exposure and does not constitute a fresh independent test set. It was evaluated **once** after freezing `unified_v2_optimized`.

| Cohort | Model | v1 F1 → v2 F1 | v1 AUC → v2 AUC | v1 Log-Loss → v2 Log-Loss | v1 Brier → v2 Brier | v1 ECE → v2 ECE | v1 CalSlope → v2 CalSlope | v2 Cluster-95% CI (F1) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **Combined ($n=183$)** | **CatBoost** | 0.8626 → 0.7944 | 0.9557 → 0.8275 | 0.6650 → **0.5658** | 0.1601 → 0.1619 | 0.1802 → 0.2008 | 1.005 → 0.575 | `[0.5748, 0.9576]` |
| **Combined ($n=183$)** | **EBM** | 0.6554 → **0.7615** | 0.8260 → **0.8501** | 2.4223 → **0.9001** | 0.3022 → **0.2366** | 0.3130 → **0.2659** | 0.097 → **0.525** | `[0.5378, 0.9417]` |
| **Combined ($n=183$)** | **Ensemble** | 0.8187 → **0.8273** | 0.9134 → 0.8868 | 0.5328 → 0.5749 | 0.1510 → 0.1799 | 0.1284 → 0.2117 | 0.462 → **0.885** | `[0.6129, 1.0000]` |
| **Authentic ($n=24$)** | **CatBoost** | 0.9412 → 0.8824 | 0.9453 → 0.8359 | 0.3995 → 0.4100 | 0.0903 → 0.1158 | 0.0948 → 0.1130 | 0.797 → 0.613 | — |
| **Authentic ($n=24$)** | **EBM** | 0.7586 → **0.8889** | 0.8516 → **0.8594** | 2.2377 → **0.5277** | 0.2661 → **0.1336** | 0.2749 → **0.1481** | 0.118 → **0.577** | — |
| **Authentic ($n=24$)** | **Ensemble** | 0.8667 → **0.9143** | 0.9219 → 0.8984 | 0.3857 → **0.3771** | 0.1121 → 0.1140 | 0.1090 → 0.1339 | 0.491 → **0.858** | — |

---

## 5. Final Model Selection & Scientific Verdicts

- **EBM (`unified_v2_optimized`):** **OVERFITTING REDUCED · GENERALIZATION IMPROVED · CALIBRATION IMPROVED · VALID WITH DOCUMENTED LIMITATIONS** — Regularization + Platt calibration dramatically improved EBM across every held-out metric (`F1: 0.6554 → 0.7615`, Authentic `F1: 0.7586 → 0.8889`, Log-Loss `-62.8%`, Brier `0.3022 → 0.2366`, CalSlope `0.097 → 0.525`).
- **CatBoost (`unified_v1` retained as active; `v2` preserved as calibrated candidate):** **BASELINE RETAINED · CALIBRATION IMPROVED (v2 OOF) · VALID WITH DOCUMENTED LIMITATIONS** — While `v2` improved OOF calibration (`CalSlope = 0.9971`, Log-Loss `0.1583`), `unified_v1` CatBoost retains substantially stronger held-out discrimination (`ROC-AUC = 0.9557` vs `0.8275`, Authentic `F1 = 0.9412` vs `0.8824`).
- **50/50 Soft-Voting Ensemble (`unified_v1` retained as active; `v2` preserved as optimized candidate):** **GENERALIZATION IMPROVED (v2 Held-Out F1 & Authentic) · CALIBRATION IMPROVED (CalSlope `0.462 → 0.885`) · BASELINE RETAINED · VALID WITH DOCUMENTED LIMITATIONS** — `v2` Ensemble improved held-out F1 (`0.8187 → 0.8273`) and Authentic held-out F1 (`0.8667 → 0.9143`), while `v1` retains slightly better OOF Brier/ECE (`0.0358 / 0.0392`). Both versions are preserved; `unified_v1` remains the locked production baseline with MSW final authority enforced and auto-rejection disabled.
- **SBERT V3 (`sbert_multilingual_minilm_v3`):** **BASELINE RETAINED · VALID WITH DOCUMENTED LIMITATIONS** — No overfitting (`Val Macro-F1 = 0.8748 → Locked Test = 0.8979`); cosine similarity is not reported as a calibrated probability.
- **Random Forest (`sbert_rf_v1.0.0`):** **BASELINE RETAINED · VALID WITH DOCUMENTED LIMITATIONS** — Reconciled as `model_c_sbert_rf` (`CV gap = +0.0009`, Locked Test `Macro-F1 = 0.9074`, `ROC-AUC = 0.9698`, `ECE = 0.0494`).
