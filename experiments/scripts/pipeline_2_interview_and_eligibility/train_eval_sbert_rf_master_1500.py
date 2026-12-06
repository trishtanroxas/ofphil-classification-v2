"""
OFPHIL — Final SBERT Fine-Tuning & Interview Random Forest Training
Master Dataset: data/raw/tabular/samples/interview-qna-dataset.csv (1,500 records, 150 groups)
- Deterministic missing-response gate for 112 blank responses
- Controlled SBERT fine-tuning (1,388 non-blank pairs, RTX 3050 4 GB safe)
- Group-aware 5-fold OOF SBERT scalar semantic features for Random Forest
- 3-way comparison: SBERT Baseline vs Linguistic RF vs SBERT-Enhanced RF
- 16x 300-DPI figures + complete manuscript package ZIP
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import zipfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sentence_transformers import InputExample, SentenceTransformer, losses
from sklearn.ensemble import RandomForestClassifier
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
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "data/raw/tabular/samples/interview-qna-dataset.csv"
SBERT_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_master_1500"
RF_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_master_1500"
OUT_DIR = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_master_1500"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = OUT_DIR / "OFPHIL_SBERT_RANDOM_FOREST_FINAL_PACKAGE.zip"

for d in [SBERT_CKPT, RF_CKPT, OUT_DIR, FIG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
torch.manual_seed(SEED)
np.random.seed(SEED)

def compute_ece(y_true, y_prob, n_bins=10):
    yt, yp = np.asarray(y_true, dtype=int), np.asarray(y_prob, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(yt)
    for i in range(n_bins):
        m = (yp >= bins[i]) & (yp < bins[i+1] if i < n_bins - 1 else yp <= bins[i+1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, n)) * abs(float(yt[m].mean()) - float(yp[m].mean()))
    return round(float(ece), 5)

def calc_metrics(y_true, y_score, thr: float = 0.5, is_prob: bool = True) -> dict:
    yt = np.asarray(y_true, dtype=int)
    ys = np.asarray(y_score, dtype=float)
    pred = (ys >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt, pred, labels=[0, 1]).ravel()
    spec = tn / max(1, tn + fp)
    out = {
        "n": int(len(yt)),
        "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, pred)), 4),
        "specificity": round(float(spec), 4),
        "roc_auc": round(float(roc_auc_score(yt, ys)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "pr_auc": round(float(average_precision_score(yt, ys)) if len(np.unique(yt)) > 1 else 0.0, 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
    if is_prob:
        yp = np.clip(ys, 0.0, 1.0)
        out["brier_score"] = round(float(brier_score_loss(yt, yp)), 5)
        out["ece"] = compute_ece(yt, yp)
    return out

def best_val_threshold(y_true, y_score) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.10, 0.90, 81):
        f1 = f1_score(y_true, (y_score >= t).astype(int), average="macro", zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t

def tokenize(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(s).lower()))

def extract_linguistic_features(df_sub: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df_sub.iterrows():
        q = str(r["question"])
        ans = str(r["encoded_response"])
        qt = tokenize(q)
        at = tokenize(ans)
        inter = len(qt & at)
        union = max(1, len(qt | at))
        rows.append({
            "word_overlap_jaccard": inter / union,
            "question_keyword_coverage": inter / max(1, len(qt)),
            "response_char_len": len(ans),
            "response_word_count": len(ans.split()),
            "has_numeric": int(bool(re.search(r"\d", ans))),
            "is_post_interview": int(str(r["interview_phase"]).upper() == "POST"),
        })
    return pd.DataFrame(rows, index=df_sub.index)

def encode_pair_scalars(model: SentenceTransformer, df_sub: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    qs = df_sub["question"].astype(str).tolist()
    rs = df_sub["encoded_response"].astype(str).tolist()
    t0 = time.perf_counter()
    eq = model.encode(qs, batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    er = model.encode(rs, batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    ms_per_pair = (time.perf_counter() - t0) * 1000.0 / max(1, len(df_sub))
    cos = np.sum(eq * er, axis=1)
    l2 = np.linalg.norm(eq - er, axis=1)
    l1_mean = np.mean(np.abs(eq - er), axis=1)
    had_mean = np.mean(eq * er, axis=1)
    return pd.DataFrame({
        "sbert_cosine": cos,
        "sbert_l2_dist": l2,
        "sbert_l1_mean": l1_mean,
        "sbert_hadamard_mean": had_mean,
    }, index=df_sub.index), ms_per_pair

def finetune_sbert(tr_df: pd.DataFrame, va_df: pd.DataFrame, epochs: int = 6, patience: int = 2, save_dir: Path | None = None):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = 128

    qs_tr = tr_df["question"].astype(str).tolist()
    rs_tr = tr_df["encoded_response"].astype(str).tolist()
    ys_tr = tr_df["response_relevance_score"].astype(np.float32).values
    n_tr = len(qs_tr)
    batch_size = 16

    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5, weight_decay=0.05)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    rng = np.random.default_rng(SEED)

    history = []
    best_macro_f1 = -1.0
    best_epoch = 0
    best_thr = 0.5
    no_imp = 0

    for ep in range(1, epochs + 1):
        t_ep = time.perf_counter()
        model.train()
        perm = rng.permutation(n_tr)
        for i in range(0, n_tr, batch_size):
            idx = perm[i : i + batch_size]
            bq = [qs_tr[j] for j in idx]
            br = [rs_tr[j] for j in idx]
            by = torch.tensor(ys_tr[idx], dtype=torch.float32, device=device)

            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize(bq).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize(br).items()}
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                eq = torch.nn.functional.normalize(model(fq)["sentence_embedding"], p=2, dim=1)
                er = torch.nn.functional.normalize(model(fr)["sentence_embedding"], p=2, dim=1)
                cos = (eq * er).sum(dim=1)
                loss = torch.nn.functional.mse_loss(cos, by)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()

        model.eval()
        tr_sc, _ = encode_pair_scalars(model, tr_df)
        va_sc, _ = encode_pair_scalars(model, va_df)
        y_tr = tr_df["response_relevance_score"].astype(float).values
        y_va = va_df["response_relevance_score"].astype(float).values
        tr_mse = float(np.mean((tr_sc["sbert_cosine"].values - y_tr) ** 2))
        va_mse = float(np.mean((va_sc["sbert_cosine"].values - y_va) ** 2))
        thr = best_val_threshold(y_va.astype(int), va_sc["sbert_cosine"].values)
        vm = calc_metrics(y_va.astype(int), va_sc["sbert_cosine"].values, thr, is_prob=False)
        history.append({
            "epoch": ep,
            "train_mse_loss": round(tr_mse, 5),
            "val_mse_loss": round(va_mse, 5),
            "val_macro_f1": vm["macro_f1"],
            "val_roc_auc": vm["roc_auc"],
            "val_threshold": round(thr, 4),
            "duration_s": round(time.perf_counter() - t_ep, 2),
        })
        if vm["macro_f1"] > best_macro_f1 + 1e-4:
            best_macro_f1 = vm["macro_f1"]
            best_epoch = ep
            best_thr = thr
            no_imp = 0
            if save_dir is not None:
                model.save(str(save_dir))
        else:
            no_imp += 1
            if no_imp >= patience:
                break

    if save_dir is not None and (save_dir / "config.json").exists():
        model = SentenceTransformer(str(save_dir), device=device)
    return model, history, best_epoch, best_thr

def main() -> None:
    t_start = time.perf_counter()
    df = pd.read_csv(DATA_PATH)
    assert len(df) == 1500

    # Leakage check
    tr_g = set(df[df["split"] == "train"]["patient_group_id"])
    va_g = set(df[df["split"] == "validation"]["patient_group_id"])
    te_g = set(df[df["split"] == "test"]["patient_group_id"])
    grp_overlap = len(tr_g & va_g) + len(tr_g & te_g) + len(va_g & te_g)
    assert grp_overlap == 0, f"CRITICAL LEAKAGE: grp_overlap={grp_overlap}"

    # Separate non-blank (1,388) vs blank missing responses (112)
    nb_df = df[df["encoded_response"].notna()].copy()
    tr_nb = nb_df[nb_df["split"] == "train"].copy()
    va_nb = nb_df[nb_df["split"] == "validation"].copy()
    te_nb = nb_df[nb_df["split"] == "test"].copy()

    print(f"Non-blank usable pairs: total={len(nb_df)} | train={len(tr_nb)} | val={len(va_nb)} | test={len(te_nb)}")

    # 1. Fine-tune final SBERT on non-blank train, select on non-blank val
    sbert_model, sbert_hist, best_ep, sbert_thr = finetune_sbert(tr_nb, va_nb, epochs=6, patience=2, save_dir=SBERT_CKPT)
    pd.DataFrame(sbert_hist).to_csv(OUT_DIR / "sbert_training_history.csv", index=False)

    # Evaluate SBERT on non-blank val & locked test
    va_sc, _ = encode_pair_scalars(sbert_model, va_nb)
    te_sc, sbert_ms = encode_pair_scalars(sbert_model, te_nb)
    sbert_val_m = calc_metrics(va_nb["response_relevance_score"], va_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m = calc_metrics(te_nb["response_relevance_score"], te_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m["inference_ms_per_pair"] = round(sbert_ms, 2)

    # Per-language & per-phase on locked non-blank test
    sbert_by_lang = {}
    for lang in ["English", "Filipino", "Taglish"]:
        m = te_nb["language"] == lang
        sbert_by_lang[lang] = calc_metrics(te_nb.loc[m, "response_relevance_score"], te_sc.loc[m, "sbert_cosine"], sbert_thr, is_prob=False)
    sbert_by_phase = {}
    for ph in ["PRE", "POST"]:
        m = te_nb["interview_phase"] == ph
        sbert_by_phase[ph] = calc_metrics(te_nb.loc[m, "response_relevance_score"], te_sc.loc[m, "sbert_cosine"], sbert_thr, is_prob=False)

    # Combined pipeline (missing-response gate + SBERT) on full 210-record test set
    te_full = df[df["split"] == "test"].copy()
    te_full_pred_sbert = np.zeros(len(te_full), dtype=int)
    te_full_score_sbert = np.zeros(len(te_full), dtype=float)
    nb_mask_te = te_full["encoded_response"].notna().values
    te_full_score_sbert[nb_mask_te] = te_sc["sbert_cosine"].values
    te_full_pred_sbert[nb_mask_te] = (te_sc["sbert_cosine"].values >= sbert_thr).astype(int)
    sbert_combined_test_m = calc_metrics(te_full["response_relevance_score"], te_full_score_sbert, sbert_thr, is_prob=False)

    # 2. Group-aware 5-fold OOF SBERT scalar features on tr_nb for leakage-free RF training
    print("Generating group-aware 5-fold OOF SBERT features for Random Forest...")
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_tr_sc = pd.DataFrame(index=tr_nb.index, columns=["sbert_cosine", "sbert_l2_dist", "sbert_l1_mean", "sbert_hadamard_mean"], dtype=float)
    for k, (itr, iva) in enumerate(sgkf.split(tr_nb, tr_nb["response_relevance_score"], tr_nb["patient_group_id"]), start=1):
        sub_tr = tr_nb.iloc[itr]
        sub_va = tr_nb.iloc[iva]
        fold_m, _, _, _ = finetune_sbert(sub_tr, sub_va, epochs=4, patience=2, save_dir=None)
        f_sc, _ = encode_pair_scalars(fold_m, sub_va)
        oof_tr_sc.loc[sub_va.index] = f_sc

    # Linguistic features
    ling_tr = extract_linguistic_features(tr_nb)
    ling_va = extract_linguistic_features(va_nb)
    ling_te = extract_linguistic_features(te_nb)

    X_tr_ling = ling_tr
    X_va_ling = ling_va
    X_te_ling = ling_te

    X_tr_enh = pd.concat([oof_tr_sc, ling_tr], axis=1)
    X_va_enh = pd.concat([va_sc, ling_va], axis=1)
    X_te_enh = pd.concat([te_sc, ling_te], axis=1)

    y_tr = tr_nb["response_relevance_score"].astype(int).values
    y_va = va_nb["response_relevance_score"].astype(int).values
    y_te = te_nb["response_relevance_score"].astype(int).values

    # Train Linguistic-Only RF & SBERT-Enhanced RF
    rf_ling = RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=4, class_weight="balanced", random_state=SEED)
    rf_ling.fit(X_tr_ling, y_tr)
    p_va_ling = rf_ling.predict_proba(X_va_ling)[:, 1]
    thr_ling = best_val_threshold(y_va, p_va_ling)
    rf_ling_val_m = calc_metrics(y_va, p_va_ling, thr_ling, is_prob=True)
    rf_ling_test_m = calc_metrics(y_te, rf_ling.predict_proba(X_te_ling)[:, 1], thr_ling, is_prob=True)

    rf_enh = RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=4, class_weight="balanced", random_state=SEED)
    rf_enh.fit(X_tr_enh, y_tr)
    p_tr_enh = rf_enh.predict_proba(X_tr_enh)[:, 1]
    p_va_enh = rf_enh.predict_proba(X_va_enh)[:, 1]
    t0_rf = time.perf_counter()
    p_te_enh = rf_enh.predict_proba(X_te_enh)[:, 1]
    rf_ms = (time.perf_counter() - t0_rf) * 1000.0 / max(1, len(X_te_enh))
    thr_enh = best_val_threshold(y_va, p_va_enh)

    rf_enh_tr_m = calc_metrics(y_tr, p_tr_enh, thr_enh, is_prob=True)
    rf_enh_val_m = calc_metrics(y_va, p_va_enh, thr_enh, is_prob=True)
    rf_enh_test_m = calc_metrics(y_te, p_te_enh, thr_enh, is_prob=True)
    rf_enh_test_m["inference_ms_per_pair"] = round(rf_ms, 3)

    # Combined 210-record test for SBERT-Enhanced RF + missing-response gate
    te_full_prob_rf = np.zeros(len(te_full), dtype=float)
    te_full_prob_rf[nb_mask_te] = p_te_enh
    rf_combined_test_m = calc_metrics(te_full["response_relevance_score"], te_full_prob_rf, thr_enh, is_prob=True)

    # Save RF checkpoint & feature importance
    joblib.dump({"rf_model": rf_enh, "feature_names": list(X_tr_enh.columns), "threshold": thr_enh}, RF_CKPT / "interview_rf_master_1500.joblib")
    rf_imp = pd.DataFrame({"feature": list(X_tr_enh.columns), "importance": rf_enh.feature_importances_}).sort_values("importance", ascending=False)
    rf_imp.to_csv(OUT_DIR / "rf_feature_importance.csv", index=False)

    # Save raw test predictions
    pred_df = te_nb[["case_id", "patient_group_id", "interview_phase", "language", "question_category", "response_relevance_score"]].copy()
    pred_df["sbert_cosine"] = te_sc["sbert_cosine"].values
    pred_df["sbert_pred"] = (te_sc["sbert_cosine"].values >= sbert_thr).astype(int)
    pred_df["rf_enh_prob"] = p_te_enh
    pred_df["rf_enh_pred"] = (p_te_enh >= thr_enh).astype(int)
    pred_df.to_csv(OUT_DIR / "test_predictions_nonblank.csv", index=False)

    # --- Generate 16 Publication-Quality 300-DPI Figures ---
    fig_inv = []
    def sfig(fn, title):
        plt.tight_layout(); plt.savefig(FIG_DIR / fn, dpi=300, facecolor="white"); plt.close()
        fig_inv.append({"filename": fn, "title": title})

    # 1. Interview dataset distribution
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    sp_lbls = ["Train", "Validation", "Test"]
    sp_keys = ["train", "validation", "test"]
    nb_c = [int((nb_df["split"]==k).sum()) for k in sp_keys]
    bl_c = [int((df["split"]==k).sum()) - nb_c[i] for i, k in enumerate(sp_keys)]
    x = np.arange(3)
    ax.bar(x, nb_c, 0.5, label="Non-Blank Usable (n=1,388)", color="#2563eb")
    ax.bar(x, bl_c, 0.5, bottom=nb_c, label="Missing Response Gate (n=112)", color="#f59e0b")
    ax.set_xticks(x); ax.set_xticklabels(sp_lbls); ax.set_ylabel("Records"); ax.set_title("Master Interview Dataset Partition Distribution (N = 1,500)", fontweight="bold")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("01_interview_dataset_distribution_300dpi.png", "Interview Dataset Distribution")

    # 2. Language distribution
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=300)
    langs = ["English", "Filipino", "Taglish"]
    rel_l = [int(((df["language"]==l) & (df["response_relevance_score"]==1)).sum()) for l in langs]
    irr_l = [int(((df["language"]==l) & (df["response_relevance_score"]==0)).sum()) for l in langs]
    ax.bar(x - 0.18, rel_l, 0.35, label="Relevant (1)", color="#16a34a")
    ax.bar(x + 0.18, irr_l, 0.35, label="Irrelevant / Missing (0)", color="#dc2626")
    ax.set_xticks(x); ax.set_xticklabels(langs); ax.set_ylabel("Records"); ax.set_title("Multilingual Distribution by Response Relevance", fontweight="bold")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("02_language_distribution_300dpi.png", "Language Distribution")

    # 3. Assessment score distribution
    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=300)
    inds = ["Relevance", "Completeness", "Consistency", "Cross-Field", "Clarification"]
    ind_cols = ["response_relevance_score", "information_completeness_score", "information_consistency_score", "cross_field_consistency_score", "clarification_resolution_score"]
    v1 = [int((df[c]==1).sum()) for c in ind_cols]
    v05 = [int((df[c]==0.5).sum()) for c in ind_cols]
    v0 = [int((df[c]==0).sum()) for c in ind_cols]
    vna = [int(df[c].isna().sum()) for c in ind_cols]
    xi = np.arange(5)
    ax.bar(xi, v1, 0.55, label="Score = 1", color="#16a34a")
    ax.bar(xi, v05, 0.55, bottom=v1, label="Score = 0.5", color="#f59e0b")
    ax.bar(xi, v0, 0.55, bottom=np.array(v1)+np.array(v05), label="Score = 0", color="#dc2626")
    ax.bar(xi, vna, 0.55, bottom=np.array(v1)+np.array(v05)+np.array(v0), label="N/A / Not Assessable", color="#94a3b8")
    ax.set_xticks(xi); ax.set_xticklabels(inds); ax.set_ylabel("Records"); ax.set_title("Five Assessment Indicators Score Distribution (N = 1,500)", fontweight="bold")
    ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=0.3)
    sfig("03_assessment_score_distribution_300dpi.png", "Assessment Score Distribution")

    # 4. SBERT training & val loss
    hdf = pd.DataFrame(sbert_hist)
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    ax.plot(hdf["epoch"], hdf["train_mse_loss"], "o-", label="Train Cosine MSE Loss", color="#2563eb")
    ax.plot(hdf["epoch"], hdf["val_mse_loss"], "s--", label="Val Cosine MSE Loss", color="#dc2626")
    ax.axvline(best_ep, color="#16a34a", linestyle=":", label=f"Best Epoch ({best_ep})")
    ax.set_xlabel("Epoch"); ax.set_ylabel("MSE Loss"); ax.set_title("SBERT Fine-Tuning Training vs. Validation Loss", fontweight="bold")
    ax.legend(); ax.grid(alpha=0.3)
    sfig("04_sbert_train_val_loss_300dpi.png", "SBERT Training and Validation Loss")

    # 5. SBERT confusion matrix
    mat = np.array([[sbert_test_m["tn"], sbert_test_m["fp"]], [sbert_test_m["fn"], sbert_test_m["tp"]]])
    fig, ax = plt.subplots(figsize=(5, 4.4), dpi=300)
    ax.imshow(mat, cmap="Blues")
    for r in range(2):
        for c in range(2):
            ax.text(c, r, str(mat[r, c]), ha="center", va="center", fontsize=15, fontweight="bold")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1]); ax.set_xticklabels(["Pred Irrel", "Pred Rel"]); ax.set_yticklabels(["True Irrel", "True Rel"])
    ax.set_title("SBERT — Locked Test Confusion Matrix (Non-Blank)", fontweight="bold")
    sfig("05_sbert_confusion_matrix_300dpi.png", "SBERT Confusion Matrix")

    # 6. SBERT ROC curve
    fpr, tpr, _ = roc_curve(y_te, te_sc["sbert_cosine"])
    fig, ax = plt.subplots(figsize=(6, 4.8), dpi=300)
    ax.plot(fpr, tpr, lw=2, color="#2563eb", label=f"SBERT (AUC={sbert_test_m['roc_auc']:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4); ax.set_xlabel("FPR"); ax.set_ylabel("TPR")
    ax.set_title("SBERT — Locked Test ROC Curve", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("06_sbert_roc_curve_300dpi.png", "SBERT ROC Curve")

    # 7. SBERT PR curve
    pc, rc, _ = precision_recall_curve(y_te, te_sc["sbert_cosine"])
    fig, ax = plt.subplots(figsize=(6, 4.8), dpi=300)
    ax.plot(rc, pc, lw=2, color="#16a34a", label=f"SBERT (PR-AUC={sbert_test_m['pr_auc']:.4f})")
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision"); ax.set_title("SBERT — Locked Test Precision–Recall Curve", fontweight="bold")
    ax.legend(); ax.grid(alpha=0.3)
    sfig("07_sbert_pr_curve_300dpi.png", "SBERT Precision-Recall Curve")

    # 8. SBERT multilingual performance
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
    ax.bar(x - 0.18, [sbert_by_lang[l]["accuracy"] for l in langs], 0.35, label="Accuracy", color="#2563eb")
    ax.bar(x + 0.18, [sbert_by_lang[l]["macro_f1"] for l in langs], 0.35, label="Macro F1", color="#16a34a")
    ax.set_xticks(x); ax.set_xticklabels(langs); ax.set_ylim(0, 1.08); ax.set_ylabel("Score")
    ax.set_title("SBERT Multilingual Performance (Locked Non-Blank Test)", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("08_sbert_multilingual_performance_300dpi.png", "SBERT Multilingual Performance")

    # 9. RF confusion matrix
    mat_rf = np.array([[rf_enh_test_m["tn"], rf_enh_test_m["fp"]], [rf_enh_test_m["fn"], rf_enh_test_m["tp"]]])
    fig, ax = plt.subplots(figsize=(5, 4.4), dpi=300)
    ax.imshow(mat_rf, cmap="Greens")
    for r in range(2):
        for c in range(2):
            ax.text(c, r, str(mat_rf[r, c]), ha="center", va="center", fontsize=15, fontweight="bold")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1]); ax.set_xticklabels(["Pred Irrel", "Pred Rel"]); ax.set_yticklabels(["True Irrel", "True Rel"])
    ax.set_title("SBERT-Enhanced RF — Locked Test Confusion Matrix", fontweight="bold")
    sfig("09_rf_confusion_matrix_300dpi.png", "Random Forest Confusion Matrix")

    # 10. RF ROC curve
    fpr_rf, tpr_rf, _ = roc_curve(y_te, p_te_enh)
    fig, ax = plt.subplots(figsize=(6, 4.8), dpi=300)
    ax.plot(fpr_rf, tpr_rf, lw=2, color="#16a34a", label=f"SBERT-Enhanced RF (AUC={rf_enh_test_m['roc_auc']:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4); ax.set_xlabel("FPR"); ax.set_ylabel("TPR")
    ax.set_title("SBERT-Enhanced Random Forest — ROC Curve", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("10_rf_roc_curve_300dpi.png", "Random Forest ROC Curve")

    # 11. RF PR curve
    pc_rf, rc_rf, _ = precision_recall_curve(y_te, p_te_enh)
    fig, ax = plt.subplots(figsize=(6, 4.8), dpi=300)
    ax.plot(rc_rf, pc_rf, lw=2, color="#7c3aed", label=f"SBERT-Enhanced RF (PR-AUC={rf_enh_test_m['pr_auc']:.4f})")
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision"); ax.set_title("SBERT-Enhanced Random Forest — PR Curve", fontweight="bold")
    ax.legend(); ax.grid(alpha=0.3)
    sfig("11_rf_pr_curve_300dpi.png", "Random Forest Precision-Recall Curve")

    # 12. RF calibration curve
    bins = np.linspace(0, 1, 11)
    xs, ys = [], []
    for b in range(10):
        m = (p_te_enh >= bins[b]) & (p_te_enh < bins[b+1] if b < 9 else p_te_enh <= bins[b+1])
        if m.sum() > 0:
            xs.append(float(p_te_enh[m].mean())); ys.append(float(y_te[m].mean()))
    fig, ax = plt.subplots(figsize=(5.8, 4.8), dpi=300)
    ax.plot(xs, ys, "o-", color="#2563eb", label=f"RF (ECE={rf_enh_test_m['ece']:.4f}, Brier={rf_enh_test_m['brier_score']:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Perfect")
    ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Observed Fraction Relevant")
    ax.set_title("SBERT-Enhanced Random Forest — Calibration Curve", fontweight="bold"); ax.legend(fontsize=8.5); ax.grid(alpha=0.3)
    sfig("12_rf_calibration_curve_300dpi.png", "Random Forest Calibration Curve")

    # 13. RF feature importance
    top_rf = rf_imp.iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=300)
    ax.barh(top_rf["feature"], top_rf["importance"], color="#16a34a")
    ax.set_xlabel("Gini Feature Importance"); ax.set_title("SBERT-Enhanced Random Forest — Feature Importance", fontweight="bold"); ax.grid(axis="x", alpha=0.3)
    sfig("13_rf_feature_importance_300dpi.png", "Random Forest Feature Importance")

    # 14. RF train vs val performance
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=300)
    mk4 = ["accuracy", "precision", "recall", "macro_f1"]
    x4 = np.arange(4)
    ax.bar(x4 - 0.18, [rf_enh_tr_m[k] for k in mk4], 0.35, label="Train (OOF SBERT)", color="#2563eb")
    ax.bar(x4 + 0.18, [rf_enh_val_m[k] for k in mk4], 0.35, label="Validation", color="#f59e0b")
    ax.set_xticks(x4); ax.set_xticklabels(["Accuracy", "Precision", "Recall", "Macro F1"]); ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score"); ax.set_title("SBERT-Enhanced RF — Training vs. Validation Performance", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("14_rf_train_vs_val_performance_300dpi.png", "Random Forest Training vs Validation")

    # 15. 3-Way Model Comparison (SBERT vs Linguistic RF vs SBERT-Enhanced RF on Test)
    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=300)
    mk5 = ["accuracy", "precision", "recall", "macro_f1", "roc_auc"]
    x5 = np.arange(5); w = 0.25
    ax.bar(x5 - w, [sbert_test_m[k] for k in mk5], w, label="SBERT Cosine Baseline", color="#2563eb")
    ax.bar(x5, [rf_ling_test_m[k] for k in mk5], w, label="Linguistic-Only RF", color="#f59e0b")
    ax.bar(x5 + w, [rf_enh_test_m[k] for k in mk5], w, label="SBERT-Enhanced RF", color="#16a34a")
    ax.set_xticks(x5); ax.set_xticklabels(["Accuracy", "Precision", "Recall", "Macro F1", "ROC-AUC"]); ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score"); ax.set_title("Locked Non-Blank Test Comparison: SBERT vs. Random Forest", fontweight="bold"); ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=0.3)
    sfig("15_sbert_vs_rf_comparison_300dpi.png", "SBERT vs Random Forest Comparison")

    # 16. Pre-interview vs Post-interview performance
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=300)
    xp = np.arange(2)
    ax.bar(xp - 0.18, [sbert_by_phase["PRE"]["accuracy"], sbert_by_phase["POST"]["accuracy"]], 0.35, label="Accuracy", color="#2563eb")
    ax.bar(xp + 0.18, [sbert_by_phase["PRE"]["macro_f1"], sbert_by_phase["POST"]["macro_f1"]], 0.35, label="Macro F1", color="#7c3aed")
    ax.set_xticks(xp); ax.set_xticklabels(["Pre-Interview", "Post-Interview"]); ax.set_ylim(0, 1.08); ax.set_ylabel("Score")
    ax.set_title("SBERT Performance: Pre-Interview vs. Post-Interview (Test)", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("16_pre_vs_post_interview_performance_300dpi.png", "Pre-Interview vs Post-Interview Performance")

    pd.DataFrame(fig_inv).to_csv(OUT_DIR / "figure_inventory.csv", index=False)

    elapsed_s = round(time.perf_counter() - t_start, 2)
    summary = {
        "elapsed_s": elapsed_s,
        "dataset_total": 1500,
        "non_blank_usable": int(len(nb_df)),
        "missing_response_gate": 112,
        "non_blank_splits": {"train": int(len(tr_nb)), "val": int(len(va_nb)), "test": int(len(te_nb))},
        "patient_group_overlap": grp_overlap,
        "sbert_best_epoch": best_ep,
        "sbert_val": sbert_val_m,
        "sbert_test_nonblank": sbert_test_m,
        "sbert_test_combined_210": sbert_combined_test_m,
        "sbert_by_language": sbert_by_lang,
        "sbert_by_phase": sbert_by_phase,
        "rf_linguistic_val": rf_ling_val_m,
        "rf_linguistic_test_nonblank": rf_ling_test_m,
        "rf_enhanced_train": rf_enh_tr_m,
        "rf_enhanced_val": rf_enh_val_m,
        "rf_enhanced_test_nonblank": rf_enh_test_m,
        "rf_enhanced_test_combined_210": rf_combined_test_m,
    }
    (OUT_DIR / "evaluation_metrics_master_1500.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Write concise manuscript & verification report
    (OUT_DIR / "FINAL_SBERT_RF_REPORT.md").write_text(f"""# OFPHIL — Final SBERT & Interview Random Forest Evaluation Report (`N = 1,500` Master Dataset)

- **Provenance Disclosure:** All `1,500` records (`150` groups) are fictional synthetic research scenarios with provisional researcher-developed rule annotations (`UNREVIEWED_RULE_LABEL`), not authentic clinical transcripts.
- **Missing-Response Gate:** `112` blank responses handled deterministically; `1,388` non-blank pairs (`train={len(tr_nb)}`, `val={len(va_nb)}`, `test={len(te_nb)}`) used for semantic modeling.
- **Leakage Verification:** `0` patient-group overlap across splits; group-aware 5-fold OOF SBERT scalar features used for Random Forest training; validation-only threshold selection.
- **Multimodal Architecture:** Approved as **Multimodal Evidence Integration with Decision-Level Soft Voting** (joint multimodal training deferred; SBERT/RF provide interview evidence-validation findings, not eligibility probabilities).
- **Training Duration:** `{elapsed_s} s`
""", encoding="utf-8")

    # Build ZIP (excluding heavy model weights)
    cnt = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file() and p.name != ZIP_PATH.name:
                zf.write(p, arcname=p.relative_to(OUT_DIR))
                cnt += 1
        zf.write(Path(__file__), arcname="scripts/train_eval_sbert_rf_master_1500.py")
        cnt += 1

    print(f"SBERT_RF_COMPLETE | elapsed_s={elapsed_s} | zip={ZIP_PATH} | files={cnt} | mb={ZIP_PATH.stat().st_size/(1024*1024):.2f}")
    print("SBERT Test (Non-Blank):", sbert_test_m)
    print("Ling RF Test (Non-Blank):", rf_ling_test_m)
    print("SBERT-Enh RF Test (Non-Blank):", rf_enh_test_m)
    print("SBERT Combined Test (210):", sbert_combined_test_m)
    print("SBERT-Enh RF Combined Test (210):", rf_combined_test_m)

if __name__ == "__main__":
    main()
