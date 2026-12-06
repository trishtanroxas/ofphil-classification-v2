"""
Pipeline 2 — SBERT + Random Forest Supervised Interview Response Classification
Training, Hyperparameter Optimization, Calibration, Ablation, Explainability,
and Publication-Quality Evaluation (300-DPI Figures + Metrics JSON + Raw CSV).

Strict Leakage Prevention:
- SBERT checkpoint: experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model
  (trained on train_v3_balanced.csv, threshold tuned on val_v3_balanced_48.csv, NEVER saw locked_eval_balanced_108.csv)
- Random Forest & learned preprocessors (TF-IDF, PCA):
  Fit ONLY on train_v3_balanced.csv (with StratifiedGroupKFold grouped by normalized response).
- Hyperparameter selection & threshold/calibration validation:
  Performed ONLY on CV (train) and val_v3_balanced_48.csv.
- Final locked evaluation:
  Evaluated ONCE on locked_eval_balanced_108.csv (n=108: 54 RELEVANT, 54 IRRELEVANT; 36 EN, 36 FIL, 36 TAG).
"""

import json
import os
import re
import time
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from scipy.spatial.distance import cdist
from sentence_transformers import SentenceTransformer
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data" / "processed" / "pipeline_2_sbert"
SBERT_CKPT = ROOT / "experiments" / "checkpoints" / "pipeline_2" / "sbert_multilingual_minilm_v3" / "best_model"
RF_CKPT_DIR = ROOT / "experiments" / "checkpoints" / "pipeline_2" / "sbert_rf_v1"
REPORT_DIR = ROOT / "experiments" / "reports" / "pipeline_2" / "sbert_rf"
FIG_DIR = REPORT_DIR / "figures"

RF_CKPT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
SBERT_BASELINE_THRESHOLD = 0.37

# Set publication style
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

# Domain cue patterns for structured interview indicators (English, Filipino, Taglish)
CURRENCY_RE = re.compile(r"(php|peso|pesos|₱|\b\d{3,6}\b|kita|sahod|sweldo|income|salary|budget|gastos|bayad|expense)", re.I)
HOUSEHOLD_RE = re.compile(r"(pamilya|family|anak|children|asawa|spouse|kasama|members|katao|dependents|magulang|parents|bahay|house|room|rent|upa)", re.I)
MEDICAL_RE = re.compile(r"(mata|eye|cataract|katarata|glaucoma|surgery|opera|operasyon|gamot|medicine|doctor|doktor|ospital|hospital|checkup|malabo|blurry|vision|sakit|pain|philhealth)", re.I)
EMPLOYMENT_RE = re.compile(r"(trabaho|work|job|employed|unemployed|vendor|driver|laborer|tindera|magsasaka|wala|retire|senior|student|negosyo|business|raket|sideline)", re.I)
LOCATION_RE = re.compile(r"(barangay|brgy|city|lungsod|manila|quezon|caloocan|pasay|cavite|bulacan|laguna|rizal|province|probinsya|address|tira|nakatira|street|st\.)", re.I)
EVASIVE_SET = {"wala", "ewan", "hindi alam", "di ko alam", "ok", "okay", "n/a", "none", "idk", "secret", "ayoko"}


def normalize_text(text: str) -> str:
    return " ".join(str(text or "").strip().lower().split())


def tokenize(text: str):
    return re.findall(r"[a-zA-Z0-9\u00C0-\u024F]+", str(text or "").lower())


def extract_structured_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract leakage-safe structured interview indicators from question and response."""
    rows = []
    for _, row in df.iterrows():
        q = str(row.get("question", "") or "").strip()
        r = str(row.get("response", "") or "").strip()
        q_toks = tokenize(q)
        r_toks = tokenize(r)
        q_set, r_set = set(q_toks), set(r_toks)
        union = q_set | r_set
        inter = q_set & r_set

        r_words = len(r_toks)
        q_words = max(len(q_toks), 1)
        r_chars = len(r)
        avg_word_len = float(np.mean([len(w) for w in r_toks])) if r_toks else 0.0
        sent_count = max(1, len([s for s in re.split(r"[.!?]+", r) if s.strip()])) if r else 0

        r_norm = normalize_text(r)
        has_num = int(bool(re.search(r"\d+", r)))
        has_curr = int(bool(CURRENCY_RE.search(r)))
        has_hh = int(bool(HOUSEHOLD_RE.search(r)))
        has_med = int(bool(MEDICAL_RE.search(r)))
        has_emp = int(bool(EMPLOYMENT_RE.search(r)))
        has_loc = int(bool(LOCATION_RE.search(r)))

        # Question domain alignment indicators
        q_curr = int(bool(CURRENCY_RE.search(q)))
        q_hh = int(bool(HOUSEHOLD_RE.search(q)))
        q_med = int(bool(MEDICAL_RE.search(q)))
        q_emp = int(bool(EMPLOYMENT_RE.search(q)))
        q_loc = int(bool(LOCATION_RE.search(q)))

        domain_match = int(
            (q_curr and has_curr)
            or (q_hh and has_hh)
            or (q_med and has_med)
            or (q_emp and has_emp)
            or (q_loc and has_loc)
        )
        domain_any_resp = int(has_curr or has_hh or has_med or has_emp or has_loc)

        # Do not penalize short factual answers; only flag purely evasive or empty
        is_empty = int(r_words == 0)
        is_evasive = int(r_norm in EVASIVE_SET)

        rows.append({
            "resp_word_count": float(r_words),
            "resp_char_count": float(r_chars),
            "resp_avg_word_len": avg_word_len,
            "resp_sentence_count": float(sent_count),
            "q_word_count": float(q_words),
            "length_ratio": float(r_words / q_words),
            "lexical_jaccard": float(len(inter) / len(union)) if union else 0.0,
            "lexical_overlap_q": float(len(inter) / len(q_set)) if q_set else 0.0,
            "has_number": float(has_num),
            "has_currency_cue": float(has_curr),
            "has_household_cue": float(has_hh),
            "has_medical_cue": float(has_med),
            "has_employment_cue": float(has_emp),
            "has_location_cue": float(has_loc),
            "domain_alignment": float(domain_match),
            "domain_any_resp": float(domain_any_resp),
            "is_empty": float(is_empty),
            "is_evasive": float(is_evasive),
        })
    return pd.DataFrame(rows)


def compute_tfidf_sim(train_df, val_df, test_df):
    """Fit char_wb TF-IDF vectorizer strictly on training text, then compute Q-R cosine similarity."""
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=3000)
    corpus = pd.concat([train_df["question"], train_df["response"]]).fillna("").astype(str)
    vec.fit(corpus)

    def _sim(df):
        q_mat = vec.transform(df["question"].fillna("").astype(str))
        r_mat = vec.transform(df["response"].fillna("").astype(str))
        # Row-wise cosine similarity (TF-IDF rows are L2-normalized)
        return np.asarray(q_mat.multiply(r_mat).sum(axis=1)).ravel()

    return vec, _sim(train_df), _sim(val_df), _sim(test_df)


def compute_sbert_embeddings(model: SentenceTransformer, df: pd.DataFrame):
    q_texts = df["question"].fillna("").astype(str).tolist()
    r_texts = df["response"].fillna("").astype(str).tolist()
    t0 = time.perf_counter()
    q_emb = model.encode(q_texts, normalize_embeddings=True, show_progress_bar=False)
    r_emb = model.encode(r_texts, normalize_embeddings=True, show_progress_bar=False)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return np.asarray(q_emb, dtype=np.float32), np.asarray(r_emb, dtype=np.float32), elapsed_ms


def build_sbert_summary_features(q_emb: np.ndarray, r_emb: np.ndarray) -> pd.DataFrame:
    cos_sim = np.sum(q_emb * r_emb, axis=1)
    diff = q_emb - r_emb
    abs_diff = np.abs(diff)
    hadamard = q_emb * r_emb
    l2_dist = np.linalg.norm(diff, axis=1)
    l1_dist = np.sum(abs_diff, axis=1)
    return pd.DataFrame({
        "sbert_cosine_sim": cos_sim,
        "sbert_l2_distance": l2_dist,
        "sbert_l1_distance": l1_dist,
        "sbert_abs_diff_mean": np.mean(abs_diff, axis=1),
        "sbert_abs_diff_std": np.std(abs_diff, axis=1),
        "sbert_abs_diff_max": np.max(abs_diff, axis=1),
        "sbert_hadamard_mean": np.mean(hadamard, axis=1),
        "sbert_hadamard_std": np.std(hadamard, axis=1),
        "sbert_hadamard_max": np.max(hadamard, axis=1),
    })


def expected_calibration_error(y_true, y_prob, n_bins=10):
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        if np.any(mask):
            acc = np.mean(y_true[mask])
            conf = np.mean(y_prob[mask])
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return float(ece)


def compute_all_metrics(y_true, y_pred, y_prob):
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    return {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": specificity,
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else None,
        "pr_auc": float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else None,
        "brier_score": float(brier_score_loss(y_true, np.clip(y_prob, 0.0, 1.0))),
        "ece": expected_calibration_error(y_true, np.clip(y_prob, 0.0, 1.0)),
        "confusion_matrix": cm.tolist(),
        "classification_report": classification_report(
            y_true, y_pred, target_names=["IRRELEVANT", "RELEVANT"], output_dict=True, zero_division=0
        ),
    }


def optimize_rf(X_train, y_train, groups):
    """Bounded RandomizedSearchCV with StratifiedGroupKFold (n_splits=5) on CPU."""
    param_dist = {
        "n_estimators": [100, 200, 300, 500],
        "max_depth": [5, 10, 15, 20, None],
        "min_samples_split": [2, 5, 10],
        "min_samples_leaf": [1, 2, 4, 8],
        "max_features": ["sqrt", "log2", 0.3, 0.5],
        "class_weight": [None, "balanced", "balanced_subsample"],
        "bootstrap": [True],
    }
    cv = StratifiedGroupKFold(n_splits=5)
    base_rf = RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1)
    search = RandomizedSearchCV(
        estimator=base_rf,
        param_distributions=param_dist,
        n_iter=36,
        scoring={"macro_f1": "f1_macro", "balanced_acc": "balanced_accuracy"},
        refit="macro_f1",
        cv=cv,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        return_train_score=True,
    )
    t0 = time.perf_counter()
    search.fit(X_train, y_train, groups=groups)
    train_sec = time.perf_counter() - t0

    best_idx = search.best_index_
    cv_summary = {
        "best_params": search.best_params_,
        "cv_macro_f1_mean": float(search.cv_results_["mean_test_macro_f1"][best_idx]),
        "cv_macro_f1_std": float(search.cv_results_["std_test_macro_f1"][best_idx]),
        "cv_balanced_acc_mean": float(search.cv_results_["mean_test_balanced_acc"][best_idx]),
        "cv_balanced_acc_std": float(search.cv_results_["std_test_balanced_acc"][best_idx]),
        "cv_train_macro_f1_mean": float(search.cv_results_["mean_train_macro_f1"][best_idx]),
        "overfit_gap_macro_f1": float(
            search.cv_results_["mean_train_macro_f1"][best_idx]
            - search.cv_results_["mean_test_macro_f1"][best_idx]
        ),
        "training_duration_sec": round(train_sec, 3),
    }
    return search.best_estimator_, cv_summary


def select_threshold_on_val(y_val, y_prob_val):
    best_t, best_score = 0.50, -1.0
    for t in np.arange(0.30, 0.71, 0.01):
        preds = (y_prob_val >= t).astype(int)
        score = 0.5 * f1_score(y_val, preds, average="macro") + 0.5 * balanced_accuracy_score(y_val, preds)
        if score > best_score:
            best_score = score
            best_t = float(round(t, 2))
    return best_t


def plot_confusion_matrices(results_dict, out_path):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    titles = [
        ("Model A: SBERT Baseline", "model_a_sbert_baseline"),
        ("Model B: Structured RF", "model_b_rf_structured"),
        ("Model C: SBERT + RF (Proposed)", "model_c_sbert_rf"),
    ]
    for ax, (title, key) in zip(axes, titles):
        cm = np.array(results_dict[key]["locked_test"]["confusion_matrix"])
        acc = results_dict[key]["locked_test"]["accuracy"] * 100
        mf1 = results_dict[key]["locked_test"]["macro_f1"] * 100
        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Greens",
            cbar=False,
            xticklabels=["IRRELEVANT", "RELEVANT"],
            yticklabels=["IRRELEVANT", "RELEVANT"],
            ax=ax,
            annot_kws={"size": 12, "weight": "bold"},
        )
        ax.set_title(f"{title}\nAcc: {acc:.2f}% | Macro F1: {mf1:.2f}%")
        ax.set_xlabel("Predicted Label")
        ax.set_ylabel("True Label")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_roc_pr_curves(y_test, probs_dict, out_path):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    colors = {
        "Model A: SBERT Baseline": "#64748B",
        "Model B: Structured RF": "#D97706",
        "Model C: SBERT + RF (Proposed)": "#0B6B3A",
    }
    for label, probs in probs_dict.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc = roc_auc_score(y_test, probs)
        ax1.plot(fpr, tpr, label=f"{label} (AUC={auc:.3f})", lw=2.2, color=colors[label])

        prec, rec, _ = precision_recall_curve(y_test, probs)
        ap = average_precision_score(y_test, probs)
        ax2.plot(rec, prec, label=f"{label} (PR-AUC={ap:.3f})", lw=2.2, color=colors[label])

    ax1.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.5)
    ax1.set_title("ROC Curve — Locked Evaluation (n=108)")
    ax1.set_xlabel("False Positive Rate")
    ax1.set_ylabel("True Positive Rate")
    ax1.legend(loc="lower right", fontsize=8.5)
    ax1.grid(alpha=0.25)

    ax2.set_title("Precision-Recall Curve — Locked Evaluation (n=108)")
    ax2.set_xlabel("Recall")
    ax2.set_ylabel("Precision")
    ax2.legend(loc="lower left", fontsize=8.5)
    ax2.grid(alpha=0.25)

    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_calibration(y_test, probs_dict, out_path):
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    ax.plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfectly Calibrated")
    colors = {
        "Model A: SBERT Baseline": "#64748B",
        "Model B: Structured RF": "#D97706",
        "Model C: SBERT + RF (Proposed)": "#0B6B3A",
    }
    for label, probs in probs_dict.items():
        p_clip = np.clip(probs, 0.0, 1.0)
        frac_pos, mean_pred = calibration_curve(y_test, p_clip, n_bins=8, strategy="uniform")
        brier = brier_score_loss(y_test, p_clip)
        ece = expected_calibration_error(y_test, p_clip)
        ax.plot(
            mean_pred,
            frac_pos,
            marker="o",
            lw=2,
            color=colors[label],
            label=f"{label} (Brier={brier:.3f}, ECE={ece:.3f})",
        )
    ax.set_title("Calibration & Reliability Diagram (Locked n=108)")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend(loc="lower right", fontsize=8.2)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_language_breakdown(lang_metrics, out_path):
    langs = ["English", "Filipino", "Taglish"]
    models = [
        ("Model A: SBERT", "model_a_sbert_baseline", "#64748B"),
        ("Model B: Structured RF", "model_b_rf_structured", "#D97706"),
        ("Model C: SBERT + RF", "model_c_sbert_rf", "#0B6B3A"),
    ]
    x = np.arange(len(langs))
    width = 0.25
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    for i, (m_label, m_key, color) in enumerate(models):
        vals = [lang_metrics[m_key][l]["macro_f1"] * 100 for l in langs]
        bars = ax.bar(x + (i - 1) * width, vals, width, label=m_label, color=color, edgecolor="white")
        for b in bars:
            h = b.get_height()
            ax.annotate(f"{h:.1f}%", (b.get_x() + b.get_width() / 2, h + 1.0), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(langs)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Macro F1-Score (%)")
    ax.set_title("Per-Language Macro F1-Score — Locked Evaluation (n=36 per language)")
    ax.legend(loc="lower right", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_feature_importance(perm_df, out_path):
    top = perm_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    colors = ["#0B6B3A" if "sbert" in f else "#2563EB" for f in top["feature"]]
    ax.barh(top["feature"], top["importance_mean"], xerr=top["importance_std"], color=colors, alpha=0.9)
    ax.set_title("Top 15 Features — Permutation Importance (Validation Set, Macro F1)")
    ax.set_xlabel("Mean Decrease in Macro F1")
    ax.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_shap_summary(rf_model, X_eval, feature_names, out_path):
    explainer = shap.TreeExplainer(rf_model)
    shap_vals = explainer.shap_values(X_eval)
    if isinstance(shap_vals, list):
        sv = shap_vals[1]
    elif shap_vals.ndim == 3:
        sv = shap_vals[:, :, 1]
    else:
        sv = shap_vals
    plt.figure(figsize=(8.5, 5.5))
    shap.summary_plot(sv, X_eval, feature_names=feature_names, max_display=15, show=False)
    plt.title("SHAP Summary — Proposed SBERT + Random Forest (Class: RELEVANT)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()
    mean_abs = np.mean(np.abs(sv), axis=0)
    return pd.DataFrame({"feature": feature_names, "mean_abs_shap": mean_abs}).sort_values("mean_abs_shap", ascending=False)


def main():
    print("Loading datasets...")
    train_df = pd.read_csv(DATA_DIR / "train_v3_balanced.csv")
    val_df = pd.read_csv(DATA_DIR / "val_v3_balanced_48.csv")
    test_df = pd.read_csv(DATA_DIR / "locked_eval_balanced_108.csv")

    y_train = train_df["y"].astype(int).values
    y_val = val_df["y"].astype(int).values
    y_test = test_df["y"].astype(int).values
    train_groups = train_df["response"].map(normalize_text).values

    print(f"Train: {len(train_df)}, Val: {len(val_df)}, Locked Test: {len(test_df)}")
    print(f"Loading SBERT checkpoint from {SBERT_CKPT} ...")
    sbert = SentenceTransformer(str(SBERT_CKPT), device="cpu")

    # 1. Extract SBERT embeddings (CPU, consistent with production)
    q_tr, r_tr, _ = compute_sbert_embeddings(sbert, train_df)
    q_va, r_va, _ = compute_sbert_embeddings(sbert, val_df)
    q_te, r_te, sbert_te_ms = compute_sbert_embeddings(sbert, test_df)

    sbert_feat_tr = build_sbert_summary_features(q_tr, r_tr)
    sbert_feat_va = build_sbert_summary_features(q_va, r_va)
    sbert_feat_te = build_sbert_summary_features(q_te, r_te)

    # Compact interaction PCA (fit strictly on train)
    inter_tr = np.hstack([q_tr * r_tr, np.abs(q_tr - r_tr)])
    inter_va = np.hstack([q_va * r_va, np.abs(q_va - r_va)])
    inter_te = np.hstack([q_te * r_te, np.abs(q_te - r_te)])
    pca = PCA(n_components=12, random_state=RANDOM_STATE)
    pca_tr = pd.DataFrame(pca.fit_transform(inter_tr), columns=[f"sbert_pca_{i+1}" for i in range(12)])
    pca_va = pd.DataFrame(pca.transform(inter_va), columns=[f"sbert_pca_{i+1}" for i in range(12)])
    pca_te = pd.DataFrame(pca.transform(inter_te), columns=[f"sbert_pca_{i+1}" for i in range(12)])

    # 2. Extract structured features + char TF-IDF similarity (fit strictly on train)
    struct_tr = extract_structured_features(train_df)
    struct_va = extract_structured_features(val_df)
    struct_te = extract_structured_features(test_df)

    tfidf_vec, tfidf_tr, tfidf_va, tfidf_te = compute_tfidf_sim(train_df, val_df, test_df)
    struct_tr["char_tfidf_sim"] = tfidf_tr
    struct_va["char_tfidf_sim"] = tfidf_va
    struct_te["char_tfidf_sim"] = tfidf_te

    # Feature matrices
    X_struct_tr, X_struct_va, X_struct_te = struct_tr.copy(), struct_va.copy(), struct_te.copy()
    X_sbert_only_tr = pd.concat([sbert_feat_tr, pca_tr], axis=1)
    X_sbert_only_va = pd.concat([sbert_feat_va, pca_va], axis=1)
    X_sbert_only_te = pd.concat([sbert_feat_te, pca_te], axis=1)

    X_hybrid_tr = pd.concat([sbert_feat_tr, pca_tr, struct_tr], axis=1)
    X_hybrid_va = pd.concat([sbert_feat_va, pca_va, struct_va], axis=1)
    X_hybrid_te = pd.concat([sbert_feat_te, pca_te, struct_te], axis=1)

    # =========================================================================
    # MODEL A — SBERT Semantic Baseline (threshold = 0.37)
    # =========================================================================
    print("\nEvaluating Model A (SBERT Semantic Baseline)...")
    prob_a_va = np.clip((sbert_feat_va["sbert_cosine_sim"].values + 1.0) / 2.0, 0.0, 1.0)
    pred_a_va = (sbert_feat_va["sbert_cosine_sim"].values >= SBERT_BASELINE_THRESHOLD).astype(int)

    prob_a_te = np.clip((sbert_feat_te["sbert_cosine_sim"].values + 1.0) / 2.0, 0.0, 1.0)
    pred_a_te = (sbert_feat_te["sbert_cosine_sim"].values >= SBERT_BASELINE_THRESHOLD).astype(int)

    metrics_a_va = compute_all_metrics(y_val, pred_a_va, prob_a_va)
    metrics_a_te = compute_all_metrics(y_test, pred_a_te, prob_a_te)

    # =========================================================================
    # MODEL B — Random Forest Baseline (Structured / Non-Transformer Features)
    # =========================================================================
    print("Training Model B (Structured-Only Random Forest)...")
    rf_b, cv_b = optimize_rf(X_struct_tr, y_train, train_groups)
    prob_b_va = rf_b.predict_proba(X_struct_va)[:, 1]
    thr_b = select_threshold_on_val(y_val, prob_b_va)
    pred_b_va = (prob_b_va >= thr_b).astype(int)

    t0 = time.perf_counter()
    prob_b_te = rf_b.predict_proba(X_struct_te)[:, 1]
    rf_b_te_ms = (time.perf_counter() - t0) * 1000.0
    pred_b_te = (prob_b_te >= thr_b).astype(int)

    metrics_b_va = compute_all_metrics(y_val, pred_b_va, prob_b_va)
    metrics_b_te = compute_all_metrics(y_test, pred_b_te, prob_b_te)

    # =========================================================================
    # ABLATION — SBERT-Only Random Forest (No Structured Features)
    # =========================================================================
    print("Training Ablation Model (SBERT-Only Random Forest)...")
    rf_sbert_only, cv_sbert_only = optimize_rf(X_sbert_only_tr, y_train, train_groups)
    prob_so_va = rf_sbert_only.predict_proba(X_sbert_only_va)[:, 1]
    thr_so = select_threshold_on_val(y_val, prob_so_va)
    prob_so_te = rf_sbert_only.predict_proba(X_sbert_only_te)[:, 1]
    pred_so_te = (prob_so_te >= thr_so).astype(int)
    metrics_so_te = compute_all_metrics(y_test, pred_so_te, prob_so_te)

    # =========================================================================
    # MODEL C — Proposed SBERT + Random Forest (Hybrid)
    # =========================================================================
    print("Training Model C (Proposed SBERT + Random Forest)...")
    rf_c, cv_c = optimize_rf(X_hybrid_tr, y_train, train_groups)
    prob_c_va_raw = rf_c.predict_proba(X_hybrid_va)[:, 1]

    # Check if sigmoid calibration on CV improves validation Brier score
    cv_splits = list(StratifiedGroupKFold(n_splits=5).split(X_hybrid_tr, y_train, train_groups))
    cal_rf_c = CalibratedClassifierCV(rf_c, method="sigmoid", cv=cv_splits)
    cal_rf_c.fit(X_hybrid_tr, y_train)
    prob_c_va_cal = cal_rf_c.predict_proba(X_hybrid_va)[:, 1]

    brier_raw_va = brier_score_loss(y_val, prob_c_va_raw)
    brier_cal_va = brier_score_loss(y_val, prob_c_va_cal)
    use_calibrated = bool(brier_cal_va < brier_raw_va)
    active_c = cal_rf_c if use_calibrated else rf_c
    prob_c_va = prob_c_va_cal if use_calibrated else prob_c_va_raw

    thr_c = select_threshold_on_val(y_val, prob_c_va)
    pred_c_va = (prob_c_va >= thr_c).astype(int)

    t0 = time.perf_counter()
    prob_c_te = active_c.predict_proba(X_hybrid_te)[:, 1]
    rf_c_te_ms = (time.perf_counter() - t0) * 1000.0
    pred_c_te = (prob_c_te >= thr_c).astype(int)

    metrics_c_va = compute_all_metrics(y_val, pred_c_va, prob_c_va)
    metrics_c_te = compute_all_metrics(y_test, pred_c_te, prob_c_te)

    # Per-language breakdown on locked test (n=36 per language)
    lang_metrics = {"model_a_sbert_baseline": {}, "model_b_rf_structured": {}, "model_c_sbert_rf": {}}
    for lang in ["English", "Filipino", "Taglish"]:
        mask = (test_df["language"] == lang).values
        lang_metrics["model_a_sbert_baseline"][lang] = compute_all_metrics(y_test[mask], pred_a_te[mask], prob_a_te[mask])
        lang_metrics["model_b_rf_structured"][lang] = compute_all_metrics(y_test[mask], pred_b_te[mask], prob_b_te[mask])
        lang_metrics["model_c_sbert_rf"][lang] = compute_all_metrics(y_test[mask], pred_c_te[mask], prob_c_te[mask])

    # =========================================================================
    # EXPLAINABILITY (Permutation Importance on Val + SHAP on Locked Test)
    # =========================================================================
    print("Computing Permutation Importance & SHAP...")
    perm = permutation_importance(
        rf_c, X_hybrid_va, y_val, scoring="f1_macro", n_repeats=20, random_state=RANDOM_STATE, n_jobs=-1
    )
    perm_df = pd.DataFrame({
        "feature": list(X_hybrid_tr.columns),
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False)
    perm_df.to_csv(REPORT_DIR / "permutation_feature_importance.csv", index=False)

    shap_df = plot_shap_summary(rf_c, X_hybrid_te, list(X_hybrid_tr.columns), FIG_DIR / "fig05_shap_summary.png")
    shap_df.to_csv(REPORT_DIR / "shap_feature_importance.csv", index=False)

    # =========================================================================
    # SERIALIZE MODEL C CHECKPOINT FOR PRODUCTION BACKEND
    # =========================================================================
    bundle = {
        "model_version": "sbert_rf_v1.0.0",
        "sbert_checkpoint_rel": "experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model",
        "classifier": active_c,
        "base_rf": rf_c,
        "use_calibrated": use_calibrated,
        "threshold": thr_c,
        "pca": pca,
        "tfidf_vectorizer": tfidf_vec,
        "feature_names": list(X_hybrid_tr.columns),
        "target_name": "response_relevance",
        "classes": ["IRRELEVANT", "RELEVANT"],
    }
    ckpt_path = RF_CKPT_DIR / "sbert_rf_classifier.joblib"
    joblib.dump(bundle, ckpt_path, compress=3)
    model_size_kb = round(ckpt_path.stat().st_size / 1024.0, 2)

    # Save feature schema & config
    with open(RF_CKPT_DIR / "feature_schema.json", "w", encoding="utf-8") as f:
        json.dump({
            "model_version": "sbert_rf_v1.0.0",
            "feature_count": len(X_hybrid_tr.columns),
            "feature_names": list(X_hybrid_tr.columns),
            "threshold": thr_c,
            "use_calibrated": use_calibrated,
            "sbert_checkpoint": "experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model",
            "model_size_kb": model_size_kb,
        }, f, indent=2)

    # =========================================================================
    # SAVE RAW PREDICTIONS CSV & METRICS JSON
    # =========================================================================
    raw_preds = test_df.copy()
    raw_preds["sbert_cosine_sim"] = np.round(sbert_feat_te["sbert_cosine_sim"].values, 6)
    raw_preds["model_a_pred"] = pred_a_te
    raw_preds["model_a_prob"] = np.round(prob_a_te, 6)
    raw_preds["model_b_pred"] = pred_b_te
    raw_preds["model_b_prob"] = np.round(prob_b_te, 6)
    raw_preds["model_c_pred"] = pred_c_te
    raw_preds["model_c_prob"] = np.round(prob_c_te, 6)
    raw_preds.to_csv(REPORT_DIR / "locked_eval_108_model_comparison_predictions.csv", index=False)

    full_results = {
        "metadata": {
            "target": "response_relevance (RELEVANT=1, IRRELEVANT=0)",
            "synthetic_disclosure": (
                "Professionally validated synthetic interview dataset; not equivalent to authentic historical patient interviews."
            ),
            "sbert_checkpoint": "experiments/checkpoints/pipeline_2/sbert_multilingual_minilm_v3/best_model",
            "rf_checkpoint": "experiments/checkpoints/pipeline_2/sbert_rf_v1/sbert_rf_classifier.joblib",
            "rf_model_size_kb": model_size_kb,
            "train_n": int(len(train_df)),
            "val_n": int(len(val_df)),
            "locked_test_n": int(len(test_df)),
            "sbert_avg_latency_ms_per_pair": round(sbert_te_ms / len(test_df), 2),
            "rf_avg_latency_ms_per_pair": round(rf_c_te_ms / len(test_df), 3),
            "total_hybrid_latency_ms_per_pair": round((sbert_te_ms + rf_c_te_ms) / len(test_df), 2),
        },
        "model_a_sbert_baseline": {
            "threshold": SBERT_BASELINE_THRESHOLD,
            "val": metrics_a_va,
            "locked_test": metrics_a_te,
        },
        "model_b_rf_structured": {
            "threshold": thr_b,
            "cv": cv_b,
            "val": metrics_b_va,
            "locked_test": metrics_b_te,
        },
        "ablation_sbert_only_rf": {
            "threshold": thr_so,
            "cv": cv_sbert_only,
            "locked_test": metrics_so_te,
        },
        "model_c_sbert_rf": {
            "threshold": thr_c,
            "use_calibrated": use_calibrated,
            "val_brier_raw": float(brier_raw_va),
            "val_brier_calibrated": float(brier_cal_va),
            "cv": cv_c,
            "val": metrics_c_va,
            "locked_test": metrics_c_te,
        },
        "per_language_locked_test": lang_metrics,
        "top_10_permutation_features": perm_df.head(10).to_dict(orient="records"),
        "top_10_shap_features": shap_df.head(10).to_dict(orient="records"),
    }

    with open(REPORT_DIR / "sbert_rf_evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(full_results, f, indent=2)

    # =========================================================================
    # GENERATE 300-DPI PUBLICATION FIGURES
    # =========================================================================
    print("Generating 300-DPI figures...")
    probs_map = {
        "Model A: SBERT Baseline": prob_a_te,
        "Model B: Structured RF": prob_b_te,
        "Model C: SBERT + RF (Proposed)": prob_c_te,
    }
    plot_confusion_matrices(full_results, FIG_DIR / "fig01_confusion_matrices.png")
    plot_roc_pr_curves(y_test, probs_map, FIG_DIR / "fig02_roc_pr_curves.png")
    plot_calibration(y_test, probs_map, FIG_DIR / "fig03_calibration_reliability.png")
    plot_language_breakdown(lang_metrics, FIG_DIR / "fig04_language_macro_f1.png")
    plot_feature_importance(perm_df, FIG_DIR / "fig06_permutation_importance.png")

    print("\n=== LOCKED EVALUATION SUMMARY (n=108) ===")
    for name, m in [
        ("Model A (SBERT Baseline)", metrics_a_te),
        ("Model B (Structured RF)", metrics_b_te),
        ("Ablation (SBERT-Only RF)", metrics_so_te),
        ("Model C (SBERT + RF Proposed)", metrics_c_te),
    ]:
        print(
            f"{name:32s} | Acc={m['accuracy']*100:6.2f}% | BalAcc={m['balanced_accuracy']*100:6.2f}% | "
            f"MacroF1={m['macro_f1']*100:6.2f}% | ROC-AUC={m['roc_auc']*100:6.2f}% | "
            f"Brier={m['brier_score']:.4f} | ECE={m['ece']:.4f}"
        )
    print(f"\nModel C CV Macro F1: {cv_c['cv_macro_f1_mean']*100:.2f}% +/- {cv_c['cv_macro_f1_std']*100:.2f}% (Overfit gap: {cv_c['overfit_gap_macro_f1']*100:.2f}%)")
    print(f"Saved checkpoint: {ckpt_path} ({model_size_kb} KB)")
    print(f"Saved metrics & figures to: {REPORT_DIR}")


if __name__ == "__main__":
    main()
