"""Fast Final Corrective Audit for Patient Eligibility Classification (244-record charity-patient.csv)."""
from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "PATIENT_ELIGIBILITY_FINAL_AUDIT"
ART = OUT / "artifacts"
CKPT = ART / "checkpoints"
CKPT.mkdir(parents=True, exist_ok=True)

RAW_CSV = ROOT / "data/raw/tabular/samples/charity-patient.csv"

NUM_FEATURES = [
    "household_size", "number_of_dependents", "monthly_family_income",
    "monthly_household_obligations_expenses", "monthly_utility_expenses", "cost_of_treatment",
]
CAT_FEATURES = [
    "employment_status", "residence_status", "housing_condition", "sectoral_membership",
    "disability_status", "diagnosis_severity", "type_of_treatment_surgery", "laterality",
    "patient_clinical_type", "assistance_type",
]
ALL_16 = NUM_FEATURES + CAT_FEATURES
CAT_MAPPINGS = {"residence_status": {"Owned": "Owner", "Owned House": "Owner", "Renting": "Renter"}}


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def parse_num(s: pd.Series) -> pd.Series:
    return s.map(lambda v: float(t) if (not pd.isna(v) and (t := re.sub(r"[^0-9.\-]", "", str(v).replace(",", ""))) and t not in (".", "-")) else np.nan)


def clean_cat(s: pd.Series, col: str) -> pd.Series:
    out = s.astype(str).str.strip().replace({"nan": np.nan, "None": np.nan, "": np.nan, "N/A": np.nan, "n/a": np.nan})
    return out.replace(CAT_MAPPINGS[col]) if col in CAT_MAPPINGS else out


def pos_ece(y: np.ndarray, p: np.ndarray, n_bins: int = 10):
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece, n, curve = 0.0, len(y), []
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if np.any(m):
            emp, pred = float(np.mean(y[m])), float(np.mean(p[m]))
            ece += (np.sum(m) / n) * abs(emp - pred)
            curve.append({"bin_pred": round(pred, 4), "bin_emp": round(emp, 4), "n": int(np.sum(m))})
    return round(float(ece), 4), curve


def conf_ece(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece, n = 0.0, len(y)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if np.any(m):
            acc = float(np.mean(y[m] == (p[m] >= 0.5).astype(int)))
            conf = float(np.mean(np.where(p[m] >= 0.5, p[m], 1.0 - p[m])))
            ece += (np.sum(m) / n) * abs(acc - conf)
    return round(float(ece), 4)


def metrics_full(y: np.ndarray, p: np.ndarray) -> dict:
    yp = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yp, labels=[0, 1]).ravel()
    pe, _ = pos_ece(y, p)
    return {
        "accuracy": round(float(accuracy_score(y, yp)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y, yp)), 4),
        "precision": round(float(precision_score(y, yp, zero_division=0)), 4),
        "recall": round(float(recall_score(y, yp, zero_division=0)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
        "f1": round(float(f1_score(y, yp, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
        "pos_class_ece": pe,
        "confidence_ece": conf_ece(y, p),
        "cm": [int(tn), int(fp), int(fn), int(tp)],
    }


def prep_fold(tr: pd.DataFrame, va: pd.DataFrame, cols: list):
    X_tr, X_va = tr[cols].copy(), va[cols].copy()
    cats = [c for c in cols if c in CAT_FEATURES]
    nums = [c for c in cols if c in NUM_FEATURES]
    meds = {}
    for c in nums:
        med = float(X_tr[c].median()) if X_tr[c].notna().any() else 0.0
        meds[c] = med
        X_tr[c] = X_tr[c].fillna(med).astype(float)
        X_va[c] = X_va[c].fillna(med).astype(float)
    for c in cats:
        X_tr[c] = X_tr[c].fillna("MISSING").astype(str)
        X_va[c] = X_va[c].fillna("MISSING").astype(str)
    return X_tr, X_va, cats, meds


def fit_cw(mtype: str, X_tr: pd.DataFrame, y_tr: np.ndarray, X_va: pd.DataFrame, cats: list):
    if mtype == "CB":
        cb = CatBoostClassifier(
            iterations=150, depth=4, learning_rate=0.06, random_seed=42,
            auto_class_weights="Balanced", verbose=0, allow_writing_files=False,
        )
        cb.fit(X_tr, y_tr, cat_features=cats)
        return cb.predict_proba(X_va)[:, 1], cb
    n_pos, n_neg = max(1, int(y_tr.sum())), max(1, int((y_tr == 0).sum()))
    sw = np.where(y_tr == 1, len(y_tr) / (2.0 * n_pos), len(y_tr) / (2.0 * n_neg))
    ebm = ExplainableBoostingClassifier(random_state=42, max_bins=32, interactions=0, outer_bags=2, inner_bags=0, max_rounds=1000)
    ebm.fit(X_tr, y_tr, sample_weight=sw)
    return ebm.predict_proba(X_va)[:, 1], ebm


def mcnemar_exact(y: np.ndarray, p_a: np.ndarray, p_b: np.ndarray) -> dict:
    ca, cb = ((p_a >= 0.5).astype(int) == y), ((p_b >= 0.5).astype(int) == y)
    b, c = int(np.sum(ca & ~cb)), int(np.sum(~ca & cb))
    pval = float(binomtest(min(b, c), b + c, 0.5).pvalue) if (b + c) > 0 else 1.0
    return {"model_a_only_correct": b, "model_b_only_correct": c, "mcnemar_exact_p": round(pval, 4)}


def main():
    raw = pd.read_csv(RAW_CSV)
    elig_norm = raw["eligibility"].astype(str).str.strip().str.lower()
    assert not (set(elig_norm.unique()) - {"eligible", "ineligible"}), "Unexpected eligibility labels!"
    assert raw["eligibility"].isna().sum() == 0, "Missing eligibility labels!"

    df = raw.copy()
    df["y"] = (elig_norm == "eligible").astype(int)
    for c in NUM_FEATURES:
        df[c] = parse_num(df[c])
    for c in CAT_FEATURES:
        df[c] = clean_cat(df[c], c)

    uf = UnionFind(len(df))
    nb_key = raw["surname"].fillna("").astype(str).str.strip().str.lower() + "|" + raw["first_name"].fillna("").astype(str).str.strip().str.lower() + "|" + raw["birthday"].fillna("").astype(str).str.strip().str.lower()
    prof_key = df[ALL_16].fillna("NA").astype(str).agg("|".join, axis=1)
    for key_ser in (nb_key, prof_key):
        seen = {}
        for i, k in enumerate(key_ser):
            if k in seen: uf.union(seen[k], i)
            else: seen[k] = i
    df["uf_group_id"] = [f"UFG_{uf.find(i):03d}" for i in range(len(df))]

    sgkf5 = StratifiedGroupKFold(n_splits=5)
    dev_idx, hold_idx = next(sgkf5.split(df[ALL_16], df["y"], df["uf_group_id"]))
    assert len(set(df.iloc[dev_idx]["uf_group_id"]) & set(df.iloc[hold_idx]["uf_group_id"])) == 0
    assert len(set(nb_key.iloc[dev_idx]) & set(nb_key.iloc[hold_idx])) == 0
    assert len(set(prof_key.iloc[dev_idx]) & set(prof_key.iloc[hold_idx])) == 0

    dev = df.iloc[dev_idx].copy().reset_index(drop=True)
    y_dev = dev["y"].values
    sgkf10 = StratifiedGroupKFold(n_splits=10)
    splits10 = list(sgkf10.split(dev[ALL_16], y_dev, dev["uf_group_id"]))
    for tr_i, va_i in splits10:
        assert len(set(dev.iloc[tr_i]["uf_group_id"]) & set(dev.iloc[va_i]["uf_group_id"])) == 0

    oof_pc = np.zeros(len(dev))
    oof_miss = np.zeros(len(dev))
    X_miss = dev[ALL_16].isna().astype(int).values
    for tr_i, va_i in splits10:
        tr, va = dev.iloc[tr_i], dev.iloc[va_i]
        tr_pc = (tr["monthly_family_income"].fillna(tr["monthly_family_income"].median()) / tr["household_size"].fillna(tr["household_size"].median()).clip(lower=1)).values.reshape(-1, 1)
        va_pc = (va["monthly_family_income"].fillna(tr["monthly_family_income"].median()) / va["household_size"].fillna(tr["household_size"].median()).clip(lower=1)).values.reshape(-1, 1)
        sc = StandardScaler()
        lr = LogisticRegression(max_iter=1000, random_state=42).fit(sc.fit_transform(tr_pc), y_dev[tr_i])
        oof_pc[va_i] = lr.predict_proba(sc.transform(va_pc))[:, 1]
        lr_m = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42).fit(X_miss[tr_i], y_dev[tr_i])
        oof_miss[va_i] = lr_m.predict_proba(X_miss[va_i])[:, 1]

    ablation_configs = [
        ("All_16_Predictors", ALL_16),
        ("Excl_assist_and_clinical_14", [c for c in ALL_16 if c not in ("assistance_type", "patient_clinical_type")]),
        ("Excl_assist_clinical_cost_13", [c for c in ALL_16 if c not in ("assistance_type", "patient_clinical_type", "cost_of_treatment")]),
        ("Excl_sectoral_15", [c for c in ALL_16 if c != "sectoral_membership"]),
        ("Excl_all_4_timing_12", [c for c in ALL_16 if c not in ("assistance_type", "patient_clinical_type", "cost_of_treatment", "sectoral_membership")]),
    ]
    abl_results, cb_shaps, ebm_imps = [], [], []
    oof_cb16 = oof_ebm16 = oof_ens16 = None
    for name, cols in ablation_configs:
        o_cb, o_ebm = np.zeros(len(dev)), np.zeros(len(dev))
        for tr_i, va_i in splits10:
            X_tr, X_va, cats, _ = prep_fold(dev.iloc[tr_i], dev.iloc[va_i], cols)
            pc, mcb = fit_cw("CB", X_tr, y_dev[tr_i], X_va, cats)
            pe, mebm = fit_cw("EBM", X_tr, y_dev[tr_i], X_va, cats)
            o_cb[va_i], o_ebm[va_i] = pc, pe
            if name == "All_16_Predictors":
                cb_shaps.append(np.abs(mcb.get_feature_importance(Pool(X_va, cat_features=cats), type="ShapValues")[:, :-1]))
                g = mebm.explain_global().data()
                ebm_imps.append(dict(zip(g["names"], g["scores"])))
        o_ens = 0.5 * o_cb + 0.5 * o_ebm
        if name == "All_16_Predictors":
            oof_cb16, oof_ebm16, oof_ens16 = o_cb, o_ebm, o_ens
        abl_results.append({"config": name, "n_features": len(cols), "model": "CW_SoftVoting", **metrics_full(y_dev, o_ens)})

    ART.mkdir(parents=True, exist_ok=True)
    CKPT.mkdir(parents=True, exist_ok=True)
    _, curve_cb = pos_ece(y_dev, oof_cb16)
    _, curve_ebm = pos_ece(y_dev, oof_ebm16)
    _, curve_ens = pos_ece(y_dev, oof_ens16)
    plt.figure(figsize=(6, 5))
    plt.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")
    for lbl, crv in [("CW CatBoost", curve_cb), ("CW EBM", curve_ebm), ("CW Soft-Voting", curve_ens)]:
        plt.plot([c["bin_pred"] for c in crv], [c["bin_emp"] for c in crv], marker="o", label=lbl)
    plt.xlabel("Mean Predicted Probability (Positive Class)")
    plt.ylabel("Observed Eligibility Frequency")
    plt.title("Reliability Diagram — Class-Weighted Models (Dev 195)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(ART / "reliability_diagram_classweighted.png", dpi=300)
    plt.close()

    X_full, _, cats_full, fitted_meds = prep_fold(dev, dev, ALL_16)
    _, cb_cw = fit_cw("CB", X_full, y_dev, X_full, cats_full)
    _, ebm_cw = fit_cw("EBM", X_full, y_dev, X_full, cats_full)
    cb_cw.save_model(str(CKPT / "catboost_244_dev_classweighted.cbm"))
    joblib.dump(ebm_cw, CKPT / "ebm_244_dev_classweighted.joblib")

    cfg = {
        "selected_configuration": "ClassWeighted_Equal_SoftVoting",
        "feature_order": ALL_16,
        "fitted_numeric_medians_dev195": fitted_meds,
        "categorical_standardization_mappings": CAT_MAPPINGS,
        "class_order": {"0": "Ineligible", "1": "Eligible"},
        "ensemble_weights": {"CatBoost": 0.5, "EBM": 0.5},
        "classification_threshold": 0.5,
        "held_out_49_evaluated": False,
    }
    (ART / "preprocessing_and_ensemble_config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    dev["age_group"] = pd.cut(dev["age"], bins=[0, 39, 59, 120], labels=["<40", "40-59", "60+"])
    subgroups = {}
    for col in ["sex", "age_group", "employment_status", "disability_status", "sectoral_membership"]:
        sg = {}
        for val, grp in dev.groupby(dev[col].astype(str).fillna("MISSING")):
            if len(grp) < 5: continue
            idx = grp.index.values
            yp = (oof_ens16[idx] >= 0.5).astype(int)
            tn, fp, fn, tp = confusion_matrix(y_dev[idx], yp, labels=[0, 1]).ravel()
            sg[str(val)] = {
                "n": int(len(idx)), "n_pos": int((y_dev[idx] == 1).sum()), "n_neg": int((y_dev[idx] == 0).sum()),
                "acc": round(float(accuracy_score(y_dev[idx], yp)), 4),
                "sens": round(float(tp / (tp + fn)), 4) if (tp + fn) else None,
                "spec": round(float(tn / (tn + fp)), 4) if (tn + fp) else None,
                "fpr": round(float(fp / (fp + tn)), 4) if (fp + tn) else None,
                "fnr": round(float(fn / (fn + tp)), 4) if (fn + tp) else None,
            }
        subgroups[col] = sg

    shap_rank = sorted(zip(ALL_16, [round(float(v), 4) for v in np.vstack(cb_shaps).mean(axis=0)]), key=lambda x: x[1], reverse=True)
    ebm_agg = {}
    for d in ebm_imps:
        for k, v in d.items(): ebm_agg.setdefault(k, []).append(v)
    ebm_rank = sorted([(k, round(float(np.mean(v)), 4)) for k, v in ebm_agg.items()], key=lambda x: x[1], reverse=True)

    res = {
        "assertions_passed": True,
        "uf_unique_groups": int(df["uf_group_id"].nunique()),
        "missingness_only_baseline": metrics_full(y_dev, oof_miss),
        "per_capita_lr_baseline": metrics_full(y_dev, oof_pc),
        "cw_ebm_16": metrics_full(y_dev, oof_ebm16),
        "cw_softvoting_16": metrics_full(y_dev, oof_ens16),
        "paired_mcnemar_ens_vs_percapita": mcnemar_exact(y_dev, oof_ens16, oof_pc),
        "paired_mcnemar_ebm_vs_percapita": mcnemar_exact(y_dev, oof_ebm16, oof_pc),
        "targeted_ablations_cw_softvoting": abl_results,
        "cw_shap_top8": shap_rank[:8],
        "cw_ebm_top8": ebm_rank[:8],
        "cw_subgroups": subgroups,
    }
    (ART / "corrective_audit_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
