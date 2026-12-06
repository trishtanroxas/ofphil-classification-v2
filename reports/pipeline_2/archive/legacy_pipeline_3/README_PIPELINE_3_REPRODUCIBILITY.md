# Pipeline 3 — Reproducibility & Script Documentation

## Primary Experiment
**Synthetic-Augmented Machine Learning Model Evaluation** (`pipeline_3_ml_eligibility`)

- **Configuration:** `experiments/configs/pipeline_3/pipeline_3_config.yaml`
- **Active Models:** CatBoost, Explainable Boosting Machine (EBM), Equal Soft Voting Ensemble (`0.5 / 0.5`)
- **Terminology:** *Synthetic-Augmented Training Dataset*, *Authentic-Only Validation Dataset*, *Authentic-Only Held-Out Test Dataset*, *Stratified Group Cross-Validation*, *Out-of-Fold Evaluation*.

## Modular Scripts (`experiments/scripts/pipeline_3_ml_eligibility/`)
1. `common.py` — Config loader, deterministic seeding, schema/class validation, strict patient-group containment checker, structured logging, timing, and metrics/ECE.
2. `data_preparation.py` — Deduplicates the 30 exact duplicates in the training-eligible synthetic pool (`688 -> 658` rows) into `data/processed/tabular/ofphil_synthetic_train_eligible_dedup.csv` without modifying original datasets.
3. `consolidate_and_evaluate_pipeline3.py` — Verifies checkpoint provenance, fold-level containment, OOF metrics, and Authentic-Only Held-Out Test metrics (zero retraining).
4. `explainability.py` — Extracts CatBoost feature importances, EBM global feature importances, and CatBoost SHAP values on the transformed held-out test set.
5. `generate_graphs.py` — Generates all 22 publication-quality figures (300 DPI PNG + vector PDF) in `experiments/reports/pipeline_3/visualizations/` and writes `GRAPH_INDEX_AND_CAPTIONS.md`.
6. `train_cv.py` — Controlled 10-Fold StratifiedGroupKFold retraining script (requires explicit `--output-dir`; never overwrites existing checkpoints automatically).

## Reproducibility Commands (No Retraining)
```powershell
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\data_preparation.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\consolidate_and_evaluate_pipeline3.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\explainability.py
.\venv312\Scripts\python.exe experiments\scripts\pipeline_3_ml_eligibility\generate_graphs.py
```
