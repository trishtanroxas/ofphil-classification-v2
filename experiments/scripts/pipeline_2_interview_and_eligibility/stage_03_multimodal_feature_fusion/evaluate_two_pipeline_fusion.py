"""
OFPHIL Two-Pipeline Hybrid Multimodal Fusion — Patient-Level 10-Fold Stratified CV,
Calibration Analysis, and Honest Modality Ablation (CatBoost + EBM + 50/50 Soft Voting).

Scientific Integrity:
- Evaluates authentic patients from data/processed/tabular/ofphil_authentic_patients.csv.
- Preserves existing production checkpoints in models/pipeline_3_unified/ untouched.
- Compares:
    * Model A: Structured Socioeconomic & Medical Features Only (20 features)
    * Model B: Structured + Document Availability Visual Evidence (27 features)
  and explicitly reports that Model C/D (+ SBERT-RF textual / CNN forensic features)
  cannot be trained without fabricating/stitching unlinked patient records.
- Uses strict 50/50 Soft Voting: P(Eligible) = 0.50 * P_CatBoost + 0.50 * P_EBM.
"""
import json
import time
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[4]
DATA_PATH = ROOT / "data" / "processed" / "tabular" / "ofphil_authentic_patients.csv"
CFG_PATH = ROOT / "models" / "pipeline_3_unified" / "ensemble_config.json"
OUT_DIR = ROOT / "experiments" / "reports" / "two_pipeline_fusion"
FIG_DIR = OUT_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

DOC_COLS = [
    "certificate_of_indigency",
    "proof_of_income_employment",
    "government_id",
    "utility_bill_document",
    "referral_letter",
    "philhealth_document",
    "medical_record_diagnosis_treatment_plan",
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def expected_calibration_error(y_true, y_prob, n_bins=10):
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi) if i == n_bins - 1 else (y_prob >= lo) & (y_prob < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(np.mean(y_true[mask]) - np.mean(y_prob[mask]))
    return float(ece)


def compute_metrics(y_true, y_prob, threshold=0.5):
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0,
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "brier_score": float(brier_score_loss(y_true, y_prob)),
        "ece": expected_calibration_error(y_true, y_prob),
        "confusion_matrix": cm.tolist(),
    }


def resolve_target(df: pd.DataFrame) -> np.ndarray:
    for col in ["eligibility_status", "target", "eligible", "is_eligible", "charity_eligibility", "final_eligibility"]:
        if col in df.columns:
            s = df[col]
            if s.dtype == object:
                return s.astype(str).str.strip().str.lower().isin(["eligible", "1", "yes", "true", "approved"]).astype(int).values
            return s.astype(int).values
    raise ValueError(f"Could not find target column in {list(df.columns)}")


def run_10fold_cv(df: pd.DataFrame, y: np.ndarray, num_cols, cat_cols):
    feature_cols = num_cols + cat_cols
    X = df[feature_cols].copy()
    for c in num_cols:
        X[c] = pd.to_numeric(X[c], errors="coerce")
    for c in cat_cols:
        X[c] = X[c].fillna("Missing").astype(str)

    skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=RANDOM_STATE)
    cb_oof = np.zeros(len(X), dtype=float)
    ebm_oof = np.zeros(len(X), dtype=float)
    ens_oof = np.zeros(len(X), dtype=float)
    fold_records = []

    cb_lat_ms, ebm_lat_ms = [], []

    for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(X, y), start=1):
        X_tr, X_va = X.iloc[tr_idx].copy(), X.iloc[va_idx].copy()
        y_tr, y_va = y[tr_idx], y[va_idx]

        # 1. CatBoost (handles categoricals natively; fit strictly on train fold)
        cb = CatBoostClassifier(
            iterations=250,
            depth=5,
            learning_rate=0.05,
            random_seed=RANDOM_STATE,
            verbose=0,
            auto_class_weights="Balanced",
        )
        cb.fit(X_tr, y_tr, cat_features=cat_cols)
        t0 = time.perf_counter()
        p_cb = cb.predict_proba(X_va)[:, 1]
        cb_lat_ms.append((time.perf_counter() - t0) * 1000.0 / len(X_va))
        cb_oof[va_idx] = p_cb

        # 2. EBM (fit preprocessor strictly on train fold)
        prep = ColumnTransformer(
            transformers=[
                ("num", SimpleImputer(strategy="median"), num_cols),
                (
                    "cat",
                    Pipeline([
                        ("imp", SimpleImputer(strategy="constant", fill_value="Missing")),
                        ("ord", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
                    ]),
                    cat_cols,
                ),
            ]
        )
        X_tr_enc = prep.fit_transform(X_tr)
        X_va_enc = prep.transform(X_va)

        ebm = ExplainableBoostingClassifier(
            max_bins=64,
            interactions=0,
            random_state=RANDOM_STATE,
            n_jobs=1,
        )
        ebm.fit(X_tr_enc, y_tr)
        t0 = time.perf_counter()
        p_ebm = ebm.predict_proba(X_va_enc)[:, 1]
        ebm_lat_ms.append((time.perf_counter() - t0) * 1000.0 / len(X_va))
        ebm_oof[va_idx] = p_ebm

        # 3. Strict 50/50 Decision-Level Soft Voting
        p_ens = 0.50 * p_cb + 0.50 * p_ebm
        ens_oof[va_idx] = p_ens

        fold_records.append({
            "fold": fold_idx,
            "n_val": int(len(va_idx)),
            "catboost_acc": float(accuracy_score(y_va, (p_cb >= 0.5).astype(int))),
            "ebm_acc": float(accuracy_score(y_va, (p_ebm >= 0.5).astype(int))),
            "ensemble_acc": float(accuracy_score(y_va, (p_ens >= 0.5).astype(int))),
            "ensemble_macro_f1": float(f1_score(y_va, (p_ens >= 0.5).astype(int), average="macro")),
            "ensemble_roc_auc": float(roc_auc_score(y_va, p_ens)) if len(np.unique(y_va)) > 1 else None,
        })

    return {
        "catboost_oof": cb_oof,
        "ebm_oof": ebm_oof,
        "ensemble_oof": ens_oof,
        "catboost_metrics": compute_metrics(y, cb_oof, threshold=0.5),
        "ebm_metrics": compute_metrics(y, ebm_oof, threshold=0.5),
        "ensemble_metrics": compute_metrics(y, ens_oof, threshold=0.5),
        "fold_records": fold_records,
        "cv_summary": {
            "catboost_acc_mean": float(np.mean([f["catboost_acc"] for f in fold_records])),
            "catboost_acc_std": float(np.std([f["catboost_acc"] for f in fold_records])),
            "ebm_acc_mean": float(np.mean([f["ebm_acc"] for f in fold_records])),
            "ebm_acc_std": float(np.std([f["ebm_acc"] for f in fold_records])),
            "ensemble_acc_mean": float(np.mean([f["ensemble_acc"] for f in fold_records])),
            "ensemble_acc_std": float(np.std([f["ensemble_acc"] for f in fold_records])),
            "ensemble_macro_f1_mean": float(np.mean([f["ensemble_macro_f1"] for f in fold_records])),
            "ensemble_macro_f1_std": float(np.std([f["ensemble_macro_f1"] for f in fold_records])),
        },
        "latency_ms_per_patient": {
            "catboost": round(float(np.mean(cb_lat_ms)), 3),
            "ebm": round(float(np.mean(ebm_lat_ms)), 3),
            "ensemble_total": round(float(np.mean(cb_lat_ms) + np.mean(ebm_lat_ms)), 3),
        },
    }


def main():
    with open(CFG_PATH, encoding="utf-8") as f:
        cfg = json.load(f)

    df = pd.read_csv(DATA_PATH)
    y = resolve_target(df)
    print(f"Loaded authentic patients: n={len(df)}, Eligible={int(y.sum())}, Ineligible={int((y == 0).sum())}")

    num_cols = [c for c in cfg["num_cols"] if c in df.columns]
    cat_cols_all = [c for c in cfg["cat_cols"] if c in df.columns]
    cat_cols_struct_only = [c for c in cat_cols_all if c not in DOC_COLS]

    print(f"Running 10-Fold Stratified CV — Model A (Structured Only: {len(num_cols)+len(cat_cols_struct_only)} features)...")
    res_a = run_10fold_cv(df, y, num_cols, cat_cols_struct_only)

    print(f"Running 10-Fold Stratified CV — Model B (Structured + Document Evidence: {len(num_cols)+len(cat_cols_all)} features)...")
    res_b = run_10fold_cv(df, y, num_cols, cat_cols_all)

    # Save raw OOF predictions CSV (Model B = full 27 approved predictors)
    oof_df = pd.DataFrame({
        "row_idx": np.arange(len(df)),
        "y_true": y,
        "catboost_prob": np.round(res_b["catboost_oof"], 6),
        "ebm_prob": np.round(res_b["ebm_oof"], 6),
        "ensemble_prob": np.round(res_b["ensemble_oof"], 6),
        "ensemble_pred": (res_b["ensemble_oof"] >= 0.5).astype(int),
        "struct_only_ensemble_prob": np.round(res_a["ensemble_oof"], 6),
    })
    oof_df.to_csv(OUT_DIR / "oof_10fold_eligibility_predictions.csv", index=False)

    # Plot 1: Confusion Matrices (CatBoost, EBM, 50/50 Soft Voting)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0))
    for ax, (title, m) in zip(
        axes,
        [
            ("CatBoost (10-Fold OOF)", res_b["catboost_metrics"]),
            ("EBM (10-Fold OOF)", res_b["ebm_metrics"]),
            ("50/50 Soft-Voting Ensemble", res_b["ensemble_metrics"]),
        ],
    ):
        cm = np.array(m["confusion_matrix"])
        sns.heatmap(
            cm, annot=True, fmt="d", cmap="Greens", cbar=False,
            xticklabels=["Ineligible", "Eligible"], yticklabels=["Ineligible", "Eligible"],
            ax=ax, annot_kws={"size": 12, "weight": "bold"},
        )
        ax.set_title(f"{title}\nAcc: {m['accuracy']*100:.2f}% | Macro F1: {m['macro_f1']*100:.2f}%")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig01_eligibility_10fold_cm.png", dpi=300)
    plt.close()

    # Plot 2: ROC & PR Curves
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
    for label, probs, color in [
        ("CatBoost", res_b["catboost_oof"], "#2563EB"),
        ("EBM", res_b["ebm_oof"], "#D97706"),
        ("50/50 Soft-Voting Ensemble", res_b["ensemble_oof"], "#0B6B3A"),
    ]:
        fpr, tpr, _ = roc_curve(y, probs)
        ax1.plot(fpr, tpr, lw=2.2, color=color, label=f"{label} (AUC={roc_auc_score(y, probs):.3f})")
        prec, rec, _ = precision_recall_curve(y, probs)
        ax2.plot(rec, prec, lw=2.2, color=color, label=f"{label} (PR-AUC={average_precision_score(y, probs):.3f})")
    ax1.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.5)
    ax1.set_title(f"Eligibility ROC Curve (10-Fold OOF, n={len(df)})")
    ax1.set_xlabel("False Positive Rate")
    ax1.set_ylabel("True Positive Rate")
    ax1.legend(loc="lower right", fontsize=8.5)
    ax1.grid(alpha=0.25)
    ax2.set_title(f"Eligibility Precision-Recall Curve (10-Fold OOF, n={len(df)})")
    ax2.set_xlabel("Recall")
    ax2.set_ylabel("Precision")
    ax2.legend(loc="lower left", fontsize=8.5)
    ax2.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig02_eligibility_roc_pr.png", dpi=300)
    plt.close()

    # Plot 3: Calibration Curves
    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    ax.plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfect Calibration")
    for label, probs, color in [
        ("CatBoost", res_b["catboost_oof"], "#2563EB"),
        ("EBM", res_b["ebm_oof"], "#D97706"),
        ("50/50 Soft-Voting Ensemble", res_b["ensemble_oof"], "#0B6B3A"),
    ]:
        fp, mp = calibration_curve(y, np.clip(probs, 0, 1), n_bins=8, strategy="uniform")
        ax.plot(mp, fp, marker="o", lw=2, color=color, label=f"{label} (Brier={brier_score_loss(y, probs):.3f}, ECE={expected_calibration_error(y, probs):.3f})")
    ax.set_title(f"Eligibility Calibration Diagram (10-Fold OOF, n={len(df)})")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend(loc="lower right", fontsize=8.2)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig03_eligibility_calibration.png", dpi=300)
    plt.close()

    # Plot 4: Modality Ablation Bar Chart (Model A vs Model B)
    metrics_names = ["Accuracy", "Balanced Acc", "Macro F1", "ROC-AUC"]
    vals_a = [
        res_a["ensemble_metrics"]["accuracy"] * 100,
        res_a["ensemble_metrics"]["balanced_accuracy"] * 100,
        res_a["ensemble_metrics"]["macro_f1"] * 100,
        res_a["ensemble_metrics"]["roc_auc"] * 100,
    ]
    vals_b = [
        res_b["ensemble_metrics"]["accuracy"] * 100,
        res_b["ensemble_metrics"]["balanced_accuracy"] * 100,
        res_b["ensemble_metrics"]["macro_f1"] * 100,
        res_b["ensemble_metrics"]["roc_auc"] * 100,
    ]
    x = np.arange(len(metrics_names))
    w = 0.34
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    b1 = ax.bar(x - w / 2, vals_a, w, label="Model A: Structured Only (20 feats)", color="#64748B")
    b2 = ax.bar(x + w / 2, vals_b, w, label="Model B: Structured + Document Evidence (27 feats)", color="#0B6B3A")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", (bar.get_x() + bar.get_width() / 2, h + 0.8), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics_names)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Score (%)")
    ax.set_title("Modality Ablation — 50/50 Soft-Voting Ensemble (10-Fold OOF)")
    ax.legend(loc="lower right", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig04_modality_ablation.png", dpi=300)
    plt.close()

    # Save JSON summary
    summary = {
        "dataset": {
            "file": str(DATA_PATH.relative_to(ROOT)),
            "n_patients": int(len(df)),
            "eligible_count": int(y.sum()),
            "ineligible_count": int((y == 0).sum()),
            "matched_multimodal_interview_forensic_records": 0,
            "multimodal_limitation_note": (
                "Authentic patient records contain structured socioeconomic/medical features plus 7 document-availability indicators. "
                "Zero matched patient records currently link Pipeline 1 CNN forensic scores and Pipeline 2 SBERT-RF interview transcripts "
                "to the same authentic patient IDs; therefore Models C and D are not fabricated."
            ),
        },
        "model_a_structured_only_20": {
            "catboost": res_a["catboost_metrics"],
            "ebm": res_a["ebm_metrics"],
            "soft_voting_50_50": res_a["ensemble_metrics"],
            "cv_summary": res_a["cv_summary"],
        },
        "model_b_structured_plus_docs_27": {
            "catboost": res_b["catboost_metrics"],
            "ebm": res_b["ebm_metrics"],
            "soft_voting_50_50": res_b["ensemble_metrics"],
            "cv_summary": res_b["cv_summary"],
            "fold_records": res_b["fold_records"],
            "latency_ms_per_patient": res_b["latency_ms_per_patient"],
        },
    }
    with open(OUT_DIR / "two_pipeline_eligibility_10fold_metrics.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== 10-FOLD STRATIFIED CV SUMMARY (Model B: 27 Approved Features) ===")
    for name, m in [
        ("CatBoost", res_b["catboost_metrics"]),
        ("EBM", res_b["ebm_metrics"]),
        ("50/50 Soft-Voting Ensemble", res_b["ensemble_metrics"]),
    ]:
        print(
            f"{name:28s} | Acc={m['accuracy']*100:6.2f}% | BalAcc={m['balanced_accuracy']*100:6.2f}% | "
            f"MacroF1={m['macro_f1']*100:6.2f}% | ROC-AUC={m['roc_auc']*100:6.2f}% | "
            f"Brier={m['brier_score']:.4f} | ECE={m['ece']:.4f}"
        )
    print(f"Model A (Structured Only 20) Ensemble Acc: {res_a['ensemble_metrics']['accuracy']*100:.2f}% | Macro F1: {res_a['ensemble_metrics']['macro_f1']*100:.2f}%")
    print(f"Saved results & 300-DPI figures to: {OUT_DIR}")


if __name__ == "__main__":
    main()
