"""Audit of final_23_predictors_v2_503: class imbalance, data leakage, bias, honest CV estimates.

Read-only on the saved models; everything here is re-fitted inside CV folds.
Models are evaluated uncalibrated at threshold 0.50 (calibration changed holdout accuracy by <= 1 row).

A. Class imbalance           - label counts overall / by provenance / dev vs holdout
B. Leakage checks            - duplicate feature vectors (within data, dev vs holdout, conflicting labels)
                             - single-feature predictive power, AUTHENTIC vs OPD-augmented rows
                             - adversarial validation: can the 23 features tell OPD rows from AUTHENTIC rows?
C. Honest estimates          - repeated stratified 10-fold CV (5 x 10, preprocessing fitted inside each fold):
                               C1 all 415 rows (reference = current design)
                               C2 AUTHENTIC only (155 rows)
                               C3 train on AUTHENTIC folds + all OPD rows, test on held-out AUTHENTIC folds
                               C4 train on OPD only, test on all AUTHENTIC rows
                             - baselines: majority class, per-capita-income poverty rule
D. SMOTE                     - SMOTE-NC applied to the TRAINING folds only (never before splitting), vs none,
                               vs class weights; on C2 and C3
E. Bias                      - C3 out-of-fold results on AUTHENTIC rows by sex and age group
"""
from __future__ import annotations

import importlib.util
import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTENC
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rep", HERE / "report_final_23_predictors_503.py")
rep = importlib.util.module_from_spec(spec); spec.loader.exec_module(rep)
t = rep.t
OUT = t.OUT_DIR / "audit"
OUT.mkdir(exist_ok=True)
POVERTY_PC = 3142.58  # PSA 2023 NCR poverty threshold, PHP per capita per month
N_REP, N_FOLD = 5, 10
CAT_IDX = list(range(len(t.NUM_COLS), len(t.FEATURE_COLS)))  # preprocessor output order: NUM then CAT


def metrics(y, p, thr=0.5):
    y, p = np.asarray(y, int), np.asarray(p, float)
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"n": int(len(y)), "accuracy": accuracy_score(y, pred), "macro_f1": f1_score(y, pred, average="macro", zero_division=0),
            "balanced_accuracy": balanced_accuracy_score(y, pred), "recall_eligible": recall_score(y, pred, zero_division=0),
            "specificity": tn / max(1, tn + fp),
            "roc_auc": roc_auc_score(y, p) if len(np.unique(y)) > 1 else float("nan")}


def fit_predict(X_tr_raw, y_tr, X_te_raw, mode="none", seed=0):
    """Fit preprocessor + CatBoost + EBM on the training fold only; return (cb, ebm, ens) probabilities."""
    prep = t.make_preprocessor()
    X_tr, X_te = prep.fit_transform(X_tr_raw), prep.transform(X_te_raw)
    cb_params = dict(t.CB_PARAMS, random_seed=seed)
    ebm_params = dict(t.EBM_PARAMS, random_state=seed)
    w = None
    if mode == "smote":
        k = max(1, min(5, int(np.bincount(y_tr).min()) - 1))
        X_tr, y_tr = SMOTENC(categorical_features=CAT_IDX, k_neighbors=k, random_state=seed).fit_resample(X_tr, y_tr)
    elif mode == "class_weight":
        cb_params["auto_class_weights"] = "Balanced"
        cnt = np.bincount(y_tr); w = np.where(y_tr == 1, len(y_tr) / (2 * cnt[1]), len(y_tr) / (2 * cnt[0]))
    cb = CatBoostClassifier(**cb_params).fit(X_tr, y_tr)
    ebm = ExplainableBoostingClassifier(feature_names=t.FEATURE_COLS, **ebm_params).fit(X_tr, y_tr, sample_weight=w)
    p_cb, p_ebm = cb.predict_proba(X_te)[:, 1], ebm.predict_proba(X_te)[:, 1]
    return p_cb, p_ebm, 0.5 * p_cb + 0.5 * p_ebm


def summarise(per_rep: list[dict]) -> dict:
    """per_rep: list of {model: metrics} for each repeat -> mean / sd per model per metric."""
    out = {}
    for m in per_rep[0]:
        out[m] = {k: {"mean": round(float(np.mean([r[m][k] for r in per_rep])), 4),
                      "sd": round(float(np.std([r[m][k] for r in per_rep], ddof=1)), 4)}
                  for k in per_rep[0][m] if k != "n"}
        out[m]["n"] = per_rep[0][m]["n"]
    return out


def repeated_cv(df, train_extra=None, mode="none"):
    """Repeated stratified 10-fold on df. Optional train_extra rows are added to every training fold
    (never to a test fold). Returns summary + pooled OOF probabilities of the last repeat... and all repeats."""
    X, y = df[t.FEATURE_COLS], df.y.values
    rskf = RepeatedStratifiedKFold(n_splits=N_FOLD, n_repeats=N_REP, random_state=t.SEED)
    oof = {m: np.zeros((N_REP, len(df))) for m in ("catboost", "ebm", "ensemble")}
    for i, (tr, te) in enumerate(rskf.split(X, y)):
        r = i // N_FOLD
        Xtr, ytr = X.iloc[tr], y[tr]
        if train_extra is not None:
            Xtr = pd.concat([Xtr, train_extra[t.FEATURE_COLS]]); ytr = np.concatenate([ytr, train_extra.y.values])
        p = fit_predict(Xtr, ytr, X.iloc[te], mode, seed=t.SEED + r)
        for m, pm in zip(oof, p):
            oof[m][r, te] = pm
    per_rep = [{m: metrics(y, oof[m][r]) for m in oof} for r in range(N_REP)]
    return summarise(per_rep), oof


def main() -> None:
    t0 = time.perf_counter()
    df, dev, ho = rep.load_split()
    auth = df[df._provenance == "AUTHENTIC"].reset_index(drop=True)
    opd = df[df._provenance == "OPD_DB_AUGMENTED"].reset_index(drop=True)
    R = {}

    # ---------------------------------------------------------------- A. class imbalance
    R["A_class_balance"] = {
        "all_415": df.eligibility.value_counts().to_dict(),
        "authentic_155": auth.eligibility.value_counts().to_dict(),
        "opd_260": opd.eligibility.value_counts().to_dict(),
        "dev_332": dev.eligibility.value_counts().to_dict(),
        "holdout_83": ho.eligibility.value_counts().to_dict(),
        "minority_share": {"all": round(float(1 - df.y.mean()), 3), "authentic": round(float(1 - auth.y.mean()), 3)},
    }

    # ---------------------------------------------------------------- B. leakage
    key = df[t.FEATURE_COLS].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    dkey = dev[t.FEATURE_COLS].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    hkey = ho[t.FEATURE_COLS].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    conflicts = df.assign(k=key).groupby("k").y.nunique()
    R["B1_duplicates"] = {
        "rows_with_duplicate_feature_vector": int(key.duplicated(keep=False).sum()),
        "duplicate_feature_vectors_with_conflicting_labels": int((conflicts > 1).sum()),
        "holdout_rows_whose_feature_vector_is_in_dev": int(hkey.isin(set(dkey)).sum()),
        "charity_patient_no_overlap_dev_holdout": len(set(dev.charity_patient_no) & set(ho.charity_patient_no)),
        "preprocessing_fitted_inside_folds": True,
    }

    def single_feature_auc(d):
        res = {}
        skf = StratifiedKFold(5, shuffle=True, random_state=t.SEED)
        for f in t.FEATURE_COLS:
            p = np.zeros(len(d))
            for tr, te in skf.split(d, d.y):
                prep = t.make_preprocessor()
                Xtr = prep.fit_transform(d.iloc[tr][t.FEATURE_COLS]); Xte = prep.transform(d.iloc[te][t.FEATURE_COLS])
                j = t.FEATURE_COLS.index(f)
                if np.unique(Xtr[:, j]).size < 2:  # constant in this subset -> no information
                    p[te] = 0.5
                    continue
                m = CatBoostClassifier(iterations=150, depth=3, verbose=0, random_seed=t.SEED).fit(Xtr[:, [j]], d.y.values[tr])
                p[te] = m.predict_proba(Xte[:, [j]])[:, 1]
            res[f] = round(float(roc_auc_score(d.y, p)), 3)
        return res
    sf_auth, sf_opd = single_feature_auc(auth), single_feature_auc(opd)
    sf = pd.DataFrame({"feature": t.FEATURE_COLS, "auc_authentic": [sf_auth[f] for f in t.FEATURE_COLS],
                       "auc_opd_augmented": [sf_opd[f] for f in t.FEATURE_COLS]})
    sf["gap"] = (sf.auc_opd_augmented - sf.auc_authentic).round(3)
    sf = sf.sort_values("auc_opd_augmented", ascending=False)
    sf.to_csv(OUT / "single_feature_auc_by_provenance.csv", index=False)
    R["B2_single_feature_auc_top5"] = sf.head(5).to_dict("records")

    # adversarial validation: AUTHENTIC (0) vs OPD (1)
    yp = (df._provenance == "OPD_DB_AUGMENTED").astype(int).values
    p_adv = np.zeros(len(df))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=t.SEED).split(df, yp):
        prep = t.make_preprocessor()
        m = CatBoostClassifier(**t.CB_PARAMS).fit(prep.fit_transform(df.iloc[tr][t.FEATURE_COLS]), yp[tr])
        p_adv[te] = m.predict_proba(prep.transform(df.iloc[te][t.FEATURE_COLS]))[:, 1]
    prep = t.make_preprocessor()
    m = CatBoostClassifier(**t.CB_PARAMS).fit(prep.fit_transform(df[t.FEATURE_COLS]), yp)
    adv_imp = sorted(zip(t.FEATURE_COLS, m.get_feature_importance()), key=lambda x: -x[1])[:5]
    R["B3_adversarial_validation"] = {"auc_authentic_vs_opd": round(float(roc_auc_score(yp, p_adv)), 4),
                                      "top_features_that_reveal_provenance": [(f, round(float(v), 1)) for f, v in adv_imp]}
    print("A/B done", round(time.perf_counter() - t0), "s", flush=True)

    # ---------------------------------------------------------------- C. honest estimates
    R["C1_all_415_cv"], _ = repeated_cv(df)
    R["C2_authentic_only_cv"], _ = repeated_cv(auth)
    R["C3_authentic_test_with_opd_in_training"], oof_c3 = repeated_cv(auth, train_extra=opd)
    p = fit_predict(opd[t.FEATURE_COLS], opd.y.values, auth[t.FEATURE_COLS], seed=t.SEED)
    R["C4_train_opd_only_test_authentic"] = {m: {k: round(float(v), 4) for k, v in metrics(auth.y, pm).items()}
                                            for m, pm in zip(("catboost", "ebm", "ensemble"), p)}
    print("C done", round(time.perf_counter() - t0), "s", flush=True)

    # baselines on AUTHENTIC rows
    pc = (auth.monthly_family_income / auth.household_size.clip(lower=1)).values
    rule = (pc <= POVERTY_PC).astype(float)
    R["C5_baselines_authentic"] = {
        "majority_class_always_eligible": {k: round(float(v), 4) for k, v in metrics(auth.y, np.ones(len(auth))).items() if k != "roc_auc"},
        "poverty_rule_per_capita_income_le_3142": {k: round(float(v), 4) for k, v in metrics(auth.y, rule).items()},
    }

    # ---------------------------------------------------------------- D. SMOTE (training folds only)
    R["D_smote"] = {}
    for name, d, extra in (("authentic_only", auth, None), ("authentic_test_with_opd_in_training", auth, opd)):
        for mode in ("smote", "class_weight"):
            R["D_smote"][f"{name}__{mode}"], _ = repeated_cv(d, train_extra=extra, mode=mode)
    print("D done", round(time.perf_counter() - t0), "s", flush=True)

    # ---------------------------------------------------------------- E. bias (C3 OOF, authentic rows)
    age = pd.to_numeric(auth.age, errors="coerce")
    groups = {"sex": auth.sex.fillna("UNKNOWN").str.upper().str[:1].map({"M": "Male", "F": "Female"}).fillna("Unknown"),
              "age_group": pd.cut(age, [0, 39, 59, 200], labels=["<40", "40-59", "60+"]).astype(str)}
    bias = []
    ens = oof_c3["ensemble"]
    for gname, g in groups.items():
        for val in sorted(g.unique()):
            msk = (g == val).values
            per = [metrics(auth.y.values[msk], ens[r, msk]) for r in range(N_REP)]
            yv = auth.y.values[msk]
            bias.append({"attribute": gname, "group": val, "n": int(msk.sum()), "n_eligible": int(yv.sum()),
                         "accuracy": round(float(np.mean([x["accuracy"] for x in per])), 4),
                         "false_positive_rate": round(float(np.mean([1 - x["specificity"] for x in per])), 4) if (yv == 0).any() else None,
                         "false_negative_rate": round(float(np.mean([1 - x["recall_eligible"] for x in per])), 4) if (yv == 1).any() else None})
    pd.DataFrame(bias).to_csv(OUT / "bias_by_group_authentic_c3_ensemble.csv", index=False)
    R["E_bias_authentic_c3_ensemble"] = bias

    R["settings"] = {"cv": f"RepeatedStratifiedKFold {N_REP}x{N_FOLD}", "threshold": 0.5, "calibration": "none (raw probabilities)",
                     "smote": "SMOTE-NC on training folds only; k_neighbors<=5", "elapsed_s": round(time.perf_counter() - t0, 1)}
    (OUT / "audit_503.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")

    # ---------------------------------------------------------------- print
    def row(label, s):
        e = s["ensemble"] if "ensemble" in s else s
        c = s["catboost"]
        fmt = lambda x: f"{x['mean']:.3f}±{x['sd']:.3f}" if isinstance(x, dict) else f"{x:.3f}"
        print(f"{label:<52} CB acc {fmt(c['accuracy'])} F1 {fmt(c['macro_f1'])} | ENS acc {fmt(e['accuracy'])} F1 {fmt(e['macro_f1'])} bal {fmt(e['balanced_accuracy'])} AUC {fmt(e['roc_auc'])}")
    print(json.dumps(R["A_class_balance"]))
    print(json.dumps(R["B1_duplicates"]))
    print(sf.to_string(index=False))
    print(json.dumps(R["B3_adversarial_validation"]))
    row("C1 all 415, 10-fold x5", R["C1_all_415_cv"])
    row("C2 authentic only (155), 10-fold x5", R["C2_authentic_only_cv"])
    row("C3 authentic test, train auth+OPD, 10-fold x5", R["C3_authentic_test_with_opd_in_training"])
    row("C4 train OPD only -> test authentic", R["C4_train_opd_only_test_authentic"])
    for k, v in R["D_smote"].items():
        row("D " + k, v)
    print(json.dumps(R["C5_baselines_authentic"]))
    print(pd.DataFrame(bias).to_string(index=False))
    print("elapsed", R["settings"]["elapsed_s"], "s")


if __name__ == "__main__":
    main()
