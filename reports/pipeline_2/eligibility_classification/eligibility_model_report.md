# Pipeline 2 eligibility model report

## Summary

The authentic-only CatBoost and Explainable Boosting Machine (EBM) ensemble is the recommended configuration from this comparison. It achieved **93.55% accuracy (29 of 31)** and **0.9217 macro-F1** on the authentic holdout. Authentic-only training gave each of the three model variants its highest mean macro-F1 in patient-grouped development cross-validation. All training mixes tied on holdout accuracy.

The models estimate eligibility for social-worker review. This report describes an offline experiment with a fixed 0.50 decision threshold and raw probabilities. The experiment produced evaluation metrics and did not install a new application checkpoint.

## Dataset and method

The source `charity-patient-final-503.csv` contains 155 authentic records and 348 OPD-augmented records. The 88 augmented records labeled `PENDING` were excluded. The 155 authentic records contain 105 eligible and 50 ineligible cases and form 126 groups based on matching patient names or identical predictor vectors.

| Authentic split | Eligible | Ineligible | Total |
|---|---:|---:|---:|
| Development | 84 | 40 | 124 |
| Holdout | 21 | 10 | 31 |

The experiment reused the existing grouped authentic holdout and ran five grouped development folds. It trained CatBoost and EBM with the same 23 predictors and model settings for each training mix. The predictors cover household and financial information, clinical and assistance information, and document presence. Preprocessing was fitted on each training partition. Augmented records matching evaluation patients by identifier, name, or predictor vector were excluded from that fit. The 50/50 mix used a label-stratified sample from the balanced 310-row dataset to match the number of authentic training records. The ensemble averages the two models’ probabilities with equal weights.

## Authentic holdout results

| Model trained on authentic records only | Accuracy | Macro-F1 | Eligible recall | Specificity | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| CatBoost | 93.55% | 0.9217 | 100% | 80% | 0.9571 |
| EBM | 93.55% | 0.9217 | 100% | 80% | 0.9619 |
| Soft-voting ensemble | 93.55% | 0.9217 | 100% | 80% | 0.9810 |

The ensemble correctly classified all 21 eligible cases and 8 of 10 ineligible cases. It classified two ineligible cases as eligible. An always-eligible baseline would have scored 67.74% accuracy on this holdout.

## Training mix comparison

The development macro-F1 columns show the mean across five grouped folds. The final training counts apply to the models scored on the 31-case authentic holdout.

| Final training mix | Authentic + augmented | CatBoost dev macro-F1 | EBM dev macro-F1 | Ensemble dev macro-F1 | Holdout accuracy for each model |
|---|---:|---:|---:|---:|---:|
| Authentic only | 124 + 0 | **0.9246** | **0.9104** | **0.9433** | 93.55% |
| 50/50 | 124 + 124 | 0.8674 | 0.8855 | 0.8782 | 93.55% |
| Full augmentation | 124 + 260 | 0.8596 | 0.8558 | 0.8873 | 93.55% |

## Limitations

The holdout contains only 10 ineligible records, so a single additional error would change specificity by 10 percentage points. The same holdout was used in earlier experiments. An independent cohort is needed to confirm generalization and subgroup performance. The comparison uses recorded eligibility labels and does not verify them against original decisions. Document features should be checked for availability at the time of prediction before relying on prospective performance.

## Evaluation files

- [Aggregate metrics for all models and folds](augmentation_comparison_310.json)
- [Comparison script](../../../experiments/scripts/pipeline_2_interview_and_eligibility/compare_eligibility_augmentation.py)

To reproduce the comparison, run the script from the repository root with CatBoost, InterpretML, scikit-learn, imbalanced-learn, pandas, NumPy, joblib, and Matplotlib installed. It requires local access to the 503-row source dataset, its provenance file, the 310-row balanced dataset, and the existing grouped holdout IDs. Share this report and the aggregate metrics through the repository. Handle row-level files through the appropriate data-access process.
