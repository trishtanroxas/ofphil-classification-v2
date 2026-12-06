# OFPHIL — Pipeline 2 Comprehensive Overfitting and Generalization Audit

**Audit Mode:** Read-Only Scientific Verification (Zero checkpoints modified; zero dataset partitions altered; zero retraining performed.)  
**Scope:** CatBoost (`unified_v1`), Explainable Boosting Machine (`unified_v1`), 50/50 Soft-Voting Ensemble (`unified_v1`), plus read-only audit of SBERT V3 and Random Forest V1.0.0.  
**Generated:** 2026-12-05  

---

## 1. Executive Summary & Root-Cause Attribution

The observed drop from CV Validation F1 to Combined Held-Out F1 (`CatBoost: 0.9492 → 0.8125`, `EBM: 0.9614 → 0.6554`, `Ensemble: 0.9646 → 0.7905`) is **not caused by a single factor**, nor by data leakage. Empirical diagnostics isolate **four distinct, compounding causes**:

1. **Severe EBM Overfitting & Logit Saturation (`SIGNIFICANT OVERFITTING` + `THRESHOLD OR CALIBRATION ISSUE`):** EBM (`max_rounds=1500, max_bins=64, min_samples_leaf=4`) achieves `1.0000` training F1 with extreme additive log-odds (`monthly_family_income` mean |score| = `10.10`, `monthly_utility_expenses` = `7.85`, `diagnosis_severity` = `6.91`). On held-out data (`n=183`), `86.34%` of EBM probabilities are saturated (`<=0.05` or `>=0.95`), driving **Log-Loss = `2.4223`**, **ECE = `0.3130`**, and **Calibration Slope = `0.097`**.
2. **Clustered Patient-Group Shift & Synthetic Derivative Amplification (`DISTRIBUTION SHIFT`):** Adversarial validation separating `AUTHENTIC` vs `SYNTHETIC` using the 27 predictors yields **5-Fold Group ROC-AUC = `0.9647`**. Because each of the 24 held-out patient groups carries correlated synthetic derivatives, misclassifying just **2–3 unseen patient groups** creates massive row-level error spikes:
   - CatBoost (`thr=0.50`) gets **20/24 held-out patient groups 100% correct** (`Group Mean Acc = 0.8694`, `ROC-AUC = 0.9557`), while 3 groups (`MSW_FA_0925-01`: 12 FPs, `MSW_FA_0625-03`: 11 FPs, `MSW_FA_0625-01`: 4 FPs) account for **27 of 29 FPs**.
   - EBM (`thr=0.50`) gets **16/24 groups 100% correct**, while 1 single group (`MSW_FA_0725-01`) accounts for **19 of 33 FNs**.
3. **CatBoost Probability Overconfidence & Permissive Dev Threshold (`MILD OVERFITTING` + `THRESHOLD OR CALIBRATION ISSUE`):** CatBoost's held-out ranking remains strong (`ROC-AUC = 0.9557`), and its staged learning curve shows held-out Log-Loss is minimized at `iter=10` (`0.4305`) before climbing to `0.6650` at `iter=400` (calibration intercept `-3.688`). Additionally, transferring `thr=0.30` (selected on OOF) to held-out degrades CatBoost F1 from **`0.8626`** (at `thr=0.50`) to **`0.8125`** (+13 extra FPs).
4. **Ensemble Error Inheritance vs. Calibration Rescue:** On held-out (`n=183`, `thr=0.50`), CatBoost and EBM disagree on **34.97%** of cases with low error correlation (`r = 0.1058`; `13` both wrong, `16` CB-only wrong, `48` EBM-only wrong). The 50/50 ensemble rescues EBM's catastrophic calibration (**Log-Loss `2.4223 → 0.5328`**, **Brier `0.3022 → 0.1510`**, **ECE `0.3130 → 0.1284`**) but inherits a portion of EBM's 48 unique errors (`F1 = 0.8187` at `0.50`, `0.7905` at `0.49`).

---

## 2. Identical-Threshold Cohort Comparison (Threshold = 0.50)

Comparing all cohorts at an **identical `0.50` threshold** eliminates threshold-transfer distortion:

| Cohort | Model | Acc | F1 | ROC-AUC | Log-Loss | Brier | ECE | Sat (`<=.05 / >=.95`) | Cal. Slope / Int |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dev OOF Authentic ($n=109$) | CatBoost | 0.9541 | 0.9669 | 0.9733 | 0.1424 | 0.0362 | 0.0260 | 25.7% / 62.4% | 0.695 / +0.389 |
| Dev OOF Authentic ($n=109$) | EBM | 0.9633 | 0.9733 | 0.9792 | 0.2403 | 0.0262 | 0.0306 | 29.4% / 66.1% | 0.315 / +0.424 |
| Dev OOF Authentic ($n=109$) | Ensemble | 0.9817 | 0.9868 | 0.9757 | 0.1217 | 0.0236 | 0.0290 | 26.6% / 60.6% | 0.715 / +0.325 |
| Dev OOF Synthetic ($n=624$) | CatBoost | 0.9423 | 0.9406 | 0.9843 | 0.1771 | 0.0434 | 0.0440 | 47.8% / 45.8% | 0.632 / -0.399 |
| Dev OOF Synthetic ($n=624$) | EBM | 0.9551 | 0.9538 | 0.9761 | 0.4591 | 0.0426 | 0.0458 | 48.4% / 47.0% | 0.264 / -0.332 |
| Dev OOF Synthetic ($n=624$) | Ensemble | 0.9551 | 0.9544 | 0.9842 | 0.1678 | 0.0379 | 0.0409 | 47.8% / 43.6% | 0.627 / -0.420 |
| Held-Out Authentic ($n=24$) | CatBoost | **0.9167** | **0.9412** | **0.9453** | 0.3995 | **0.0903** | **0.0948** | 20.8% / 66.7% | 0.797 / -1.837 |
| Held-Out Authentic ($n=24$) | EBM | 0.7083 | 0.7586 | 0.8516 | 2.2377 | 0.2661 | 0.2749 | 37.5% / 45.8% | 0.118 / +0.844 |
| Held-Out Authentic ($n=24$) | Ensemble | 0.8333 | 0.8667 | 0.9219 | **0.3857** | 0.1121 | 0.1090 | 16.7% / 50.0% | 0.491 / +0.268 |
| Held-Out Synthetic ($n=159$) | CatBoost | **0.8302** | **0.8475** | **0.9578** | 0.7051 | 0.1706 | 0.1931 | 28.3% / 56.6% | 1.055 / -4.054 |
| Held-Out Synthetic ($n=159$) | EBM | 0.6604 | 0.6351 | 0.8246 | 2.4502 | 0.3076 | 0.3188 | 42.8% / 44.0% | 0.096 / -0.125 |
| Held-Out Synthetic ($n=159$) | Ensemble | 0.8050 | 0.8098 | 0.9138 | **0.5550** | **0.1568** | **0.1387** | 19.5% / 36.5% | 0.457 / -0.629 |
| Held-Out Combined ($n=183$) | CatBoost | **0.8415** | **0.8626** | **0.9557** | 0.6650 | 0.1601 | 0.1802 | 27.3% / 57.9% | 1.005 / -3.688 |
| Held-Out Combined ($n=183$) | EBM | 0.6667 | 0.6554 | 0.8260 | 2.4223 | 0.3022 | 0.3130 | 42.1% / 44.3% | 0.097 / -0.011 |
| Held-Out Combined ($n=183$) | Ensemble | 0.8087 | 0.8187 | 0.9134 | **0.5328** | **0.1510** | **0.1284** | 19.1% / 38.3% | 0.462 / -0.529 |

---

## 3. Comprehensive Data Leakage Audit & 115 vs. 119 Reconciliation

- **Exact 27-Feature Vector Duplicates:** `0` across all 916 records (`auth=0`, `syn=0`, `dev ∩ test = 0`).
- **Patient-Group Overlap:** `dev_test_patient_group_overlap = 0`; `cv_10fold_max_patient_group_overlap = 0`.
- **Reconciling 115 Authentic Groups (Unified) vs. 119 Unique Patients (`ofphil_authentic_patients.csv`):**
  - `14` patient IDs in `ofphil_authentic_patients.csv` do not appear as `AUTHENTIC` rows in `ofphil_unified_cleaned.csv`: `13` of those `14` appear in the unified dataset as `SYNTHETIC` derivatives, and `1` fallback name-DOB ID (`FALLBACK_LIGAYA|JOEL|9-NOV-76`) was normalized to `UNKNOWN_GROUP`.
  - `10` group IDs in unified `AUTHENTIC` (`UNKNOWN_GROUP` + 9 `MSW_FA_*26-*` encounter IDs) are not present in `ofphil_authentic_patients.csv`.
- **Document Availability Predictors:** Strong positive-class rates when `Present` vs `Absent` (`certificate_of_indigency`: 89.0% vs 10.2%; `referral_letter`: 90.9% vs 23.4%; `medical_record`: 87.9% vs 16.4%; `government_id`: 86.8% vs 27.4%). These are pre-decision intake indicators, not post-decision administrative fields, though their strong correlation reflects institutional completeness workflows.
- **Target-Derived / Post-Decision Fields:** Strictly excluded (`approved_financial_assistance`, `social_worker_assessment_rating`, `status`, `eligibility`, `patient_group`, `data_source_norm`).

---

## 4. Patient-Group-Aware Cluster-Bootstrap 95% Confidence Intervals (Threshold = 0.50)

Resampling **patient groups** (not correlated synthetic rows) reveals the true uncertainty:

| Model | OOF Cluster-95% CI (F1 / ROC-AUC) | Held-Out Cluster-95% CI (F1 / ROC-AUC) | Held-Out Group Mean Acc |
|---|---|---|---|
| CatBoost | `[0.8899, 0.9865]` / `[0.9564, 0.9984]` | `[0.6758, 0.9878]` / `[0.8337, 1.0000]` | **0.8694** (20/24 groups 100%) |
| EBM | `[0.9093, 0.9943]` / `[0.9372, 1.0000]` | `[0.3668, 0.9091]` / `[0.6023, 1.0000]` | 0.7056 (16/24 groups 100%) |
| Ensemble | `[0.9117, 0.9987]` / `[0.9535, 1.0000]` | `[0.6193, 0.9583]` / `[0.7722, 0.9961]` | 0.8006 (17/24 groups 100%) |

---

## 5. Model Complexity & Learning Curve Diagnostics

- **CatBoost (`iterations=400, depth=6, lr=0.05, l2_leaf_reg=3`):** Staged diagnostic ([fig15_overfitting_audit_catboost_staged_curve.png](file:///c:/Users/ASUS%20TUF/Desktop/Project%20in%20Program/Thesis%20Project/ofphil-classification-v2/reports/pipeline_2/eligibility_classification/figures/fig15_overfitting_audit_catboost_staged_curve.png)) shows held-out Log-Loss is minimized early (`0.4305` at `iter=10`) and climbs to `0.6650` at `iter=400` even while held-out F1 peaks at `0.8626` (`iter=360–400`). Stronger L2 regularization (`l2_leaf_reg: 8–15`), shallower depth (`depth: 4–5`), and early stopping on group-stratified validation + post-hoc Platt/sigmoid calibration on nested OOF are warranted if retraining is approved.
- **EBM (`max_rounds=1500, max_bins=64, interactions=5, min_samples_leaf=4`):** All 5 interaction terms are document-availability pairs (`referral_letter & medical_record`, `certificate_of_indigency & medical_record`, etc.), while extreme main-effect logits on financial features (`10.10`, `7.85`) cause severe probability saturation (`CalSlope = 0.097`). If retraining is approved, constraining EBM to `max_rounds: 300–600`, `max_bins: 16–32`, `interactions: 0–2`, `min_samples_leaf: 10–15`, `learning_rate: 0.01–0.02` + nested OOF probability calibration is strongly recommended.

---

## 6. Read-Only Audit of SBERT V3 and Random Forest V1.0.0

- **SBERT V3 (`paraphrase-multilingual-MiniLM-L12-v2`):** Audited on `train=284`, `val=48`, `locked_test=108` (`0` response overlap across all splits; `PASS`). Val Macro-F1 `0.8748` / ROC-AUC `0.9323` → Locked Test Macro-F1 `0.8979` / ROC-AUC `0.9691`. No overfitting observed; however, raw cosine similarity has high ECE (`0.2782`) because cosine scores are uncalibrated similarities rather than probabilities.
- **Random Forest V1.0.0 (`sbert_rf_v1`, `max_depth=5, min_samples_leaf=8`):** CV Train Macro-F1 `0.7912` vs CV Val Macro-F1 `0.6937` (`gap = +0.0976`), Val Macro-F1 `0.7262` → Locked Test Macro-F1 `0.6993` / ROC-AUC `0.8625` (ECE `0.1415`). Benchmark contains `1,000` unique inputs across `218` template families (`0` exact row duplicates) and is disclosed as professionally validated synthetic Q&A data.

---

## 7. Formal Per-Model Audit Verdicts

| Model | Formal Scientific Audit Verdict(s) |
|---|---|
| **CatBoost (`unified_v1`)** | **MILD OVERFITTING** · **DISTRIBUTION SHIFT** · **THRESHOLD OR CALIBRATION ISSUE** |
| **EBM (`unified_v1`)** | **SIGNIFICANT OVERFITTING** · **DISTRIBUTION SHIFT** · **THRESHOLD OR CALIBRATION ISSUE** |
| **50/50 Soft-Voting Ensemble (`unified_v1`)** | **MILD OVERFITTING** · **DISTRIBUTION SHIFT** · **THRESHOLD OR CALIBRATION ISSUE** *(inherits EBM's unseen-group errors while substantially improving calibration over both base models)* |
| **SBERT V3 (`sbert_multilingual_minilm_v3`)** | **NO CLEAR EVIDENCE OF OVERFITTING** · **THRESHOLD OR CALIBRATION ISSUE** *(raw cosine similarity ECE = 0.2782)* |
| **Random Forest (`sbert_rf_v1.0.0`)** | **MILD OVERFITTING** *(CV train–val Macro-F1 gap = +0.0976; synthetic Q&A template benchmark)* |
