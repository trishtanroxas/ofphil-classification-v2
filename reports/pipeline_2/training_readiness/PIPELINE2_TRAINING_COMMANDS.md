# OFPHIL Pipeline 2 — Official Training & Evaluation Commands (PowerShell)

Run all commands from the repository root (`ofphil-classification-v2`) after readiness approval.

---

## 1. Reproducible Data Preparation (Already Verified)
```powershell
.\venv312\Scripts\python.exe scripts\data_preparation\prepare_pipeline2_training_readiness.py
```

## 2. Part A — Official SBERT + Random Forest Training (10-Fold Leakage-Free CV + Final Model)
```powershell
.\venv312\Scripts\python.exe scripts\training\train_pipeline2_sbert_rf.py --epochs 3 --batch-size 8 --lr 2e-5 --max-seq-length 128 --seed 42
```

## 3. Part B — Official CatBoost + EBM + Soft-Voting Ensemble Training (10-Fold CV + Final Model)
```powershell
.\venv312\Scripts\python.exe scripts\training\train_pipeline2_eligibility.py --iterations 600 --seed 42
```

## 4. Post-Training Evaluation & 300 DPI Academic Graphs
```powershell
# Part A (SBERT + RF)
.\venv312\Scripts\python.exe scripts\evaluation\evaluate_pipeline2_models.py --predictions-csv models\pipeline_2\staging\part_a_sbert_rf\locked_test_predictions.csv --prob-col y_prob --title "Pipeline 2 Part A (SBERT + RF)" --out-dir reports\pipeline_2\official_eval_part_a

# Part B (CatBoost + EBM Soft-Voting Ensemble)
.\venv312\Scripts\python.exe scripts\evaluation\evaluate_pipeline2_models.py --predictions-csv models\pipeline_2\staging\part_b_eligibility\locked_test_predictions.csv --prob-col p_ensemble --title "Pipeline 2 Part B (CatBoost + EBM Ensemble)" --out-dir reports\pipeline_2\official_eval_part_b
```
