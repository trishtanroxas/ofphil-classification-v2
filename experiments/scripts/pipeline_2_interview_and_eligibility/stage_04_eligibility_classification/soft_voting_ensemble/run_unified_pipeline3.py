"""
Pipeline 3 — Unified Dataset Retraining, Patient-Level Leakage Audit, and Final Evaluation.

Combines authentic and synthetic patient records from data/raw/tabular/samples/charity-patient.csv
into a single unified classification dataset with strict patient-level group isolation
(charity_patient_no) across an 80/20 dev/test split and 10-fold StratifiedGroupKFold CV.

Active Models (Fresh Initialization, No Logistic Regression):
  1. CatBoostClassifier
  2. ExplainableBoostingClassifier (EBM)
  3. Equal-Weight Soft-Voting Ensemble (50% CatBoost + 50% EBM)
"""
from __future__ import annotations

import json
import re
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from catboost import CatBoostClassifier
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
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[5]
RAW_CSV = ROOT / "data" / "raw" / "tabular" / "samples" / "charity-patient.csv"
CLEAN_CSV = ROOT / "data" / "processed" / "tabular" / "ofphil_unified_cleaned.csv"
MODEL_DIR = ROOT / "models" / "pipeline_3_unified"
REPORT_DIR = ROOT / "reports" / "pipeline_3_unified"
FIG_DIR = REPORT_DIR / "figures"

NUM_COLS: List[str] = [
    "age",
    "household_size",
    "number_of_dependents",
    "monthly_family_income",
    "monthly_household_obligations_expenses",
    "monthly_utility_expenses",
    "cost_of_treatment",
]

CAT_COLS: List[str] = [
    "sex",
    "marital_status",
    "employment_status",
    "residence_status",
    "educational_attainment",
    "housing_condition",
    "sectoral_membership",
    "disability_status",
    "diagnosis_severity",
    "type_of_treatment_surgery",
    "laterality",
    "patient_clinical_type",
    "assistance_type",
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

FEATURE_COLS: List[str] = NUM_COLS + CAT_COLS
SEED = 42


def _parse_numeric(val: Any) -> float:
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "n/a", "na", "-"):
        return np.nan
    # Strip currency symbols, commas, spaces
    cleaned = re.sub(r"[^\d.\-]", "", s)
    if not cleaned:
        return np.nan
    try:
        return float(cleaned)
    except ValueError:
        return np.nan


class FoldSafePreprocessor:
    """Fits numeric medians and categorical ordinal encoding strictly on training fold."""

    def __init__(self, num_cols: List[str], cat_cols: List[str]) -> None:
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.medians_: Dict[str, float] = {}
        self.encoder_: OrdinalEncoder | None = None

    def fit(self, df: pd.DataFrame) -> "FoldSafePreprocessor":
        for c in self.num_cols:
            med = float(df[c].median()) if df[c].notna().any() else 0.0
            self.medians_[c] = med
        cat_df = df[self.cat_cols].fillna("Unknown").astype(str)
        self.encoder_ = OrdinalEncoder(
            handle_unknown="use_encoded_value",
            unknown_value=-1,
        )
        self.encoder_.fit(cat_df)
        return self

    def transform_for_catboost(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for c in self.num_cols:
            out[c] = df[c].fillna(self.medians_[c]).astype(float)
        for c in self.cat_cols:
            out[c] = df[c].fillna("Unknown").astype(str)
        return out

    def transform_for_ebm(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for c in self.num_cols:
            out[c] = df[c].fillna(self.medians_[c]).astype(float)
        cat_df = df[self.cat_cols].fillna("Unknown").astype(str)
        enc = self.encoder_.transform(cat_df)
        for i, c in enumerate(self.cat_cols):
            out[c] = enc[:, i].astype(float)
        return out


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.50) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else float("nan")
    return {
        "n_samples": int(len(y_true)),
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "roc_auc": round(roc_auc, 4) if not np.isnan(roc_auc) else None,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"TN": tn, "FP": fp, "FN": fn, "TP": tp},
        "class_specific": {
            "INELIGIBLE_0_recall_specificity": round(tn / max(1, tn + fp), 4),
            "ELIGIBLE_1_recall_sensitivity": round(tp / max(1, tp + fn), 4),
        },
    }


def select_dev_threshold(y_true: np.ndarray, oof_probs: np.ndarray) -> float:
    best_th = 0.50
    best_f1 = -1.0
    for th in np.linspace(0.30, 0.70, 81):
        score = f1_score(y_true, (oof_probs >= th).astype(int), average="macro", zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_th = float(th)
    return round(best_th, 4)


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)

    # 1. Load & Clean Unified Dataset
    raw_df = pd.read_csv(RAW_CSV)
    n_raw = len(raw_df)
    n_raw_auth = int((raw_df["data_source"].astype(str).str.upper() == "AUTHENTIC").sum())
    n_raw_synth = int((raw_df["data_source"].astype(str).str.upper() != "AUTHENTIC").sum())

    df = raw_df.copy()
    # Keep only valid Eligible / Ineligible labels
    df["eligibility_norm"] = df["eligibility"].astype(str).str.strip().str.upper()
    df = df[df["eligibility_norm"].isin(["ELIGIBLE", "INELIGIBLE"])].copy()
    n_after_label_filter = len(df)

    # Parse numeric features cleanly
    for c in NUM_COLS:
        df[c] = df[c].apply(_parse_numeric)
    for c in CAT_COLS:
        df[c] = df[c].where(df[c].notna(), np.nan)
        df[c] = df[c].apply(lambda x: str(x).strip() if pd.notna(x) and str(x).strip() != "" else np.nan)

    df["target"] = (df["eligibility_norm"] == "ELIGIBLE").astype(int)
    df["patient_group"] = df["charity_patient_no"].fillna("UNKNOWN_GROUP").astype(str).str.strip()
    df["data_source_norm"] = df["data_source"].fillna("UNKNOWN").astype(str).str.strip().str.upper()

    # Remove exact duplicates on (27 features + target)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=FEATURE_COLS + ["target"], keep="first").reset_index(drop=True)
    n_exact_dups_removed = before_dedup - len(df)

    # Check & resolve conflicting labels on identical 27-feature vectors
    dup_feat_groups = df.groupby(FEATURE_COLS, dropna=False)["target"].nunique()
    conflicting_keys = dup_feat_groups[dup_feat_groups > 1]
    n_conflicts_resolved = int(len(conflicting_keys))
    if n_conflicts_resolved > 0:
        # Keep authentic record if present, else majority/first
        df = df.sort_values(by=["data_source_norm"], ascending=True)  # AUTHENTIC before SYNTHETIC
        df = df.drop_duplicates(subset=FEATURE_COLS, keep="first").reset_index(drop=True)

    n_final = len(df)
    n_final_auth = int((df["data_source_norm"] == "AUTHENTIC").sum())
    n_final_synth = int((df["data_source_norm"] != "AUTHENTIC").sum())
    n_groups = int(df["patient_group"].nunique())
    n_elig = int((df["target"] == 1).sum())
    n_inelig = int((df["target"] == 0).sum())

    # Save cleaned unified dataset (27 features + target + internal provenance)
    out_cols = ["patient_group", "data_source_norm"] + FEATURE_COLS + ["eligibility_norm", "target"]
    df[out_cols].to_csv(CLEAN_CSV, index=False)

    reconciliation = pd.DataFrame(
        [
            {"stage": "Raw dataset (charity-patient.csv)", "records": n_raw, "authentic": n_raw_auth, "synthetic": n_raw_synth, "removed": 0},
            {"stage": "After missing/pending label removal", "records": n_after_label_filter, "authentic": int((df["data_source_norm"] == "AUTHENTIC").sum()), "synthetic": int((df["data_source_norm"] != "AUTHENTIC").sum()), "removed": n_raw - n_after_label_filter},
            {"stage": "After exact duplicate removal", "records": before_dedup - n_exact_dups_removed, "authentic": n_final_auth, "synthetic": n_final_synth, "removed": n_exact_dups_removed},
            {"stage": "Final unified cleaned dataset", "records": n_final, "authentic": n_final_auth, "synthetic": n_final_synth, "removed": n_conflicts_resolved},
        ]
    )
    reconciliation.to_csv(REPORT_DIR / "dataset_reconciliation.csv", index=False)

    # 2. Group-Aware Stratified 80/20 Dev/Test Split
    sgkf_split = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    dev_idx, test_idx = next(sgkf_split.split(df[FEATURE_COLS], df["target"], df["patient_group"]))

    dev_df = df.iloc[dev_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)

    # Patient-level leakage check (Dev vs Test)
    dev_groups = set(dev_df["patient_group"].unique())
    test_groups = set(test_df["patient_group"].unique())
    dev_test_group_overlap = len(dev_groups.intersection(test_groups))

    # Exact feature-row overlap check (Dev vs Test)
    dev_sig = set(dev_df[FEATURE_COLS].fillna("__NA__").astype(str).agg("|".join, axis=1))
    test_sig = set(test_df[FEATURE_COLS].fillna("__NA__").astype(str).agg("|".join, axis=1))
    dev_test_row_overlap = len(dev_sig.intersection(test_sig))

    # 3. Patient-Level Stratified 10-Fold CV on Development Set
    sgkf_10 = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=SEED)
    y_dev = dev_df["target"].values
    groups_dev = dev_df["patient_group"].values
    y_test = test_df["target"].values

    oof_cb = np.zeros(len(dev_df), dtype=float)
    oof_ebm = np.zeros(len(dev_df), dtype=float)
    fold_records: List[Dict[str, Any]] = []
    fold_group_overlaps: List[int] = []
    fold_manifests: List[Dict[str, Any]] = []

    for fold_num, (tr_i, va_i) in enumerate(sgkf_10.split(dev_df[FEATURE_COLS], y_dev, groups_dev), start=1):
        tr_df = dev_df.iloc[tr_i]
        va_df = dev_df.iloc[va_i]

        overlap = len(set(tr_df["patient_group"]).intersection(set(va_df["patient_group"])))
        fold_group_overlaps.append(overlap)

        prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS).fit(tr_df)
        X_tr_cb = prep.transform_for_catboost(tr_df)
        X_va_cb = prep.transform_for_catboost(va_df)
        X_tr_ebm = prep.transform_for_ebm(tr_df)
        X_va_ebm = prep.transform_for_ebm(va_df)

        # Fresh CatBoost
        cb = CatBoostClassifier(
            iterations=400,
            depth=6,
            learning_rate=0.05,
            random_seed=SEED + fold_num,
            eval_metric="Logloss",
            verbose=0,
        )
        cb.fit(X_tr_cb, tr_df["target"].values, cat_features=CAT_COLS)
        p_cb = cb.predict_proba(X_va_cb)[:, 1]
        oof_cb[va_i] = p_cb

        # Fresh EBM
        ebm = ExplainableBoostingClassifier(
            max_bins=64,
            interactions=5,
            learning_rate=0.05,
            max_rounds=1500,
            random_state=SEED + fold_num,
        )
        ebm.fit(X_tr_ebm, tr_df["target"].values)
        p_ebm = ebm.predict_proba(X_va_ebm)[:, 1]
        oof_ebm[va_i] = p_ebm

        p_ens = 0.50 * p_cb + 0.50 * p_ebm

        y_va = va_df["target"].values
        fold_records.append(
            {
                "fold": fold_num,
                "train_n": int(len(tr_df)),
                "val_n": int(len(va_df)),
                "val_eligible": int((y_va == 1).sum()),
                "val_ineligible": int((y_va == 0).sum()),
                "catboost": compute_metrics(y_va, p_cb, 0.50),
                "ebm": compute_metrics(y_va, p_ebm, 0.50),
                "ensemble": compute_metrics(y_va, p_ens, 0.50),
            }
        )
        fold_manifests.append(
            {
                "fold": fold_num,
                "train_n": int(len(tr_df)),
                "val_n": int(len(va_df)),
                "train_groups": int(tr_df["patient_group"].nunique()),
                "val_groups": int(va_df["patient_group"].nunique()),
                "group_overlap": overlap,
            }
        )

    oof_ens = 0.50 * oof_cb + 0.50 * oof_ebm

    # Select optimal thresholds on Development OOF ONLY (never test!)
    th_cb = select_dev_threshold(y_dev, oof_cb)
    th_ebm = select_dev_threshold(y_dev, oof_ebm)
    th_ens = select_dev_threshold(y_dev, oof_ens)

    # Save OOF predictions
    oof_out = pd.DataFrame(
        {
            "patient_group": dev_df["patient_group"],
            "data_source": dev_df["data_source_norm"],
            "y_true": y_dev,
            "prob_catboost": np.round(oof_cb, 6),
            "prob_ebm": np.round(oof_ebm, 6),
            "prob_ensemble": np.round(oof_ens, 6),
        }
    )
    oof_out.to_csv(REPORT_DIR / "oof_predictions.csv", index=False)

    # 4. Retrain Final Models on Full Development Set & Evaluate on Held-Out Test Set
    final_prep = FoldSafePreprocessor(NUM_COLS, CAT_COLS).fit(dev_df)
    X_dev_cb = final_prep.transform_for_catboost(dev_df)
    X_test_cb = final_prep.transform_for_catboost(test_df)
    X_dev_ebm = final_prep.transform_for_ebm(dev_df)
    X_test_ebm = final_prep.transform_for_ebm(test_df)

    final_cb = CatBoostClassifier(
        iterations=400,
        depth=6,
        learning_rate=0.05,
        random_seed=SEED,
        eval_metric="Logloss",
        verbose=0,
    )
    final_cb.fit(X_dev_cb, y_dev, cat_features=CAT_COLS)

    final_ebm = ExplainableBoostingClassifier(
        max_bins=64,
        interactions=5,
        learning_rate=0.05,
        max_rounds=1500,
        random_state=SEED,
    )
    final_ebm.fit(X_dev_ebm, y_dev)

    test_prob_cb = final_cb.predict_proba(X_test_cb)[:, 1]
    test_prob_ebm = final_ebm.predict_proba(X_test_ebm)[:, 1]
    test_prob_ens = 0.50 * test_prob_cb + 0.50 * test_prob_ebm

    # Save new unified checkpoints (preserving historical models/)
    final_cb.save_model(str(MODEL_DIR / "catboost_unified.cbm"))
    joblib.dump(final_ebm, MODEL_DIR / "ebm_unified.joblib")
    joblib.dump(final_prep, MODEL_DIR / "preprocessor_unified.joblib")
    ensemble_cfg = {
        "methodology": "UNIFIED_AUTHENTIC_AND_SYNTHETIC",
        "models": ["CatBoost", "ExplainableBoostingMachine"],
        "weights": {"CatBoost": 0.50, "ExplainableBoostingMachine": 0.50},
        "excluded_models": ["LogisticRegression"],
        "dev_selected_thresholds": {"CatBoost": th_cb, "EBM": th_ebm, "Ensemble": th_ens},
        "num_cols": NUM_COLS,
        "cat_cols": CAT_COLS,
        "feature_cols": FEATURE_COLS,
        "checkpoints": {
            "catboost": "models/pipeline_3_unified/catboost_unified.cbm",
            "ebm": "models/pipeline_3_unified/ebm_unified.joblib",
            "preprocessor": "models/pipeline_3_unified/preprocessor_unified.joblib",
        },
    }
    (MODEL_DIR / "ensemble_config.json").write_text(json.dumps(ensemble_cfg, indent=2), encoding="utf-8")

    # Supplementary Authentic-Only Breakdown on Held-Out Test Set
    auth_mask_test = (test_df["data_source_norm"] == "AUTHENTIC").values
    auth_test_summary = None
    if int(auth_mask_test.sum()) >= 5:
        auth_test_summary = {
            "n_authentic_test": int(auth_mask_test.sum()),
            "catboost": compute_metrics(y_test[auth_mask_test], test_prob_cb[auth_mask_test], th_cb),
            "ebm": compute_metrics(y_test[auth_mask_test], test_prob_ebm[auth_mask_test], th_ebm),
            "ensemble": compute_metrics(y_test[auth_mask_test], test_prob_ens[auth_mask_test], th_ens),
        }

    # Aggregate 10-Fold Mean & SD
    def summarize_cv(model_key: str) -> Dict[str, Any]:
        metrics_keys = ["accuracy", "precision", "recall", "f1_score", "macro_f1", "balanced_accuracy", "roc_auc", "brier_score"]
        out = {}
        for mk in metrics_keys:
            vals = [fr[model_key][mk] for fr in fold_records if fr[model_key][mk] is not None]
            out[mk] = {"mean": round(float(np.mean(vals)), 4), "std": round(float(np.std(vals)), 4)}
        return out

    # 5. SHAP & EBM Explainability
    explainer = shap.TreeExplainer(final_cb)
    shap_vals = explainer.shap_values(X_test_cb)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    mean_abs_shap = np.mean(np.abs(shap_vals), axis=0)
    shap_df = pd.DataFrame({"feature": FEATURE_COLS, "mean_abs_shap": np.round(mean_abs_shap, 6)}).sort_values(
        "mean_abs_shap", ascending=False
    )
    shap_df.to_csv(REPORT_DIR / "shap_feature_importance.csv", index=False)

    ebm_global = final_ebm.explain_global()
    ebm_data = ebm_global.data()
    ebm_imp_df = pd.DataFrame(
        {"term": ebm_data["names"], "importance": np.round(ebm_data["scores"], 6)}
    ).sort_values("importance", ascending=False)
    ebm_imp_df.to_csv(REPORT_DIR / "ebm_feature_importance.csv", index=False)

    # 6. Publication-Ready 300-DPI Figures
    sns.set_theme(style="whitegrid")

    # Fig 1: Unified Dataset Distribution
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)
    sns.countplot(data=df, x="eligibility_norm", hue="data_source_norm", ax=axes[0], palette="Set2")
    axes[0].set_title("Unified Dataset: Class by Provenance")
    axes[0].set_xlabel("Eligibility Class")
    axes[0].set_ylabel("Record Count")
    split_counts = pd.DataFrame(
        {
            "Partition": ["Development (80%)", "Development (80%)", "Held-Out Test (20%)", "Held-Out Test (20%)"],
            "Class": ["ELIGIBLE", "INELIGIBLE", "ELIGIBLE", "INELIGIBLE"],
            "Count": [
                int((y_dev == 1).sum()),
                int((y_dev == 0).sum()),
                int((y_test == 1).sum()),
                int((y_test == 0).sum()),
            ],
        }
    )
    sns.barplot(data=split_counts, x="Partition", y="Count", hue="Class", ax=axes[1], palette="Set1")
    axes[1].set_title("Group-Aware 80/20 Partition Distribution")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig01_unified_dataset_distribution.png", dpi=300)
    plt.close(fig)

    # Fig 2: Confusion Matrices on Held-Out Test
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), dpi=300)
    for ax, (name, probs, th) in zip(
        axes,
        [("CatBoost", test_prob_cb, th_cb), ("EBM", test_prob_ebm, th_ebm), ("50/50 Ensemble", test_prob_ens, th_ens)],
    ):
        cm = confusion_matrix(y_test, (probs >= th).astype(int), labels=[0, 1])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax, xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"])
        ax.set_title(f"{name} (th={th:.2f})")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig02_confusion_matrices_test.png", dpi=300)
    plt.close(fig)

    # Fig 3: ROC Curves on Held-Out Test
    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=300)
    for name, probs in [("CatBoost", test_prob_cb), ("EBM", test_prob_ebm), ("50/50 Ensemble", test_prob_ens)]:
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc_v = roc_auc_score(y_test, probs)
        ax.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {auc_v:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_title("ROC Curves — Unified Held-Out Test Set")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig03_roc_curves_test.png", dpi=300)
    plt.close(fig)

    # Fig 4: Calibration Curves on Held-Out Test
    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=300)
    for name, probs in [("CatBoost", test_prob_cb), ("EBM", test_prob_ebm), ("50/50 Ensemble", test_prob_ens)]:
        prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=8, strategy="uniform")
        brier = brier_score_loss(y_test, probs)
        ax.plot(prob_pred, prob_true, marker="o", lw=2, label=f"{name} (Brier = {brier:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="Perfect Calibration")
    ax.set_title("Calibration Curves — Unified Held-Out Test Set")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig04_calibration_curves_test.png", dpi=300)
    plt.close(fig)

    # Fig 5: Top-12 SHAP (CatBoost) & EBM Global Feature Importance
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), dpi=300)
    top_shap = shap_df.head(12)
    sns.barplot(data=top_shap, y="feature", x="mean_abs_shap", ax=axes[0], color="#2b6cb0")
    axes[0].set_title("Top 12 CatBoost Features (Mean |SHAP|)")
    top_ebm = ebm_imp_df.head(12)
    sns.barplot(data=top_ebm, y="term", x="importance", ax=axes[1], color="#2f855a")
    axes[1].set_title("Top 12 EBM Global Terms")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig05_shap_and_ebm_importance.png", dpi=300)
    plt.close(fig)

    # Save Master Evaluation & Audit JSON
    leakage_audit = {
        "grouping_column": "charity_patient_no",
        "excluded_from_features": True,
        "data_source_excluded_from_features": True,
        "dev_test_patient_group_overlap": dev_test_group_overlap,
        "dev_test_exact_feature_row_overlap": dev_test_row_overlap,
        "cv_10fold_max_patient_group_overlap": max(fold_group_overlaps),
        "preprocessing_fit_scope": "TRAINING_FOLD_ONLY",
        "threshold_selection_scope": "DEVELOPMENT_OOF_ONLY",
        "leakage_free_verified": (dev_test_group_overlap == 0 and max(fold_group_overlaps) == 0),
    }
    (REPORT_DIR / "data_leakage_audit.json").write_text(json.dumps(leakage_audit, indent=2), encoding="utf-8")

    split_manifest = {
        "final_cleaned_size": n_final,
        "unique_patient_groups": n_groups,
        "eligible_count": n_elig,
        "ineligible_count": n_inelig,
        "authentic_count": n_final_auth,
        "synthetic_count": n_final_synth,
        "development_size": int(len(dev_df)),
        "development_groups": len(dev_groups),
        "held_out_test_size": int(len(test_df)),
        "held_out_test_groups": len(test_groups),
        "fold_manifests": fold_manifests,
    }
    (REPORT_DIR / "patient_level_split_manifests.json").write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")

    master_results = {
        "methodology": "SINGLE_UNIFIED_DATASET_AUTHENTIC_PLUS_SYNTHETIC",
        "note": "Main evaluation uses a combined authentic and synthetic dataset and does not represent exclusively real-patient performance.",
        "dataset_summary": split_manifest,
        "leakage_audit": leakage_audit,
        "dev_selected_thresholds": {"CatBoost": th_cb, "EBM": th_ebm, "Ensemble": th_ens},
        "cv_10fold_summary": {
            "CatBoost": summarize_cv("catboost"),
            "EBM": summarize_cv("ebm"),
            "Ensemble": summarize_cv("ensemble"),
        },
        "cv_10fold_per_fold": fold_records,
        "pooled_oof_metrics": {
            "CatBoost": compute_metrics(y_dev, oof_cb, th_cb),
            "EBM": compute_metrics(y_dev, oof_ebm, th_ebm),
            "Ensemble": compute_metrics(y_dev, oof_ens, th_ens),
        },
        "held_out_test_metrics": {
            "CatBoost": compute_metrics(y_test, test_prob_cb, th_cb),
            "EBM": compute_metrics(y_test, test_prob_ebm, th_ebm),
            "Ensemble": compute_metrics(y_test, test_prob_ens, th_ens),
        },
        "supplementary_authentic_only_test": auth_test_summary,
    }
    (REPORT_DIR / "unified_evaluation_results.json").write_text(json.dumps(master_results, indent=2), encoding="utf-8")

    # Summary CSV table
    summary_rows = []
    for m_name in ("CatBoost", "EBM", "Ensemble"):
        cv_m = master_results["cv_10fold_summary"][m_name]
        oof_m = master_results["pooled_oof_metrics"][m_name]
        tst_m = master_results["held_out_test_metrics"][m_name]
        summary_rows.append(
            {
                "Model": m_name,
                "CV_Acc_Mean": cv_m["accuracy"]["mean"],
                "CV_Acc_SD": cv_m["accuracy"]["std"],
                "CV_MacroF1_Mean": cv_m["macro_f1"]["mean"],
                "CV_AUC_Mean": cv_m["roc_auc"]["mean"],
                "OOF_Acc": oof_m["accuracy"],
                "OOF_MacroF1": oof_m["macro_f1"],
                "OOF_AUC": oof_m["roc_auc"],
                "Test_Acc": tst_m["accuracy"],
                "Test_Precision": tst_m["precision"],
                "Test_Recall": tst_m["recall"],
                "Test_F1": tst_m["f1_score"],
                "Test_MacroF1": tst_m["macro_f1"],
                "Test_BalAcc": tst_m["balanced_accuracy"],
                "Test_AUC": tst_m["roc_auc"],
                "Test_Brier": tst_m["brier_score"],
            }
        )
    pd.DataFrame(summary_rows).to_csv(REPORT_DIR / "model_comparison_summary.csv", index=False)

    print("=== PIPELINE 3 UNIFIED RETRAINING COMPLETE ===")
    print(json.dumps(
        {
            "dataset": {"raw": n_raw, "final_cleaned": n_final, "groups": n_groups, "dev": len(dev_df), "test": len(test_df)},
            "leakage_free": leakage_audit["leakage_free_verified"],
            "held_out_test": master_results["held_out_test_metrics"],
            "supplementary_authentic_test": auth_test_summary,
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
