"""Compare augmentation levels on the existing grouped authentic holdout."""

import json

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, train_test_split

from train_eval_final_23_predictors_503_grouped import (
    OUT,
    ROOT,
    SEED,
    audg,
    fit_models,
    predict,
    rep,
    t,
    training_set,
)


def exclude_test_matches(augmented, test):
    # Remove augmented rows linked to held-out patients by name or predictor vector.
    groups = audg.groups_for(pd.concat([test, augmented], ignore_index=True))
    test_groups = groups[:len(test)]
    return augmented.loc[
        ~np.isin(groups[len(test):], test_groups)
        & ~augmented.charity_patient_no.isin(test.charity_patient_no)
    ]


def compare(training, test, augmented, balanced_ids):
    safe = exclude_test_matches(augmented, test)
    candidates = safe[safe.charity_patient_no.isin(balanced_ids)]
    if len(candidates) == len(training):
        balanced = candidates
    else:
        balanced, _ = train_test_split(
            candidates, train_size=len(training), stratify=candidates.y, random_state=SEED
        )
        balanced = balanced.sort_index()

    results = {}
    for design, additional in (
        ("authentic_only", safe.iloc[:0]),
        ("balanced_50_50", balanced),
        ("full_augmentation", safe),
    ):
        weight = 1.0 if len(additional) else None
        inputs, labels, weights = training_set(training, additional, weight)
        models = fit_models(inputs, labels, weights, SEED)
        catboost, ebm = predict(models, test[t.FEATURE_COLS])
        results[design] = {
            "authentic_training_rows": len(training),
            "augmented_training_rows": len(additional),
            "metrics": {
                name: t.calc_metrics(test.y, probabilities)
                for name, probabilities in {
                    "catboost": catboost,
                    "ebm": ebm,
                    "ensemble": (catboost + ebm) / 2,
                }.items()
            },
        }
    return results


def main():
    data, _, _ = rep.load_split()
    authentic = data[data._provenance == "AUTHENTIC"].reset_index(drop=True)
    augmented = data[data._provenance == "OPD_DB_AUGMENTED"]
    holdout_ids = pd.read_csv(OUT / "holdout_ids.csv")
    authentic_ids = holdout_ids.loc[holdout_ids.provenance == "AUTHENTIC", "charity_patient_no"]
    is_holdout = authentic.charity_patient_no.isin(authentic_ids)
    holdout, development = authentic[is_holdout], authentic[~is_holdout].reset_index(drop=True)
    groups = audg.groups_for(authentic)
    assert len(holdout) == len(authentic_ids) == 31
    assert not set(groups[is_holdout]) & set(groups[~is_holdout])

    balanced_data = pd.read_csv(ROOT / "charity-patient-balanced-310.csv")
    balanced_ids = set(balanced_data.charity_patient_no) & set(augmented.charity_patient_no)
    assert len(balanced_ids) == 155
    augmented = exclude_test_matches(augmented, holdout)

    # Keep worker counts bounded for this small comparison and keep training logs out of the repo.
    t.CB_PARAMS.update(thread_count=2, allow_writing_files=False)
    t.EBM_PARAMS.update(n_jobs=1)
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
    fold_results = []
    for train, validation in folds.split(development, development.y, groups[~is_holdout]):
        fold_results.append(compare(development.iloc[train], development.iloc[validation], augmented, balanced_ids))
        print(f"Finished development fold {len(fold_results)} of 5", flush=True)

    result = {
        "threshold": t.THRESHOLD,
        "seed": SEED,
        "authentic_holdout_rows": len(holdout),
        "authentic_holdout": compare(development, holdout, augmented, balanced_ids),
        "authentic_development_cv": fold_results,
    }
    report = OUT.parent / "augmentation_comparison_310.json"
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(report, flush=True)


if __name__ == "__main__":
    main()
