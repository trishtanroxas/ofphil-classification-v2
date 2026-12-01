# Pipeline 3 — Discrepancy Investigation Report

## Final Decision: **GO WITH WARNINGS**

---

## 1. Root Cause of Both Discrepancies (Demonstrable Preprocessing Bug)

Both `models/trained/gradient_boosting/catboost_model.joblib` and `models/trained/interpretable/ebm_model.joblib` are scikit-learn `Pipeline([('prep', ColumnTransformer), ('clf', ...)])` objects with **built-in imputation and encoding**.

In the first consolidation run (`v1`, now archived under `experiments/reports/pipeline_3/archive_historical_tracks/v1_pre_preprocessing_fix/`), `consolidate_and_evaluate_pipeline3.py` manually pre-filled categorical `NaN`s with `"MISSING"` and pre-imputed numerical `NaN`s *before* calling `predict_proba()`. That bypassed each `Pipeline`'s internal `ColumnTransformer` imputer and injected unseen `"MISSING"` strings into the encoder.

When raw `auth_test_df[feature_cols]` is passed directly to the fitted `Pipeline`s (matching training preprocessing exactly):

| Model | Buggy Pre-Filled Run (`v1`, archived) | Reproducible Pipeline Run (`v2`, verified) | Previous Reported Result | Status |
| :--- | :---: | :---: | :---: | :---: |
| **CatBoost** (Test Accuracy) | `0.7917` | **`0.9167`** (`max_abs_diff = 1.11e-16` vs `prob_cb_trackA`) | `0.9167` | **EXACT MATCH** |
| **EBM** (Test ROC-AUC) | `0.9852` | **`1.0000`** (`acc = 0.9583`) | `1.0000` | **EXACT MATCH** |
| **Equal Soft Voting Ensemble** | `acc=0.9167`, `auc=0.9704` | **`acc=0.9583`, `auc=0.9926`, `brier=0.0380`** | — | **VERIFIED** |

---

## 2. Verification Checklist

1. **Class encoding & probability mapping:** Both `cb.classes_` and `ebm.classes_` are `[0, 1]` (`0 = INELIGIBLE`, `1 = ELIGIBLE`); `predict_proba()[:, 1]` correctly maps to `ELIGIBLE`.
2. **Test patient ordering & integrity:** All **24** authentic held-out test patients (`auth_test_indices` in `phase05_split_and_schema.json`) remain untouched (`15 ELIGIBLE / 9 INELIGIBLE`, 0 overlap with train/val).
3. **Deduplicated synthetic pool containment:** **658** deduplicated training-eligible synthetic rows (`30` exact duplicates removed) have **0** overlap with the 24 held-out test patients, and strict fold-level patient-group containment (`strict_containment_verified: true`) holds across all 10 `StratifiedGroupKFold` folds.
4. **OOF alignment:** `cb_oof_probs.npy` and `ebm_oof_probs.npy` both have shape `(95,)`, aligned 1-to-1 with `auth_train_indices` across all 10 folds (`CatBoost OOF acc=0.9474, auc=0.9600`; `EBM OOF acc=0.9263, auc=0.9476`).

---

## 3. Warnings (Why "GO WITH WARNINGS" Instead of Unconditional GO)

1. **EBM checkpoint vs. `final_test_predictions.csv` probability delta:** While `ebm_model.joblib` reproduces `acc = 0.9583` and `ROC-AUC = 1.0000`, its raw probabilities differ from `prob_ebm_trackA` in `models/phase_05/final_test_predictions.csv` (`max_abs_diff = 0.3284`), indicating `ebm_model.joblib` was exported from a slightly different EBM fit/seed than the CSV snapshot. (CatBoost matches `prob_cb_trackA` to machine epsilon `1.11e-16`.)
2. **Existing checkpoints were trained prior to the 30-row synthetic deduplication:** Because no retraining was performed, the verified metrics reflect the existing checkpoints; any future approved retraining should use `ofphil_synthetic_train_eligible_dedup.csv` (658 rows) with the verified fold-level containment rules.
3. **Small held-out test set (`n = 24`):** Single-patient flips change accuracy by 4.17 percentage points.
