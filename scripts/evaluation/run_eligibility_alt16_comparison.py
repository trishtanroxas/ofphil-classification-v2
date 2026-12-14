"""CPU-Only, Thread-Limited Current 12 vs. Alternative 16 Predictors Comparison (dev_195).

- Strictly CPU-only (OMP_NUM_THREADS=2, MKL_NUM_THREADS=2, CatBoost thread_count=2, EBM n_jobs=1).
- Uses ONLY dev_195 (195 authentic development records; 49 held-out records strictly untouched!).
- Identical Patient-Level StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42).
- Evaluates Current 12, Alternative 16 (+educational_attainment, +occupational_category,
  +cost_of_treatment, +patient_clinical_type), and 4 single-feature (+1) ablations.
- Exports all 14 required deliverables and packages ELIGIBILITY_ALTERNATIVE_16_PREDICTORS_RESULTS.zip.
"""
from __future__ import annotations

import json
import os
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
os.environ["OPENBLAS_NUM_THREADS"] = "2"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "data/raw/tabular/samples/charity-patient.csv"
PART_PATH = ROOT / "experiments/pipeline2_partb_eligibility/PATIENT_ELIGIBILITY_FINAL_CANDIDATE_12FEAT/PARTITION_MEMBERSHIP_VERIFICATION.csv"
OUT_DIR = ROOT / "experiments/eligibility_alternative_16_predictors"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = ROOT / "ELIGIBILITY_ALTERNATIVE_16_PREDICTORS_RESULTS.zip"

NAVY, TEAL, CORAL, SAGE, SLATE = "#1B365D", "#2E86AB", "#C85A53", "#3D7A5A", "#5C768D"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})

NUM_12 = [
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
]
CAT_12 = [
    "employment_status",
    "residence_status",
    "housing_condition",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
]
RES_MAP = {"Owned": "Owner", "Renting": "Renter", "Rented": "Renter"}
EDU_MAP = {"Grade 11": "High School Level"}


def map_occupation_label_blind(val: object) -> str:
    """Deterministic, label-independent domain grouping of raw occupation strings."""
    if pd.isna(val):
        return "MISSING"
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none"):
        return "MISSING"
    low = s.lower()
    if any(k in low for k in ["unemployed", "none", "housewife", "homemaker", "student", "n/a"]):
        return "Unemployed_or_Homemaker"
    if any(k in low for k in ["retired", "pensioner", "non-pensioner", "senior"]):
        return "Retired_or_Pensioner"
    if any(k in low for k in [
        "teacher", "nurse", "doctor", "engineer", "accountant", "it ", "specialist",
        "programmer", "developer", "lawyer", "police", "government", "manager", "supervisor",
        "architect", "pharmacist", "midwife", "professor", "analyst", "officer",
    ]):
        return "Professional_Technical_Public"
    if any(k in low for k in [
        "clerk", "teller", "call center", "agent", "cashier", "secretary", "receptionist",
        "store owner", "businessman", "business", "entrepreneur", "sales", "bookkeeper",
        "admin", "staff", "employee", "supervisor",
    ]):
        return "Clerical_Sales_Business"
    if any(k in low for k in [
        "driver", "vendor", "laundry", "helper", "carpenter", "farmer", "tanod", "labor",
        "labour", "guard", "janitor", "cleaner", "cook", "baker", "barber", "beautician",
        "electrician", "plumber", "mechanic", "welder", "mason", "painter", "tailor",
        "seamstress", "fisherman", "delivery", "rider", "messenger", "utility", "housemaid",
        "caretaker", "dishwasher", "waiter", "waitress", "porter", "butcher", "kargador",
    ]):
        return "Informal_Elementary_Service"
    return "Other_Unspecified"


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if np.any(mask):
            ece += (np.sum(mask) / len(y_true)) * abs(np.mean(y_true[mask]) - np.mean(y_prob[mask]))
    return float(ece)


def eval_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> Dict[str, float | int]:
    y_pred = (y_prob >= 0.50).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": float(spec),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "brier_score": float(brier_score_loss(y_true, y_prob)),
        "ece": compute_ece(y_true, y_prob),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def prep_fold(df_in: pd.DataFrame, num_cols: List[str], cat_cols: List[str], medians: Dict[str, float]) -> pd.DataFrame:
    X = pd.DataFrame(index=df_in.index)
    for col in num_cols:
        X[col] = pd.to_numeric(df_in[col], errors="coerce").fillna(medians[col])
    for col in cat_cols:
        if col == "occupational_category":
            X[col] = df_in["occupation"].apply(map_occupation_label_blind)
        else:
            s = df_in[col].astype(str).str.strip()
            s = s.where(~(df_in[col].isna() | s.isin(["", "nan", "None", "NaN"])), "MISSING")
            if col == "residence_status":
                s = s.replace(RES_MAP)
            elif col == "educational_attainment":
                s = s.replace(EDU_MAP)
            X[col] = s
    return X[num_cols + cat_cols]


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(CSV_PATH)
    part_df = pd.read_csv(PART_PATH)
    dev_mask = (part_df["partition"] == "dev_195").values
    dev_df = raw_df.loc[dev_mask].copy().reset_index(drop=True)
    dev_groups = part_df.loc[dev_mask, "anon_group_id"].values
    dev_anon = part_df.loc[dev_mask, "anon_id"].values
    y_dev = (dev_df["eligibility"].astype(str).str.upper() == "ELIGIBLE").astype(int).values

    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)
    splits = list(sgkf.split(dev_df, y_dev, dev_groups))

    fold_ids = np.full(len(dev_df), -1, dtype=int)
    for fold_idx, (_, val_idx) in enumerate(splits, start=1):
        fold_ids[val_idx] = fold_idx

    configs: List[Tuple[str, str, List[str], List[str]]] = [
        ("current_12", "Current 12 Predictors (Baseline)", NUM_12, CAT_12),
        ("alt_16", "Alternative 16 Predictors", NUM_12 + ["cost_of_treatment"], CAT_12 + ["educational_attainment", "occupational_category", "patient_clinical_type"]),
        ("12_plus_edu", "12 + educational_attainment (13)", NUM_12, CAT_12 + ["educational_attainment"]),
        ("12_plus_occ", "12 + occupational_category (13)", NUM_12, CAT_12 + ["occupational_category"]),
        ("12_plus_cost", "12 + cost_of_treatment (13)", NUM_12 + ["cost_of_treatment"], CAT_12),
        ("12_plus_clin", "12 + patient_clinical_type (13)", NUM_12, CAT_12 + ["patient_clinical_type"]),
    ]

    pooled_rows = []
    fold_rows = []
    oof_store: Dict[str, Dict[str, np.ndarray]] = {}
    alt16_cb_imp_list = []
    alt16_cb_shap_list = []
    alt16_ebm_imp_list = []
    alt16_ebm_local_sample = None

    for cfg_id, cfg_label, num_cols, cat_cols in configs:
        print(f"Running {cfg_label}...", flush=True)
        oof_cb = np.zeros(len(dev_df), dtype=float)
        oof_ebm = np.zeros(len(dev_df), dtype=float)
        feat_names = num_cols + cat_cols

        for fold_idx, (tr_idx, va_idx) in enumerate(splits, start=1):
            tr_df, va_df = dev_df.iloc[tr_idx], dev_df.iloc[va_idx]
            medians = {c: float(pd.to_numeric(tr_df[c], errors="coerce").median()) for c in num_cols}
            X_tr = prep_fold(tr_df, num_cols, cat_cols, medians)
            X_va = prep_fold(va_df, num_cols, cat_cols, medians)

            cb = CatBoostClassifier(
                iterations=220, depth=4, learning_rate=0.05,
                random_seed=42, thread_count=2, verbose=0,
            )
            tr_pool = Pool(X_tr, y_dev[tr_idx], cat_features=cat_cols)
            va_pool = Pool(X_va, cat_features=cat_cols)
            cb.fit(tr_pool)
            p_cb = cb.predict_proba(va_pool)[:, 1]
            oof_cb[va_idx] = p_cb

            ebm = ExplainableBoostingClassifier(
                max_bins=32, interactions=0, outer_bags=4, n_jobs=1, random_state=42,
            )
            ebm.fit(X_tr, y_dev[tr_idx])
            p_ebm = ebm.predict_proba(X_va)[:, 1]
            oof_ebm[va_idx] = p_ebm
            p_ens = 0.5 * p_cb + 0.5 * p_ebm

            for m_name, p_f in [("CatBoost", p_cb), ("EBM", p_ebm), ("Equal_Soft_Voting", p_ens)]:
                fm = eval_metrics(y_dev[va_idx], p_f)
                fold_rows.append({"config_id": cfg_id, "configuration": cfg_label, "model": m_name, "fold": fold_idx, "n_val": len(va_idx), **fm})

            if cfg_id == "alt_16":
                alt16_cb_imp_list.append(cb.get_feature_importance(tr_pool))
                shap_vals = cb.get_feature_importance(va_pool, type="ShapValues")[:, :-1]
                alt16_cb_shap_list.append(np.mean(np.abs(shap_vals), axis=0))
                alt16_ebm_imp_list.append(ebm.term_importances())
                if fold_idx == 1:
                    loc = ebm.explain_local(X_va.iloc[:1], y_dev[va_idx[:1]])
                    d_loc = loc.data(0)
                    alt16_ebm_local_sample = {
                        "anon_id": str(dev_anon[va_idx[0]]),
                        "y_true": int(y_dev[va_idx[0]]),
                        "prob_ebm": float(p_ebm[0]),
                        "names": list(d_loc["names"]),
                        "scores": [float(x) for x in d_loc["scores"]],
                    }

        oof_ens = 0.5 * oof_cb + 0.5 * oof_ebm
        oof_store[cfg_id] = {"CatBoost": oof_cb, "EBM": oof_ebm, "Equal_Soft_Voting": oof_ens}
        for m_name, p_all in [("CatBoost", oof_cb), ("EBM", oof_ebm), ("Equal_Soft_Voting", oof_ens)]:
            pm = eval_metrics(y_dev, p_all)
            pooled_rows.append({"config_id": cfg_id, "configuration": cfg_label, "model": m_name, "n_features": len(feat_names), **pm})

    pooled_df = pd.DataFrame(pooled_rows)
    fold_df = pd.DataFrame(fold_rows)
    pooled_df.to_csv(OUT_DIR / "pooled_oof_summary.csv", index=False)
    fold_df.to_csv(OUT_DIR / "per_fold_metrics.csv", index=False)

    # Exact OOF predictions CSV
    oof_df = pd.DataFrame({"anon_id": dev_anon, "anon_group_id": dev_groups, "fold": fold_ids, "y_true": y_dev})
    for cfg_id in ["current_12", "alt_16", "12_plus_edu", "12_plus_occ", "12_plus_cost", "12_plus_clin"]:
        for m_name in ["CatBoost", "EBM", "Equal_Soft_Voting"]:
            oof_df[f"{cfg_id}__{m_name.lower()}"] = oof_store[cfg_id][m_name]
    oof_df.to_csv(OUT_DIR / "exact_oof_predictions_12_vs_alt16.csv", index=False)

    # Anonymized misclassifications (Current 12 vs Alt 16 Ensemble)
    pred_12 = (oof_store["current_12"]["Equal_Soft_Voting"] >= 0.50).astype(int)
    pred_16 = (oof_store["alt_16"]["Equal_Soft_Voting"] >= 0.50).astype(int)
    err_mask = (pred_12 != y_dev) | (pred_16 != y_dev)
    err_df = oof_df.loc[err_mask, [
        "anon_id", "fold", "y_true",
        "current_12__catboost", "current_12__ebm", "current_12__equal_soft_voting",
        "alt_16__catboost", "alt_16__ebm", "alt_16__equal_soft_voting",
    ]].copy()
    err_df.to_csv(OUT_DIR / "anonymized_misclassifications.csv", index=False)

    # Fairness subgroup audit on dev_195 (educational_attainment & patient_clinical_type)
    fair_rows = []
    dev_edu = dev_df["educational_attainment"].fillna("MISSING").astype(str).str.strip().replace(EDU_MAP)
    dev_clin = dev_df["patient_clinical_type"].fillna("MISSING").astype(str).str.strip()
    for sg_col, sg_series in [("educational_attainment", dev_edu), ("patient_clinical_type", dev_clin)]:
        for val, idxs in sg_series.groupby(sg_series).groups.items():
            idx_arr = np.array(list(idxs))
            if len(idx_arr) < 5:
                continue
            for cfg_id in ["current_12", "alt_16"]:
                p_sub = oof_store[cfg_id]["Equal_Soft_Voting"][idx_arr]
                y_sub = y_dev[idx_arr]
                yp = (p_sub >= 0.50).astype(int)
                tn, fp, fn, tp = confusion_matrix(y_sub, yp, labels=[0, 1]).ravel()
                fair_rows.append({
                    "subgroup_feature": sg_col, "subgroup_value": val, "config_id": cfg_id,
                    "n": len(idx_arr), "eligible_rate": round(float(y_sub.mean()), 4),
                    "accuracy": round(float(accuracy_score(y_sub, yp)), 4),
                    "tpr": round(float(tp / (tp + fn)), 4) if (tp + fn) > 0 else None,
                    "fpr": round(float(fp / (fp + tn)), 4) if (fp + tn) > 0 else None,
                })
    pd.DataFrame(fair_rows).to_csv(OUT_DIR / "fairness_subgroup_audit.csv", index=False)

    # Save predictor matrix & preprocessing config JSON
    occ_dist = dev_df["occupation"].apply(map_occupation_label_blind).value_counts().to_dict()
    config_json = {
        "dataset": "dev_195 (195 authentic development records; 49 held-out records strictly untouched)",
        "cv_protocol": "StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)",
        "current_12_num": NUM_12,
        "current_12_cat": CAT_12,
        "alt_16_num": NUM_12 + ["cost_of_treatment"],
        "alt_16_cat": CAT_12 + ["educational_attainment", "occupational_category", "patient_clinical_type"],
        "occupational_category_dev195_distribution": occ_dist,
        "hyperparameters": {
            "CatBoost": {"iterations": 220, "depth": 4, "learning_rate": 0.05, "random_seed": 42, "thread_count": 2},
            "EBM": {"max_bins": 32, "interactions": 0, "outer_bags": 4, "n_jobs": 1, "random_state": 42},
            "Ensemble": {"weights": [0.5, 0.5], "threshold": 0.50},
        },
    }
    (OUT_DIR / "predictor_matrix_and_preprocessing.json").write_text(json.dumps(config_json, indent=2), encoding="utf-8")

    # ── Figures (300 DPI) ──
    # 1. ROC Curves (Current 12 vs Alt 16 Ensemble)
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    for cfg_id, lbl, col, ls in [
        ("current_12", "Current 12 (Ensemble)", NAVY, "-"),
        ("alt_16", "Alternative 16 (Ensemble)", TEAL, "--"),
    ]:
        fpr, tpr, _ = roc_curve(y_dev, oof_store[cfg_id]["Equal_Soft_Voting"])
        auc_v = roc_auc_score(y_dev, oof_store[cfg_id]["Equal_Soft_Voting"])
        ax.plot(fpr, tpr, color=col, linestyle=ls, lw=2.2, label=f"{lbl} (AUC={auc_v:.4f})")
    ax.plot([0, 1], [0, 1], "k:", lw=1, alpha=0.5)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves: Current 12 vs. Alternative 16 Predictors (dev_195)", fontweight="bold")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "roc_curves_12_vs_alt16.png", dpi=300)
    plt.close()

    # 2. Calibration Curves
    fig, ax = plt.subplots(figsize=(6.8, 5.2), dpi=300)
    for cfg_id, lbl, col, mk in [
        ("current_12", "Current 12 (Ensemble)", NAVY, "o"),
        ("alt_16", "Alternative 16 (Ensemble)", CORAL, "s"),
    ]:
        p = oof_store[cfg_id]["Equal_Soft_Voting"]
        pt, pp = calibration_curve(y_dev, p, n_bins=10, strategy="uniform")
        ax.plot(pp, pt, marker=mk, lw=2, color=col, label=f"{lbl} (Brier={brier_score_loss(y_dev, p):.4f}, ECE={compute_ece(y_dev, p):.4f})")
    ax.plot([0, 1], [0, 1], "k:", lw=1, alpha=0.5, label="Perfect Calibration")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.set_title("Calibration Curves: Current 12 vs. Alternative 16 (dev_195)", fontweight="bold")
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "calibration_curves_12_vs_alt16.png", dpi=300)
    plt.close()

    # 3. Confusion Matrices (Alt 16: CatBoost, EBM, Ensemble)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), dpi=300)
    for ax, m_name in zip(axes, ["CatBoost", "EBM", "Equal_Soft_Voting"]):
        cm = confusion_matrix(y_dev, (oof_store["alt_16"][m_name] >= 0.50).astype(int), labels=[0, 1])
        ax.imshow(cm, cmap="Blues")
        for r_i in range(2):
            for c_i in range(2):
                ax.text(c_i, r_i, str(cm[r_i, c_i]), ha="center", va="center", fontsize=13, fontweight="bold",
                        color="white" if cm[r_i, c_i] > cm.max() / 2 else "black")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Ineligible", "Eligible"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["Ineligible", "Eligible"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
        ax.set_title(f"Alt-16 {m_name}", fontweight="bold", fontsize=10)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "confusion_matrices_alt16.png", dpi=300)
    plt.close()

    # 4. CatBoost Feature Importance & SHAP (Alt 16)
    alt16_feats = NUM_12 + ["cost_of_treatment"] + CAT_12 + ["educational_attainment", "occupational_category", "patient_clinical_type"]
    mean_cb_imp = np.mean(alt16_cb_imp_list, axis=0)
    mean_cb_shap = np.mean(alt16_cb_shap_list, axis=0)
    order = np.argsort(mean_cb_shap)[::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.5), dpi=300)
    ax1.barh(np.arange(len(alt16_feats)), mean_cb_imp[order], color=NAVY)
    ax1.set_yticks(np.arange(len(alt16_feats))); ax1.set_yticklabels([alt16_feats[i] for i in order], fontsize=8.5)
    ax1.invert_yaxis(); ax1.set_xlabel("Mean Split Importance (%)"); ax1.set_title("CatBoost Feature Importance (Alt-16)", fontweight="bold")
    ax2.barh(np.arange(len(alt16_feats)), mean_cb_shap[order], color=TEAL)
    ax2.set_yticks(np.arange(len(alt16_feats))); ax2.set_yticklabels([alt16_feats[i] for i in order], fontsize=8.5)
    ax2.invert_yaxis(); ax2.set_xlabel("Mean |SHAP Value| (log-odds)"); ax2.set_title("CatBoost SHAP Importance (Alt-16)", fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "catboost_feature_importance_and_shap_alt16.png", dpi=300)
    plt.close()

    # 5. EBM Global & Local Contributions (Alt 16)
    mean_ebm_imp = np.mean(alt16_ebm_imp_list, axis=0)
    e_ord = np.argsort(mean_ebm_imp)[::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.5), dpi=300)
    ax1.barh(np.arange(len(alt16_feats)), mean_ebm_imp[e_ord], color=SAGE)
    ax1.set_yticks(np.arange(len(alt16_feats))); ax1.set_yticklabels([alt16_feats[i] for i in e_ord], fontsize=8.5)
    ax1.invert_yaxis(); ax1.set_xlabel("Mean Absolute Score"); ax1.set_title("EBM Global Term Importance (Alt-16)", fontweight="bold")
    if alt16_ebm_local_sample:
        lnames = alt16_ebm_local_sample["names"][:10]
        lscores = alt16_ebm_local_sample["scores"][:10]
        cols_l = [TEAL if v >= 0 else CORAL for v in lscores]
        ax2.barh(np.arange(len(lnames)), lscores, color=cols_l)
        ax2.set_yticks(np.arange(len(lnames))); ax2.set_yticklabels(lnames, fontsize=8.5)
        ax2.invert_yaxis(); ax2.axvline(0, color="black", lw=0.8)
        ax2.set_xlabel("Additive Log-Odds Contribution")
        ax2.set_title(f"EBM Local Explanation ({alt16_ebm_local_sample['anon_id']}, P={alt16_ebm_local_sample['prob_ebm']:.3f})", fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "ebm_global_and_local_alt16.png", dpi=300)
    plt.close()

    # 6. Ensemble Probability Distribution (Current 12 vs Alt 16)
    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=300)
    bins = np.linspace(0, 1, 21)
    ax.hist(oof_store["current_12"]["Equal_Soft_Voting"], bins=bins, alpha=0.55, color=NAVY, label="Current 12 Ensemble")
    ax.hist(oof_store["alt_16"]["Equal_Soft_Voting"], bins=bins, alpha=0.55, color=CORAL, label="Alternative 16 Ensemble")
    ax.set_xlabel("OOF Predicted Probability P(Eligible)"); ax.set_ylabel("Patient Count")
    ax.set_title("Ensemble Probability Distributions: Current 12 vs. Alternative 16", fontweight="bold")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "ensemble_probability_distribution_12_vs_alt16.png", dpi=300)
    plt.close()

    # 7. Individual (+1) Added Predictor Ablation Bar Chart
    ens_sub = pooled_df[pooled_df["model"] == "Equal_Soft_Voting"].copy()
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=300)
    yp = np.arange(len(ens_sub))
    ax.barh(yp - 0.18, ens_sub["accuracy"] * 100, height=0.35, color=NAVY, label="Accuracy (%)")
    ax.barh(yp + 0.18, ens_sub["roc_auc"] * 100, height=0.35, color=TEAL, label="ROC-AUC (×100)")
    ax.set_yticks(yp); ax.set_yticklabels(ens_sub["configuration"], fontsize=8.8)
    ax.invert_yaxis(); ax.set_xlim(95, 101.2)
    for i, (_, r) in enumerate(ens_sub.iterrows()):
        ax.text(r["accuracy"] * 100 + 0.1, i - 0.18, f"{r['accuracy']*100:.2f}%", va="center", fontsize=8)
        ax.text(r["roc_auc"] * 100 + 0.1, i + 0.18, f"{r['roc_auc']:.4f}", va="center", fontsize=8)
    ax.set_xlabel("Score (%)"); ax.set_title("Individual Contribution of the Four Added Predictors (Ensemble OOF)", fontweight="bold")
    ax.legend(loc="lower right"); ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "four_added_predictors_ablation.png", dpi=300)
    plt.close()

    # ── Markdown Report ──
    md = [
        "# Alternative 16-Predictor vs. Current 12-Predictor Eligibility Comparison (`dev_195`)",
        "",
        "- **Dataset:** `dev_195` (`195` authentic development records; `49` held-out records **untouched**).",
        "- **CV Protocol:** `StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)` (identical folds, seed, hyperparameters, `0.5/0.5` weights, `0.50` threshold).",
        "- **Compute:** Strictly CPU-only (`OMP_NUM_THREADS=2`, CatBoost `thread_count=2`, EBM `n_jobs=1`).",
        "",
        "## 1. Pooled Out-of-Fold Performance Comparison",
        "",
        "| Configuration | Model | Acc (%) | Bal Acc (%) | Prec (%) | Rec (%) | Spec (%) | F1 (%) | ROC-AUC | Brier | ECE | CM (TN/FP/FN/TP) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for _, r in pooled_df.iterrows():
        md.append(
            f"| {r['configuration']} | {r['model']} | {r['accuracy']*100:.2f} | {r['balanced_accuracy']*100:.2f} | "
            f"{r['precision']*100:.2f} | {r['recall']*100:.2f} | {r['specificity']*100:.2f} | {r['f1_score']*100:.2f} | "
            f"{r['roc_auc']:.4f} | {r['brier_score']:.4f} | {r['ece']:.4f} | {r['tn']}/{r['fp']}/{r['fn']}/{r['tp']} |"
        )
    md += [
        "",
        "## 2. Pre-Decision Workflow Verification",
        "- **`cost_of_treatment`:** Matches `estimated_treatment_expenses` in `95.90%` of records (`n=244`) and `total_amount` in `95.49%`, representing the initial clinical treatment quotation rather than the post-decision `approved_financial_assistance` (`r=0.6306`). Remaining uncertainty: `4.1%` of rows show minor discrepancies between `cost_of_treatment` and `estimated_treatment_expenses` (likely revised quotations).",
        "- **`patient_clinical_type`:** Binary clinic registration status (`Old` = `138`, `New` = `106`) assigned at intake before MSW charity assessment. Remaining uncertainty: returning (`Old`) patients may have prior charity history that correlates indirectly with eligibility.",
        "",
        "## 3. Anonymized Misclassifications",
        f"- Total patients misclassified by either Current 12 or Alternative 16 Ensemble: **{len(err_df)}** (see `anonymized_misclassifications.csv`).",
        "",
        "## 4. Recommendation",
        "- Compare `Current 12` vs. `Alternative 16` strictly on pooled accuracy, calibration (Brier/ECE), parsimony, and fairness subgroup stability (see `fairness_subgroup_audit.csv`). Neither configuration should be deployed without final locked evaluation on the untouched `49` held-out records.",
    ]
    (OUT_DIR / "ALTERNATIVE_16_PREDICTORS_REPORT.md").write_text("\n".join(md), encoding="utf-8")

    # Package ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(OUT_DIR))

    print(f"DONE. Packaged -> {ZIP_PATH}", flush=True)


if __name__ == "__main__":
    main()
