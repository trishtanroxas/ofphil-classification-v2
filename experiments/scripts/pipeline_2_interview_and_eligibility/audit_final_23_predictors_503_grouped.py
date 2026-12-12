"""Addendum to audit_final_23_predictors_503.py: group-aware CV for the AUTHENTIC rows.

23 of the 155 AUTHENTIC rows fall in 11 groups with identical 23-feature vectors (repeat applications,
e.g. one per eye), and some patients appear more than once under the same name. Plain stratified CV can put
copies in both train and test. Here rows sharing a feature vector OR a patient name are grouped
(connected components) and StratifiedGroupKFold keeps each group in one fold.
"""
from __future__ import annotations

import importlib.util
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("aud", HERE / "audit_final_23_predictors_503.py")
aud = importlib.util.module_from_spec(spec); spec.loader.exec_module(aud)
t, rep = aud.t, aud.rep


def groups_for(d: pd.DataFrame) -> np.ndarray:
    key = d[t.FEATURE_COLS].astype(object).fillna("NA").astype(str).agg("|".join, axis=1)
    name = (d.surname.astype(str).str.upper().str.strip() + "," + d.first_name.astype(str).str.upper().str.strip())
    parent = list(range(len(d)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for col in (key, name):
        first = {}
        for i, v in enumerate(col):
            if v in first:
                parent[find(i)] = find(first[v])
            else:
                first[v] = i
    return np.array([find(i) for i in range(len(d))])


def grouped_cv(d, extra=None, mode="none", n_rep=5):
    X, y, g = d[t.FEATURE_COLS], d.y.values, groups_for(d)
    per = []
    for r in range(n_rep):
        oof = {m: np.zeros(len(d)) for m in ("catboost", "ebm", "ensemble")}
        for tr, te in StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=t.SEED + r).split(X, y, g):
            assert not set(g[tr]) & set(g[te])
            Xtr, ytr = X.iloc[tr], y[tr]
            if extra is not None:
                Xtr = pd.concat([Xtr, extra[t.FEATURE_COLS]]); ytr = np.concatenate([ytr, extra.y.values])
            for m, p in zip(oof, aud.fit_predict(Xtr, ytr, X.iloc[te], mode, seed=t.SEED + r)):
                oof[m][te] = p
        per.append({m: aud.metrics(y, oof[m]) for m in oof})
    return aud.summarise(per), int(len(set(g)))


def main():
    df, _, _ = rep.load_split()
    auth = df[df._provenance == "AUTHENTIC"].reset_index(drop=True)
    opd = df[df._provenance == "OPD_DB_AUGMENTED"].reset_index(drop=True)
    out = {}
    out["C2g_authentic_only_grouped"], n_groups = grouped_cv(auth)
    out["C3g_authentic_test_opd_in_training_grouped"], _ = grouped_cv(auth, opd)
    out["D2g_authentic_only_grouped_smote"], _ = grouped_cv(auth, mode="smote")
    out["n_authentic_rows"], out["n_independent_groups"] = len(auth), n_groups
    p = aud.OUT / "audit_503_grouped.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("authentic rows", len(auth), "independent groups", n_groups)
    for k in ("C2g_authentic_only_grouped", "C3g_authentic_test_opd_in_training_grouped", "D2g_authentic_only_grouped_smote"):
        for m in ("catboost", "ebm", "ensemble"):
            s = out[k][m]
            print(f"{k:<45} {m:<9} acc {s['accuracy']['mean']:.3f}±{s['accuracy']['sd']:.3f} F1 {s['macro_f1']['mean']:.3f}±{s['macro_f1']['sd']:.3f} "
                  f"bal {s['balanced_accuracy']['mean']:.3f} spec {s['specificity']['mean']:.3f} rec {s['recall_eligible']['mean']:.3f} AUC {s['roc_auc']['mean']:.3f}")


if __name__ == "__main__":
    main()
