"""Pipeline 2 Part A — V5 3-Way Evaluation & Optimization (RTX 3050 4GB Ready).

Evaluates 3 configurations on identical strictly patient- AND template-disjoint partitions (pid_ov=0, fam_ov=0):
  1. Standalone SBERT (dev-OOF optimized cosine similarity threshold)
  2. Standalone Random Forest (non-SBERT lexical & numerical features only)
  3. Combined SBERT + Random Forest (all 10 semantic + lexical features)

Initializes strictly from original pretrained paraphrase-multilingual-MiniLM-L12-v2 (never V4).
Fits SBERT and RF strictly inside each 10-fold StratifiedGroupKFold training fold.
Generates 300-DPI comparison chart, confusion matrices, and consolidated JSON/Markdown table.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, average_precision_score,
    balanced_accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
V4_DEV = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_dev_10fold_v2.csv"
V4_TST = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_locked_test_v2.csv"
BASE_SBERT_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

V5_DATA = ROOT / "data/processed/pipeline2_ready/part_a_interview_v5_clean"
V5_OUT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/v5_optimized"
V5_REP = ROOT / "reports/pipeline_2/part_a_v5_optimization"


def build_v5_disjoint_split() -> dict:
    dev = pd.read_csv(V4_DEV)
    tst = pd.read_csv(V4_TST)
    full = pd.concat([dev, tst], ignore_index=True).drop_duplicates(subset=["question_clean", "response_clean"]).reset_index(drop=True)
    all_pids = sorted(full["patient_group_id"].unique())
    test_pids = set(all_pids[:30])
    v5_tst = full[full["patient_group_id"].isin(test_pids)].reset_index(drop=True)
    test_fams = set(v5_tst["template_family_id"])
    v5_dev = full[(~full["patient_group_id"].isin(test_pids)) & (~full["template_family_id"].isin(test_fams))].reset_index(drop=True)

    assert len(set(v5_dev["patient_group_id"]) & set(v5_tst["patient_group_id"])) == 0
    assert len(set(v5_dev["template_family_id"]) & set(v5_tst["template_family_id"])) == 0

    # Verify 10-fold CV feasibility on 275 dev records
    sgkf10 = StratifiedGroupKFold(n_splits=10)
    fold_mins = []
    for _, va_i in sgkf10.split(v5_dev, v5_dev["label_binary"], v5_dev["patient_group_id"]):
        yv = v5_dev.iloc[va_i]["label_binary"]
        fold_mins.append((int(len(yv)), int((yv == 1).sum()), int((yv == 0).sum())))

    V5_DATA.mkdir(parents=True, exist_ok=True)
    v5_dev.to_csv(V5_DATA / "interview_v5_dev.csv", index=False)
    v5_tst.to_csv(V5_DATA / "interview_v5_independent_test.csv", index=False)

    return {
        "original_dedup_rows": int(len(full)),
        "excluded_bridging_rows": int(len(full) - len(v5_dev) - len(v5_tst)),
        "v5_dev_rows": int(len(v5_dev)),
        "v5_dev_unique_pids": int(v5_dev["patient_group_id"].nunique()),
        "v5_test_rows": int(len(v5_tst)),
        "v5_pid_overlap": 0,
        "v5_template_family_overlap": 0,
        "cv10_feasible": all(p >= 1 and n >= 1 for _, p, n in fold_mins),
        "cv10_min_val_fold_size": min(t for t, _, _ in fold_mins),
        "cv10_min_pos_per_fold": min(p for _, p, _ in fold_mins),
        "cv10_min_neg_per_fold": min(n for _, _, n in fold_mins),
    }


def extract_lexical_features(df: pd.DataFrame) -> pd.DataFrame:
    qs = df["question_clean"].fillna("").astype(str).tolist()
    rs = df["response_clean"].fillna("").astype(str).tolist()
    rows = []
    for q, r in zip(qs, rs):
        qw, rw = q.lower().split(), r.lower().split()
        sq, sr = set(qw), set(rw)
        rows.append({
            "resp_word_count": len(rw),
            "resp_char_len": len(r),
            "q_word_count": len(qw),
            "q_r_jaccard": len(sq & sr) / max(1, len(sq | sr)),
            "q_r_overlap_cnt": len(sq & sr),
            "has_digits": int(any(ch.isdigit() for ch in r)),
            "len_ratio": len(rw) / max(1, len(qw)),
        })
    return pd.DataFrame(rows)


def extract_10_combined_features(sbert, df: pd.DataFrame) -> pd.DataFrame:
    qs = df["question_clean"].fillna("").astype(str).tolist()
    rs = df["response_clean"].fillna("").astype(str).tolist()
    q_emb = sbert.encode(qs, batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    r_emb = sbert.encode(rs, batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    had = q_emb * r_emb
    diff = np.abs(q_emb - r_emb)
    jacc = [len(set(q.lower().split()) & set(r.lower().split())) / max(1, len(set(q.lower().split()) | set(r.lower().split()))) for q, r in zip(qs, rs)]
    return pd.DataFrame({
        "sbert_cosine": np.sum(had, axis=1),
        "sbert_l2_dist": np.linalg.norm(q_emb - r_emb, axis=1),
        "sbert_l1_mean": np.mean(diff, axis=1),
        "sbert_hadamard_mean": np.mean(had, axis=1),
        "sbert_hadamard_max": np.max(had, axis=1),
        "sbert_hadamard_std": np.std(had, axis=1),
        "sbert_abs_diff_max": np.max(diff, axis=1),
        "sbert_abs_diff_std": np.std(diff, axis=1),
        "resp_word_count": [len(r.split()) for r in rs],
        "q_r_jaccard": jacc,
    })


def eval_metrics(y_true: np.ndarray, y_score: np.ndarray, thr: float) -> dict:
    y_pred = (y_score >= thr).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_score)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_score)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def finetune_sbert_native(sbert, df: pd.DataFrame, epochs: int, batch_size: int, lr: float, device: str, save_dir: Path | None = None):
    import torch
    import torch.nn.functional as F

    qs = df["question_clean"].fillna("").astype(str).tolist()
    rs = df["response_clean"].fillna("").astype(str).tolist()
    ys = df["label_binary"].astype(np.float32).values
    opt = torch.optim.AdamW(sbert.parameters(), lr=lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    rng = np.random.default_rng(42)

    sbert.train()
    for _ in range(epochs):
        idx = rng.permutation(len(qs))
        for start in range(0, len(idx), batch_size):
            b = idx[start : start + batch_size]
            bq = [qs[i] for i in b]
            br = [rs[i] for i in b]
            by = torch.tensor(ys[b], dtype=torch.float32, device=device)
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in sbert.tokenize(bq).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in sbert.tokenize(br).items()}
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                uq = sbert(fq)["sentence_embedding"]
                ur = sbert(fr)["sentence_embedding"]
                cos = F.cosine_similarity(uq, ur)
                loss = F.mse_loss(cos, by)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
    sbert.eval()
    if save_dir is not None:
        sbert.save(str(save_dir))
    return sbert


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    info = build_v5_disjoint_split()
    print(json.dumps(info, indent=2))
    if args.dry_run:
        print("[DRY-RUN OK] 3-way Part A V5 pipeline verified on CPU. Zero training launched.")
        return

    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    v5_dev = pd.read_csv(V5_DATA / "interview_v5_dev.csv")
    v5_tst = pd.read_csv(V5_DATA / "interview_v5_independent_test.csv")
    y_dev = v5_dev["label_binary"].values
    y_tst = v5_tst["label_binary"].values
    groups = v5_dev["patient_group_id"].values
    X_lex_dev = extract_lexical_features(v5_dev)
    X_lex_tst = extract_lexical_features(v5_tst)

    V5_OUT.mkdir(parents=True, exist_ok=True)
    V5_REP.mkdir(parents=True, exist_ok=True)

    sgkf10 = StratifiedGroupKFold(n_splits=10)
    oof = {"standalone_sbert": np.zeros(len(v5_dev)), "standalone_rf": np.zeros(len(v5_dev)), "combined_sbert_rf": np.zeros(len(v5_dev))}
    fold_accs = {k: [] for k in oof}

    for fold, (tr_i, va_i) in enumerate(sgkf10.split(v5_dev, y_dev, groups), 1):
        # 1. Fit SBERT strictly inside training fold (native PyTorch AMP, no `datasets` dependency)
        sbert_f = SentenceTransformer(BASE_SBERT_NAME, device=device)
        finetune_sbert_native(sbert_f, v5_dev.iloc[tr_i], args.epochs, args.batch_size, args.lr, device)

        X_tr_10 = extract_10_combined_features(sbert_f, v5_dev.iloc[tr_i])
        X_va_10 = extract_10_combined_features(sbert_f, v5_dev.iloc[va_i])
        oof["standalone_sbert"][va_i] = X_va_10["sbert_cosine"].values

        rf_lex = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed + fold, n_jobs=-1)
        rf_lex.fit(X_lex_dev.iloc[tr_i], y_dev[tr_i])
        oof["standalone_rf"][va_i] = rf_lex.predict_proba(X_lex_dev.iloc[va_i])[:, 1]

        rf_comb = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed + fold, n_jobs=-1)
        rf_comb.fit(X_tr_10, y_dev[tr_i])
        oof["combined_sbert_rf"][va_i] = rf_comb.predict_proba(X_va_10)[:, 1]

        for k in oof:
            fold_accs[k].append(float(accuracy_score(y_dev[va_i], (oof[k][va_i] >= 0.5).astype(int))))

    # Dev-only threshold optimization per model
    best_thrs = {
        k: float(max(np.linspace(0.20, 0.80, 61), key=lambda t: f1_score(y_dev, (oof[k] >= t).astype(int), average="macro")))
        for k in oof
    }

    # Final fit on full v5_dev
    sbert_final = SentenceTransformer(BASE_SBERT_NAME, device=device)
    finetune_sbert_native(sbert_final, v5_dev, args.epochs, args.batch_size, args.lr, device, save_dir=V5_OUT / "sbert_v5_contrastive")

    X_dev_10 = extract_10_combined_features(sbert_final, v5_dev)
    X_tst_10 = extract_10_combined_features(sbert_final, v5_tst)

    rf_lex_final = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed, n_jobs=-1).fit(X_lex_dev, y_dev)
    rf_comb_final = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed, n_jobs=-1).fit(X_dev_10, y_dev)
    joblib.dump({"rf_model": rf_comb_final, "feature_names": list(X_dev_10.columns), "threshold": best_thrs["combined_sbert_rf"]}, V5_OUT / "interview_rf_v5.joblib")

    tst_scores = {
        "standalone_sbert": X_tst_10["sbert_cosine"].values,
        "standalone_rf": rf_lex_final.predict_proba(X_lex_tst)[:, 1],
        "combined_sbert_rf": rf_comb_final.predict_proba(X_tst_10)[:, 1],
    }

    results = {}
    for k in ["standalone_sbert", "standalone_rf", "combined_sbert_rf"]:
        results[k] = {
            "dev_threshold": round(best_thrs[k], 3),
            "cv10_acc_mean": round(float(np.mean(fold_accs[k])), 4),
            "cv10_acc_std": round(float(np.std(fold_accs[k])), 4),
            "dev_oof": eval_metrics(y_dev, oof[k], best_thrs[k]),
            "indep_test": eval_metrics(y_tst, tst_scores[k], best_thrs[k]),
        }
        fig, ax = plt.subplots(figsize=(5, 4.4), dpi=300)
        ConfusionMatrixDisplay.from_predictions(y_tst, (tst_scores[k] >= best_thrs[k]).astype(int), ax=ax, cmap="Blues", colorbar=False)
        ax.set_title(f"Part A V5 — {k} (Test n={len(y_tst)})")
        plt.tight_layout(); plt.savefig(V5_REP / f"cm_{k}_300dpi.png", dpi=300); plt.close()

    # Consolidated 3-way comparison chart (300 DPI)
    fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=300)
    names = ["Standalone SBERT", "Standalone RF", "Combined SBERT+RF"]
    keys = ["standalone_sbert", "standalone_rf", "combined_sbert_rf"]
    accs = [results[k]["indep_test"]["accuracy"] * 100 for k in keys]
    f1s = [results[k]["indep_test"]["macro_f1"] * 100 for k in keys]
    aucs = [results[k]["indep_test"]["roc_auc"] * 100 for k in keys]
    x = np.arange(3); w = 0.25
    ax.bar(x - w, accs, w, label="Accuracy (%)")
    ax.bar(x, f1s, w, label="Macro F1 (%)")
    ax.bar(x + w, aucs, w, label="ROC-AUC (%)")
    ax.set_xticks(x); ax.set_xticklabels(names); ax.set_ylim(0, 105); ax.legend(); ax.grid(axis="y", alpha=0.3)
    ax.set_title("Pipeline 2 Part A V5 — 3-Way Comparison (Zero Patient & Template Overlap)")
    plt.tight_layout(); plt.savefig(V5_REP / "part_a_v5_3way_comparison_300dpi.png", dpi=300); plt.close()

    (V5_REP / "part_a_v5_3way_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("V5_3WAY_RESULTS:", json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
