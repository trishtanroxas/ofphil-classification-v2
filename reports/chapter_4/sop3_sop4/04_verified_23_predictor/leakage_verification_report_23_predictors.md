# 23-Predictor Leakage Verification Report
- **Dataset:** `data/processed/tabular/ofphil_unified_cleaned.csv` (`N = 916`, SHA-256: `a4d1b22b4bf36f14b774377add6e395fdd9356304b7ff107ba93c2fe553af500`)
- **Dev vs. Holdout Patient-Group Overlap:** `0` (`733` dev records across `104` groups vs. `183` holdout records across `24` groups)
- **Outer 10-Fold Patient-Group Overlaps:** `[0, 0, 0, 0, 0, 0, 0, 0, 0, 0]` (all `0`)
- **Preprocessing & Calibration Leakage Check:** `ColumnTransformer` fitted exclusively inside each outer training fold; Platt calibrators fitted via inner 3-fold `StratifiedGroupKFold` strictly inside each outer training fold (never touching outer validation labels).
- **Standalone Deserialization Check:** `catboost_23.cbm`, `ebm_23.joblib`, `preprocessor_23.joblib`, and `platt_calibrators_23.joblib` reloaded and verified on holdout inference (`n = 183`) with zero `__main__` class dependencies.
