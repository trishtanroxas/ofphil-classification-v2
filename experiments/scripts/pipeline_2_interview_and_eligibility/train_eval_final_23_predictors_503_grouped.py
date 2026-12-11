"""
OFPHIL — Eligibility (23 predictors) on charity-patient-final-503.csv, group-aware retrain (v3).

Fixes the duplicate leak found in the audit: repeat applications (identical 23-feature vectors or the same
patient name) are grouped, and a group never spans development and holdout, or train and test inside CV.

- 415 binary rows (PENDING excluded) = 155 AUTHENTIC (126 independent groups) + 260 OPD-augmented.
- Holdout: ~20% of AUTHENTIC groups (StratifiedGroupKFold fold 0) + 20% of OPD rows (stratified).
- Three training designs, compared ONLY on development data, group-aware 10-fold x5, scored on
  AUTHENTIC test folds (OPD rows are only ever added to training folds):
    A  authentic_only
    B  authentic_plus_opd            (current v2 design)
    C  authentic_plus_opd_w03        (OPD rows down-weighted to 0.3)
  Selection rule (fixed before running): highest mean ensemble macro-F1 on the authentic dev folds.
- Final models for the selected design: fitted on development rows, Platt calibrators from grouped
  inner OOF, then scored once on the holdout (AUTHENTIC holdout = primary).
- Saves to final_23_predictors_v3_503_grouped (v2_503 is left untouched).
"""
from __future__ import annotations

import importlib.util
import json
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.model_selection import StratifiedGroupKFold, train_test_split

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("audg", HERE / "audit_final_23_predictors_503_grouped.py")
audg = importlib.util.module_from_spec(spec); spec.loader.exec_module(audg)
aud, t, rep = audg.aud, audg.t, audg.rep

ROOT = t.ROOT
CKPT = ROOT / "models/pipeline_2/eligibility_classification/final_23_predictors_v3_503_grouped"
OUT = ROOT / "reports/pipeline_2/eligibility_classification/final_23_predictors_v3_503_grouped"
CKPT.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
SEED = t.SEED
DESIGNS = {"authentic_only": None, "authentic_plus_opd": 1.0, "authentic_plus_opd_w03": 0.3}


def fit_models(X_raw, y, w, seed):
    prep = t.make_preprocessor()
    X = prep.fit_transform(X_raw)
    cb = CatBoostClassifier(**dict(t.CB_PARAMS, random_seed=seed)).fit(X, y, sample_weight=w)
    ebm = ExplainableBoostingClassifier(feature_names=t.FEATURE_COLS, **dict(t.EBM_PARAMS, random_state=seed)).fit(X, y, sample_weight=w)
    return prep, cb, ebm


def predict(models, X_raw):
    prep, cb, ebm = models
    X = prep.transform(X_raw)
    return cb.predict_proba(X)[:, 1], ebm.predict_proba(X)[:, 1]


def training_set(auth_part, opd_part, opd_w):
    if opd_w is None:
        return auth_part[t.FEATURE_COLS], auth_part.y.values, None
    X = pd.concat([auth_part[t.FEATURE_COLS], opd_part[t.FEATURE_COLS]])
    y = np.concatenate([auth_part.y.values, opd_part.y.values])
    w = np.concatenate([np.ones(len(auth_part)), np.full(len(opd_part), opd_w)])
    return X, y, w


def grouped_dev_cv(auth_dev, opd_dev, opd_w, n_rep=5):
    g = audg.groups_for(auth_dev)
    per = []
    for r in range(n_rep):
        oof = {m: np.zeros(len(auth_dev)) for m in ("catboost", "ebm", "ensemble")}
        for tr, te in StratifiedGroupKFold(10, shuffle=True, random_state=SEED + r).split(auth_dev, auth_dev.y, g):
            assert not set(g[tr]) & set(g[te])
            X, y, w = training_set(auth_dev.iloc[tr], opd_dev, opd_w)
            p_cb, p_ebm = predict(fit_models(X, y, w, SEED + r), auth_dev.iloc[te][t.FEATURE_COLS])
            oof["catboost"][te], oof["ebm"][te], oof["ensemble"][te] = p_cb, p_ebm, 0.5 * p_cb + 0.5 * p_ebm
        per.append({m: aud.metrics(auth_dev.y.values, oof[m]) for m in oof})
    return aud.summarise(per)


def main() -> None:
    t0 = time.perf_counter()
    df, _, _ = rep.load_split()
    auth = df[df._provenance == "AUTHENTIC"].reset_index(drop=True)
    opd = df[df._provenance == "OPD_DB_AUGMENTED"].reset_index(drop=True)

    # ---- group-aware holdout
    g = audg.groups_for(auth)
    a_dev_i, a_ho_i = next(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(auth, auth.y, g))
    o_dev_i, o_ho_i = train_test_split(np.arange(len(opd)), test_size=0.20, random_state=SEED, stratify=opd.y)
    auth_dev, auth_ho = auth.iloc[a_dev_i].reset_index(drop=True), auth.iloc[a_ho_i].reset_index(drop=True)
    opd_dev, opd_ho = opd.iloc[o_dev_i].reset_index(drop=True), opd.iloc[o_ho_i].reset_index(drop=True)
    key = lambda d: set(d[t.FEATURE_COLS].astype(object).fillna("NA").astype(str).agg("|".join, axis=1))
    dev_all, ho_all = pd.concat([auth_dev, opd_dev]), pd.concat([auth_ho, opd_ho])
    checks = {
        "authentic_groups_total": int(len(set(g))),
        "authentic_group_overlap_dev_holdout": len(set(g[a_dev_i]) & set(g[a_ho_i])),
        "holdout_feature_vectors_found_in_dev": len(key(ho_all) & key(dev_all)),
        "charity_patient_no_overlap": len(set(dev_all.charity_patient_no) & set(ho_all.charity_patient_no)),
        "sizes": {"auth_dev": len(auth_dev), "auth_holdout": len(auth_ho), "opd_dev": len(opd_dev), "opd_holdout": len(opd_ho)},
        "holdout_labels": {"authentic": auth_ho.eligibility.value_counts().to_dict(), "opd": opd_ho.eligibility.value_counts().to_dict()},
    }
    assert checks["authentic_group_overlap_dev_holdout"] == 0 and checks["holdout_feature_vectors_found_in_dev"] == 0
    assert checks["charity_patient_no_overlap"] == 0
    print("split checks", json.dumps(checks), flush=True)

    # ---- design comparison on development data only
    cv = {}
    for name, w in DESIGNS.items():
        cv[name] = grouped_dev_cv(auth_dev, opd_dev, w)
        e = cv[name]["ensemble"]
        print(f"dev CV {name:<24} ens acc {e['accuracy']['mean']:.3f} F1 {e['macro_f1']['mean']:.3f} | "
              f"CB F1 {cv[name]['catboost']['macro_f1']['mean']:.3f} EBM F1 {cv[name]['ebm']['macro_f1']['mean']:.3f}  ({time.perf_counter()-t0:.0f}s)", flush=True)
    best = max(cv, key=lambda k: cv[k]["ensemble"]["macro_f1"]["mean"])
    opd_w = DESIGNS[best]
    print("selected design:", best, flush=True)

    # ---- calibrators from grouped inner OOF on development rows (selected design)
    gd = audg.groups_for(auth_dev)
    oof_cb, oof_ebm = np.zeros(len(auth_dev)), np.zeros(len(auth_dev))
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(auth_dev, auth_dev.y, gd):
        X, y, w = training_set(auth_dev.iloc[tr], opd_dev, opd_w)
        oof_cb[te], oof_ebm[te] = predict(fit_models(X, y, w, SEED), auth_dev.iloc[te][t.FEATURE_COLS])
    cal_X_cb, cal_X_ebm, cal_y = oof_cb, oof_ebm, auth_dev.y.values
    if opd_w is not None:  # OPD dev rows also need out-of-fold scores so the calibrator sees them
        o_cb, o_ebm = np.zeros(len(opd_dev)), np.zeros(len(opd_dev))
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(opd_dev, opd_dev.y, np.arange(len(opd_dev))):
            X, y, w = training_set(auth_dev, opd_dev.iloc[tr], opd_w)
            o_cb[te], o_ebm[te] = predict(fit_models(X, y, w, SEED), opd_dev.iloc[te][t.FEATURE_COLS])
        cal_X_cb, cal_X_ebm = np.concatenate([oof_cb, o_cb]), np.concatenate([oof_ebm, o_ebm])
        cal_y = np.concatenate([auth_dev.y.values, opd_dev.y.values])
    cal = {"catboost": t.fit_platt(cal_X_cb, cal_y), "ebm": t.fit_platt(cal_X_ebm, cal_y)}

    # ---- final models on all development rows, scored once on holdout
    X, y, w = training_set(auth_dev, opd_dev, opd_w)
    final = fit_models(X, y, w, SEED)

    def score(d):
        p_cb, p_ebm = predict(final, d[t.FEATURE_COLS])
        c_cb, c_ebm = t.apply_platt(cal["catboost"], p_cb), t.apply_platt(cal["ebm"], p_ebm)
        return {"raw": {"catboost": t.calc_metrics(d.y.values, p_cb), "ebm": t.calc_metrics(d.y.values, p_ebm),
                        "ensemble": t.calc_metrics(d.y.values, 0.5 * p_cb + 0.5 * p_ebm)},
                "calibrated": {"catboost": t.calc_metrics(d.y.values, c_cb), "ebm": t.calc_metrics(d.y.values, c_ebm),
                               "ensemble": t.calc_metrics(d.y.values, 0.5 * c_cb + 0.5 * c_ebm)}}
    hold = {"authentic": score(auth_ho), "opd_augmented": score(opd_ho), "all": score(ho_all)}

    # ---- save (same file format as final_23_predictors / v2_503)
    prep, cb, ebm = final
    cb.save_model(str(CKPT / "catboost_23.cbm"))
    joblib.dump(ebm, CKPT / "ebm_23.joblib")
    joblib.dump(prep, CKPT / "preprocessor_23.joblib")
    joblib.dump(cal, CKPT / "platt_calibrators_23.joblib")
    (CKPT / "ensemble_config_23.json").write_text(json.dumps({
        "version": "final_23_predictors_v3_503_grouped", "dataset": "charity-patient-final-503.csv (PENDING excluded)",
        "training_design": best, "opd_sample_weight": opd_w, "num_cols": t.NUM_COLS, "cat_cols": t.CAT_COLS,
        "feature_cols": t.FEATURE_COLS, "weights": {"catboost": 0.5, "ebm": 0.5}, "threshold": t.THRESHOLD}, indent=2), encoding="utf-8")
    pd.DataFrame({"charity_patient_no": pd.concat([auth_ho, opd_ho]).charity_patient_no,
                  "provenance": ["AUTHENTIC"] * len(auth_ho) + ["OPD_DB_AUGMENTED"] * len(opd_ho)}).to_csv(OUT / "holdout_ids.csv", index=False)
    res = {"split_checks": checks, "dev_grouped_cv_authentic_folds": cv, "selected_design": best,
           "selection_rule": "highest mean ensemble macro-F1 on authentic dev folds (group-aware 10-fold x5)",
           "holdout": hold, "elapsed_s": round(time.perf_counter() - t0, 1)}
    (OUT / "evaluation_metrics_503_grouped.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")

    for part in ("authentic", "opd_augmented", "all"):
        for m in ("catboost", "ebm", "ensemble"):
            c = hold[part]["calibrated"][m]
            print(f"HOLDOUT {part:<14} {m:<9} n {c['n']:>3} acc {c['accuracy']:.3f} F1 {c['macro_f1']:.3f} AUC {c['roc_auc']:.3f} "
                  f"spec {c['specificity']:.3f} rec {c['recall']:.3f}  CM {c['tn']}/{c['fp']}/{c['fn']}/{c['tp']}")
    print("elapsed", res["elapsed_s"])


if __name__ == "__main__":
    main()
