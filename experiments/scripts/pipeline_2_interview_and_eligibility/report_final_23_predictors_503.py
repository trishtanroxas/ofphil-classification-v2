"""Feature importance + figures for final_23_predictors_v2_503 (read-only on the saved models).

Rebuilds the exact dev/holdout split of train_eval_final_23_predictors_503.py, reloads the saved
CatBoost / EBM / Platt calibrators, checks that they reproduce the stored holdout metrics, then
computes:
  - CatBoost mean |SHAP| on the 332 dev rows
  - EBM global term importances (mean |score|)
  - holdout metrics split by provenance (AUTHENTIC vs OPD_DB_AUGMENTED)
Writes feature_importance_503.csv, holdout_by_provenance_503.json and figures/ into the report folder.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from sklearn.metrics import roc_curve
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("t503", HERE / "train_eval_final_23_predictors_503.py")
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
FIG = t.OUT_DIR / "figures"
FIG.mkdir(exist_ok=True)


def load_split():
    raw = pd.read_csv(t.DATA_PATH, low_memory=False)
    prov = pd.read_csv(t.PROV_PATH, low_memory=False)
    assert (prov.charity_patient_no.values == raw.charity_patient_no.values).all()
    raw["_provenance"] = prov["origin"].astype(str).values
    elig = raw["eligibility"].astype(str).str.upper().str.strip()
    df = raw[elig.isin(["ELIGIBLE", "INELIGIBLE"])].copy().reset_index(drop=True)
    df["y"] = (df["eligibility"].astype(str).str.upper().str.strip() == "ELIGIBLE").astype(int)
    for c in t.NUM_COLS:
        df[c] = t.parse_numeric_col(df[c])
    for c in t.DOC_COLS:
        df[c] = t.normalize_doc_presence(df[c])
    for c in t.CAT_COLS:
        if c not in t.DOC_COLS:
            df[c] = df[c].astype(object).where(df[c].notna(), np.nan)
            df[c] = df[c].map(lambda v: str(v).strip() if pd.notna(v) and str(v).strip() else np.nan)
    strat = df["y"].astype(str) + "_" + df["_provenance"].astype(str)
    if (strat.value_counts() < 2).any():
        strat = df["y"]
    dev_i, ho_i = train_test_split(np.arange(len(df)), test_size=0.20, random_state=t.SEED, stratify=strat)
    return df, df.iloc[dev_i].reset_index(drop=True), df.iloc[ho_i].reset_index(drop=True)


def main() -> None:
    df, dev, ho = load_split()
    stored = json.loads((t.OUT_DIR / "evaluation_metrics_503.json").read_text(encoding="utf-8"))
    prep = joblib.load(t.CKPT_DIR / "preprocessor_23.joblib")
    cb = CatBoostClassifier(); cb.load_model(str(t.CKPT_DIR / "catboost_23.cbm"))
    ebm = joblib.load(t.CKPT_DIR / "ebm_23.joblib")
    cal = joblib.load(t.CKPT_DIR / "platt_calibrators_23.joblib")

    X_dev, X_ho = prep.transform(dev[t.FEATURE_COLS]), prep.transform(ho[t.FEATURE_COLS])
    p_cb = t.apply_platt(cal["catboost"], cb.predict_proba(X_ho)[:, 1])
    p_ebm = t.apply_platt(cal["ebm"], ebm.predict_proba(X_ho)[:, 1])
    p_ens = 0.5 * p_cb + 0.5 * p_ebm
    y_ho = ho.y.values
    rep = {k: t.calc_metrics(y_ho, p) for k, p in (("catboost", p_cb), ("ebm", p_ebm), ("ensemble", p_ens))}
    for k in rep:
        assert rep[k]["accuracy"] == stored["holdout_calibrated"][k]["accuracy"], (k, rep[k], stored["holdout_calibrated"][k])

    # provenance composition + per-provenance holdout metrics
    comp = {"binary_rows_by_provenance": df._provenance.value_counts().to_dict(),
            "binary_rows_by_provenance_x_label": pd.crosstab(df._provenance, df.eligibility).to_dict("index"),
            "dev_by_provenance": dev._provenance.value_counts().to_dict(),
            "holdout_by_provenance": ho._provenance.value_counts().to_dict()}
    by_prov = {}
    for g in ("AUTHENTIC", "OPD_DB_AUGMENTED"):
        m = (ho._provenance == g).values
        by_prov[g] = {k: t.calc_metrics(y_ho[m], p[m]) for k, p in (("catboost", p_cb), ("ebm", p_ebm), ("ensemble", p_ens))}
    (t.OUT_DIR / "holdout_by_provenance_503.json").write_text(json.dumps({"composition": comp, "holdout_calibrated_by_provenance": by_prov}, indent=2), encoding="utf-8")

    # importances
    shap = cb.get_feature_importance(Pool(X_dev, dev.y.values), type="ShapValues")[:, :-1]
    shap_imp = np.abs(shap).mean(axis=0)
    ebm_g = ebm.explain_global().data()
    ebm_imp = dict(zip(ebm_g["names"], ebm_g["scores"]))
    fi = pd.DataFrame({"feature": t.FEATURE_COLS, "catboost_mean_abs_shap": shap_imp,
                       "ebm_term_importance": [ebm_imp.get(f, 0.0) for f in t.FEATURE_COLS]})
    fi["catboost_rank"] = fi.catboost_mean_abs_shap.rank(ascending=False, method="min").astype(int)
    fi["ebm_rank"] = fi.ebm_term_importance.rank(ascending=False, method="min").astype(int)
    fi["catboost_share"] = fi.catboost_mean_abs_shap / fi.catboost_mean_abs_shap.sum()
    fi["ebm_share"] = fi.ebm_term_importance / fi.ebm_term_importance.sum()
    fi = fi.sort_values("catboost_mean_abs_shap", ascending=False).round(4)
    fi.to_csv(t.OUT_DIR / "feature_importance_503.csv", index=False)

    # figures
    top = fi.head(12).iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), dpi=300, sharey=True)
    axes[0].barh(top.feature, top.catboost_share, color="#2563eb")
    axes[0].set_title("CatBoost — mean |SHAP| (share)"); axes[0].set_xlabel("Share of total")
    axes[1].barh(top.feature, top.ebm_share, color="#0d9488")
    axes[1].set_title("EBM — term importance (share)"); axes[1].set_xlabel("Share of total")
    for ax in axes:
        ax.grid(axis="x", alpha=0.3)
    fig.suptitle("Top 12 of 23 predictors (dev rows, n=332), ordered by CatBoost SHAP")
    fig.tight_layout(); fig.savefig(FIG / "01_feature_importance_catboost_vs_ebm.png", dpi=300, facecolor="white"); plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), dpi=300)
    for ax, (k, title) in zip(axes, (("catboost", "CatBoost"), ("ebm", "EBM"), ("ensemble", "Soft-voting ensemble"))):
        m = rep[k]; cm = np.array([[m["tn"], m["fp"]], [m["fn"], m["tp"]]])
        ax.imshow(cm, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=13)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Inelig.", "Elig."]); ax.set_yticks([0, 1]); ax.set_yticklabels(["Inelig.", "Elig."])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(f"{title}\nacc {m['accuracy']:.3f} · macro-F1 {m['macro_f1']:.3f}")
    fig.suptitle("Locked holdout (n=83), calibrated, threshold 0.50")
    fig.tight_layout(); fig.savefig(FIG / "02_holdout_confusion_matrices.png", dpi=300, facecolor="white"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.5, 5), dpi=300)
    for (k, p), col in zip((("CatBoost", p_cb), ("EBM", p_ebm), ("Ensemble", p_ens)), ("#2563eb", "#0d9488", "#7c3aed")):
        fpr, tpr, _ = roc_curve(y_ho, p)
        ax.plot(fpr, tpr, color=col, lw=2, label=f"{k} (AUC {rep[k.lower()]['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], color="#9ca3af", ls=":", lw=1)
    ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate"); ax.set_title("ROC — locked holdout (n=83)"); ax.legend(loc="lower right"); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(FIG / "03_holdout_roc.png", dpi=300, facecolor="white"); plt.close(fig)

    print(json.dumps(comp, indent=1))
    print(fi.head(10).to_string(index=False))
    for g, v in by_prov.items():
        print(g, {k: (v[k]["n"], v[k]["accuracy"], v[k]["macro_f1"]) for k in v})


if __name__ == "__main__":
    main()
