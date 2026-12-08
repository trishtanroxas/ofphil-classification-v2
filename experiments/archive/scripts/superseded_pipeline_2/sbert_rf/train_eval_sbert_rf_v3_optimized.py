"""
OFPHIL — Controlled SBERT & Interview Random Forest Performance Optimization (V3 Optimized)
- Uses EXACT existing 1,500-record V2 generalized dataset (0 patient-group overlap, 0 template-family overlap)
- Preserves V1 and V2 checkpoints untouched
- SBERT: fresh pretrained MiniLM-L12-v2, freeze embeddings + layers 0..5, fine-tune layers 6..11,
         lr=2e-5, wd=0.05, max_epochs=10, patience=3, batch=16, seq=128, warmup=10%, cosine decay, FP16 AMP
- RF: 5-fold group-aware OOF SBERT features + linguistic features, n_estimators=500, max_depth=8,
      min_samples_leaf=5, min_samples_split=10, max_features='sqrt', inner-CV Platt calibration
- Packages into OFPHIL_SBERT_RANDOM_FOREST_FINAL_OPTIMIZED_PACKAGE.zip
"""
from __future__ import annotations

import json
import math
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
from sentence_transformers import SentenceTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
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

ROOT = Path(__file__).resolve().parents[3]
V2_DATA = ROOT / "data/processed/pipeline_2_sbert_v2/interview-qna-dataset-v2-generalized.csv"
STRESS60_PATH = ROOT / "data/processed/pipeline_2_sbert_v2/stress_test_60_v2.csv"
OOD24_PATH = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/overfitting_audit/ood_robustness_stress_test.csv"
SBERT_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v3_optimized"
RF_CKPT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_v3_optimized"
OUT_DIR = ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_v3_optimized"
FIG_DIR = OUT_DIR / "figures"
ZIP_PATH = OUT_DIR / "OFPHIL_SBERT_RANDOM_FOREST_FINAL_OPTIMIZED_PACKAGE.zip"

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
    for i in range(n_bins):
        m = (yp >= bins[i]) & (yp < bins[i+1] if i < n_bins - 1 else yp <= bins[i+1])
        if m.sum() > 0:
            ece += (m.sum() / max(1, len(yt))) * abs(float(yt[m].mean()) - float(yp[m].mean()))
    return round(float(ece), 5)

def calc_metrics(y_true, y_score, thr: float = 0.5, is_prob: bool = True) -> dict:
    yt, ys = np.asarray(y_true, dtype=int), np.asarray(y_score, dtype=float)
    pred = (ys >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yt, pred, labels=[0, 1]).ravel()
    out = {
        "n": int(len(yt)), "threshold": round(float(thr), 4),
        "accuracy": round(float(accuracy_score(yt, pred)), 4),
        "precision": round(float(precision_score(yt, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(yt, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, pred, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, pred)), 4),
        "specificity": round(float(tn / max(1, tn + fp)), 4),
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
            best_f1, best_t = f1, float(t)
    return best_t

def tokenize(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(s).lower()))

def extract_ling(df_sub: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df_sub.iterrows():
        q, ans = str(r["question"]), str(r["encoded_response"])
        qt, at = tokenize(q), tokenize(ans)
        inter, union = len(qt & at), max(1, len(qt | at))
        rows.append({
            "word_overlap_jaccard": inter / union,
            "question_keyword_coverage": inter / max(1, len(qt)),
            "response_char_len": len(ans),
            "response_word_count": len(ans.split()),
            "has_numeric": int(bool(re.search(r"\d", ans))),
            "is_post_interview": int(str(r.get("interview_phase", "PRE")).upper() == "POST"),
        })
    return pd.DataFrame(rows, index=df_sub.index)

def encode_scalars(model: SentenceTransformer, df_sub: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    t0 = time.perf_counter()
    eq = model.encode(df_sub["question"].astype(str).tolist(), batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    er = model.encode(df_sub["encoded_response"].astype(str).tolist(), batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(df_sub))
    return pd.DataFrame({
        "sbert_cosine": np.sum(eq * er, axis=1),
        "sbert_l2_dist": np.linalg.norm(eq - er, axis=1),
        "sbert_l1_mean": np.mean(np.abs(eq - er), axis=1),
        "sbert_hadamard_mean": np.mean(eq * er, axis=1),
    }, index=df_sub.index), ms

def finetune_sbert_v3(tr_df: pd.DataFrame, va_df: pd.DataFrame, epochs: int = 10, patience: int = 3, save_dir: Path | None = None):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    model.max_seq_length = 128

    # Freeze embeddings + lower 6 transformer layers (fine-tune upper 6 layers 6..11)
    for name, p in model.named_parameters():
        if "embeddings" in name or any(f"layer.{i}." in name for i in range(6)):
            p.requires_grad = False

    qs_tr = tr_df["question"].astype(str).tolist()
    rs_tr = tr_df["encoded_response"].astype(str).tolist()
    ys_tr = tr_df["response_relevance_score"].astype(np.float32).values
    n_tr = len(qs_tr)
    batch_size = 16
    steps_per_ep = math.ceil(n_tr / batch_size)
    total_steps = steps_per_ep * epochs
    warmup_steps = int(0.10 * total_steps)
    base_lr = 2e-5

    trainable = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=base_lr, weight_decay=0.05)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    r_gen = np.random.default_rng(SEED)

    history, best_f1, best_ep, best_thr, no_imp = [], -1.0, 0, 0.5, 0
    g_step = 0
    for ep in range(1, epochs + 1):
        t_ep = time.perf_counter()
        model.train()
        perm = r_gen.permutation(n_tr)
        for i in range(0, n_tr, batch_size):
            g_step += 1
            if g_step <= warmup_steps:
                lr_now = base_lr * (g_step / max(1, warmup_steps))
            else:
                prog = (g_step - warmup_steps) / max(1, total_steps - warmup_steps)
                lr_now = max(1e-7, base_lr * 0.5 * (1.0 + math.cos(math.pi * prog)))
            for pg in optimizer.param_groups:
                pg["lr"] = lr_now

            idx = perm[i : i + batch_size]
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([qs_tr[j] for j in idx]).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in model.tokenize([rs_tr[j] for j in idx]).items()}
            by = torch.tensor(ys_tr[idx], dtype=torch.float32, device=device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                eq = torch.nn.functional.normalize(model(fq)["sentence_embedding"], p=2, dim=1)
                er = torch.nn.functional.normalize(model(fr)["sentence_embedding"], p=2, dim=1)
                loss = torch.nn.functional.mse_loss((eq * er).sum(dim=1), by)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            scaler.step(optimizer)
            scaler.update()

        model.eval()
        tr_sc, _ = encode_scalars(model, tr_df)
        va_sc, _ = encode_scalars(model, va_df)
        tr_mse = float(np.mean((tr_sc["sbert_cosine"].values - ys_tr) ** 2))
        y_va = va_df["response_relevance_score"].astype(int).values
        va_mse = float(np.mean((va_sc["sbert_cosine"].values - y_va) ** 2))
        thr = best_val_threshold(y_va, va_sc["sbert_cosine"].values)
        vm = calc_metrics(y_va, va_sc["sbert_cosine"].values, thr, is_prob=False)
        tm = calc_metrics(ys_tr.astype(int), tr_sc["sbert_cosine"].values, thr, is_prob=False)
        history.append({
            "epoch": ep, "train_mse": round(tr_mse, 5), "val_mse": round(va_mse, 5),
            "train_macro_f1": tm["macro_f1"], "val_macro_f1": vm["macro_f1"],
            "val_roc_auc": vm["roc_auc"], "val_thr": round(thr, 4), "dur_s": round(time.perf_counter() - t_ep, 2),
        })
        if vm["macro_f1"] > best_f1 + 1e-4:
            best_f1, best_ep, best_thr, no_imp = vm["macro_f1"], ep, thr, 0
            if save_dir is not None:
                model.save(str(save_dir))
        else:
            no_imp += 1
            if no_imp >= patience:
                break
    if save_dir is not None and (save_dir / "config.json").exists():
        model = SentenceTransformer(str(save_dir), device=device)
    return model, history, best_ep, best_thr

def to_logit(p):
    pc = np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)
    return np.log(pc / (1.0 - pc)).reshape(-1, 1)

def main() -> None:
    t0 = time.perf_counter()
    v2 = pd.read_csv(V2_DATA)
    nb = v2[v2["encoded_response"].notna()].copy()
    tr_nb, va_nb, te_nb = nb[nb["split"]=="train"], nb[nb["split"]=="validation"], nb[nb["split"]=="test"]

    # Leakage verification
    grp_ov = len(set(tr_nb["patient_group_id"]) & set(va_nb["patient_group_id"])) + len(set(tr_nb["patient_group_id"]) & set(te_nb["patient_group_id"])) + len(set(va_nb["patient_group_id"]) & set(te_nb["patient_group_id"]))
    tf_ov = len(set(tr_nb["template_family"]) & set(va_nb["template_family"])) + len(set(tr_nb["template_family"]) & set(te_nb["template_family"])) + len(set(va_nb["template_family"]) & set(te_nb["template_family"]))
    assert grp_ov == 0 and tf_ov == 0

    # 1. Fine-tune Optimized SBERT V3 (upper 6 layers, lr=2e-5, wd=0.05, epochs=10, patience=3)
    sbert_v3, hist_v3, best_ep, sbert_thr = finetune_sbert_v3(tr_nb, va_nb, epochs=10, patience=3, save_dir=SBERT_CKPT)
    pd.DataFrame(hist_v3).to_csv(OUT_DIR / "sbert_v3_training_history.csv", index=False)

    va_sc, _ = encode_scalars(sbert_v3, va_nb)
    te_sc, sbert_ms = encode_scalars(sbert_v3, te_nb)
    sbert_val_m = calc_metrics(va_nb["response_relevance_score"], va_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m = calc_metrics(te_nb["response_relevance_score"], te_sc["sbert_cosine"], sbert_thr, is_prob=False)
    sbert_test_m["inference_ms_per_pair"] = round(sbert_ms, 2)

    sbert_by_lang = {l: calc_metrics(te_nb.loc[te_nb["language"]==l, "response_relevance_score"], te_sc.loc[te_nb["language"]==l, "sbert_cosine"], sbert_thr, is_prob=False) for l in ["English", "Filipino", "Taglish"]}

    # 2. Group-aware 5-fold OOF SBERT features for Optimized RF
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_sc = pd.DataFrame(index=tr_nb.index, columns=["sbert_cosine", "sbert_l2_dist", "sbert_l1_mean", "sbert_hadamard_mean"], dtype=float)
    for itr, iva in sgkf.split(tr_nb, tr_nb["response_relevance_score"], tr_nb["patient_group_id"]):
        fm, _, _, _ = finetune_sbert_v3(tr_nb.iloc[itr], tr_nb.iloc[iva], epochs=6, patience=2, save_dir=None)
        fsc, _ = encode_scalars(fm, tr_nb.iloc[iva])
        oof_sc.loc[tr_nb.iloc[iva].index] = fsc

    X_tr = pd.concat([oof_sc, extract_ling(tr_nb)], axis=1)
    X_va = pd.concat([va_sc, extract_ling(va_nb)], axis=1)
    X_te = pd.concat([te_sc, extract_ling(te_nb)], axis=1)
    y_tr = tr_nb["response_relevance_score"].astype(int).values
    y_va = va_nb["response_relevance_score"].astype(int).values
    y_te = te_nb["response_relevance_score"].astype(int).values

    # Independent development-only inner-CV Platt calibration for RF
    rf_params = dict(n_estimators=500, max_depth=8, min_samples_leaf=5, min_samples_split=10, max_features="sqrt", class_weight="balanced", random_state=SEED)
    in_rf_oof = np.zeros(len(y_tr))
    for itr, iva in sgkf.split(X_tr, y_tr, tr_nb["patient_group_id"]):
        irf = RandomForestClassifier(**rf_params).fit(X_tr.iloc[itr], y_tr[itr])
        in_rf_oof[iva] = irf.predict_proba(X_tr.iloc[iva])[:, 1]
    cal_rf = LogisticRegression(C=1.0, max_iter=1000).fit(to_logit(in_rf_oof), y_tr)

    rf_v3 = RandomForestClassifier(**rf_params).fit(X_tr, y_tr)
    p_va_rf = cal_rf.predict_proba(to_logit(rf_v3.predict_proba(X_va)[:, 1]))[:, 1]
    rf_thr = best_val_threshold(y_va, p_va_rf)
    p_te_rf = cal_rf.predict_proba(to_logit(rf_v3.predict_proba(X_te)[:, 1]))[:, 1]
    rf_val_m = calc_metrics(y_va, p_va_rf, rf_thr, is_prob=True)
    rf_test_m = calc_metrics(y_te, p_te_rf, rf_thr, is_prob=True)

    # Also test SBERT-only RF (4 scalar features) vs SBERT+Ling RF (10 features) on val
    rf_sbert_only = RandomForestClassifier(**rf_params).fit(oof_sc, y_tr)
    p_va_so = rf_sbert_only.predict_proba(va_sc)[:, 1]
    rf_so_val_m = calc_metrics(y_va, p_va_so, best_val_threshold(y_va, p_va_so), is_prob=True)

    joblib.dump({"rf_model": rf_v3, "calibrator": cal_rf, "feature_names": list(X_tr.columns), "threshold": rf_thr}, RF_CKPT / "interview_rf_v3_optimized.joblib")

    # 3. Historical Benchmarks: 24 OOD & 60 Stress
    ood24 = pd.read_csv(OOD24_PATH)
    ood24_sc, _ = encode_scalars(sbert_v3, ood24)
    X_ood24 = pd.concat([ood24_sc, extract_ling(ood24)], axis=1)
    ood24_sbert_m = calc_metrics(ood24["y_true"], ood24_sc["sbert_cosine"], sbert_thr, is_prob=False)
    ood24_rf_m = calc_metrics(ood24["y_true"], cal_rf.predict_proba(to_logit(rf_v3.predict_proba(X_ood24)[:, 1]))[:, 1], rf_thr, is_prob=True)

    s60 = pd.read_csv(STRESS60_PATH)
    s60_sc, _ = encode_scalars(sbert_v3, s60)
    X_s60 = pd.concat([s60_sc, extract_ling(s60)], axis=1)
    s60_sbert_m = calc_metrics(s60["y_true"], s60_sc["sbert_cosine"], sbert_thr, is_prob=False)
    s60_rf_m = calc_metrics(s60["y_true"], cal_rf.predict_proba(to_logit(rf_v3.predict_proba(X_s60)[:, 1]))[:, 1], rf_thr, is_prob=True)

    # Save predictions
    pred_out = te_nb[["case_id", "patient_group_id", "language", "interview_phase", "response_relevance_score"]].copy()
    pred_out["sbert_cosine"] = te_sc["sbert_cosine"].values
    pred_out["sbert_pred"] = (te_sc["sbert_cosine"].values >= sbert_thr).astype(int)
    pred_out["rf_cal_prob"] = p_te_rf
    pred_out["rf_pred"] = (p_te_rf >= rf_thr).astype(int)
    pred_out.to_csv(OUT_DIR / "test_predictions_v3_optimized.csv", index=False)

    # 4. Generate Key 300-DPI Figures
    def sfig(fn):
        plt.tight_layout(); plt.savefig(FIG_DIR / fn, dpi=300, facecolor="white"); plt.close()

    hdf = pd.DataFrame(hist_v3)
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    ax.plot(hdf["epoch"], hdf["train_mse"], "o-", label="Train MSE", color="#2563eb")
    ax.plot(hdf["epoch"], hdf["val_mse"], "s--", label="Val MSE", color="#dc2626")
    ax.axvline(best_ep, color="#16a34a", linestyle=":", label=f"Best Epoch ({best_ep})")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Cosine MSE Loss"); ax.set_title("Optimized SBERT (Top-6 Layers) — Train vs. Val Loss", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("01_sbert_v3_loss_300dpi.png")

    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=300)
    ax.plot(hdf["epoch"], hdf["train_macro_f1"], "o-", label="Train Macro F1", color="#2563eb")
    ax.plot(hdf["epoch"], hdf["val_macro_f1"], "s--", label="Val Macro F1", color="#16a34a")
    ax.set_xlabel("Epoch"); ax.set_ylabel("Macro F1"); ax.set_title("Optimized SBERT — Train vs. Validation Macro F1", fontweight="bold"); ax.legend(); ax.grid(alpha=0.3)
    sfig("02_sbert_v3_f1_curve_300dpi.png")

    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=300)
    lbls = ["Unseen-Template Test\n(n=192)", "Historical OOD\n(n=24)", "Independent Stress\n(n=60)"]
    x3 = np.arange(3)
    ax.bar(x3 - 0.18, [sbert_test_m["accuracy"], ood24_sbert_m["accuracy"], s60_sbert_m["accuracy"]], 0.35, label="SBERT Optimized", color="#2563eb")
    ax.bar(x3 + 0.18, [rf_test_m["accuracy"], ood24_rf_m["accuracy"], s60_rf_m["accuracy"]], 0.35, label="RF Optimized (Calibrated)", color="#16a34a")
    ax.set_xticks(x3); ax.set_xticklabels(lbls); ax.set_ylim(0, 1.12); ax.set_ylabel("Accuracy")
    ax.set_title("Optimized V3 Generalization Benchmark", fontweight="bold"); ax.legend(); ax.grid(axis="y", alpha=0.3)
    sfig("03_v3_generalization_benchmark_300dpi.png")

    elapsed_s = round(time.perf_counter() - t0, 2)
    summary = {
        "elapsed_s": elapsed_s,
        "sbert_v3_best_epoch": best_ep,
        "sbert_v3_val": sbert_val_m,
        "sbert_v3_test": sbert_test_m,
        "sbert_v3_by_language": sbert_by_lang,
        "rf_v3_val": rf_val_m,
        "rf_v3_sbert_only_val": rf_so_val_m,
        "rf_v3_test": rf_test_m,
        "historical_ood24_sbert_v3": ood24_sbert_m,
        "historical_ood24_rf_v3": ood24_rf_m,
        "historical_stress60_sbert_v3": s60_sbert_m,
        "historical_stress60_rf_v3": s60_rf_m,
    }
    (OUT_DIR / "v3_optimized_evaluation_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Package into OFPHIL_SBERT_RANDOM_FOREST_FINAL_OPTIMIZED_PACKAGE.zip
    cnt = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file() and p.name != ZIP_PATH.name:
                zf.write(p, arcname=p.relative_to(OUT_DIR))
                cnt += 1
        zf.write(Path(__file__), arcname="scripts/train_eval_sbert_rf_v3_optimized.py")
        cnt += 1

    print(f"V3_OPT_COMPLETE | elapsed_s={elapsed_s} | best_ep={best_ep} | zip={ZIP_PATH} | files={cnt}")
    print("Val  | SBERT:", sbert_val_m["accuracy"], "F1:", sbert_val_m["macro_f1"], "| RF:", rf_val_m["accuracy"], "F1:", rf_val_m["macro_f1"], "| RF_SBERT_Only_Val:", rf_so_val_m["accuracy"])
    print("Test | SBERT:", sbert_test_m["accuracy"], "F1:", sbert_test_m["macro_f1"], "AUC:", sbert_test_m["roc_auc"], "| RF:", rf_test_m["accuracy"], "F1:", rf_test_m["macro_f1"], "AUC:", rf_test_m["roc_auc"], "ECE:", rf_test_m["ece"])
    print("OOD24| SBERT:", ood24_sbert_m["accuracy"], "| RF:", ood24_rf_m["accuracy"])
    print("STR60| SBERT:", s60_sbert_m["accuracy"], "| RF:", s60_rf_m["accuracy"])

if __name__ == "__main__":
    main()
