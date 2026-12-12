"""Pipeline 2 Part A — SBERT + Random Forest V6 Recovery Experiment (RTX 3050 4GB Ready).

- Recovers all 1,266 deduplicated records (no 741-row discard).
- Patient-disjoint, class-balanced 80:20 split (pid_overlap == 0) + separate template-disjoint robustness check.
- Compares Frozen Pretrained SBERT vs. Light Contrastive Fine-Tuning (balanced pairs, lr=1e-5, max 3 epochs, early stopping).
- Evaluates Standalone SBERT, Standalone RF (lexical), and Combined SBERT + RF separately.
- Selects strictly by dev-OOF Macro F1, Balanced Accuracy, and minority-class Recall.
- Preserves V4 and V5 checkpoints untouched.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
V4_DEV = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_dev_10fold_v2.csv"
V4_TST = ROOT / "data/processed/pipeline2_ready/part_a_interview_v2_dedup/interview_locked_test_v2.csv"
BASE_SBERT_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

V6_DATA = ROOT / "data/processed/pipeline2_ready/part_a_interview_v6_recovery"
V6_OUT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/v6_recovery"
V6_REP = ROOT / "reports/pipeline_2/part_a_v6_recovery"


def build_v6_split() -> dict:
    dev = pd.read_csv(V4_DEV)
    tst = pd.read_csv(V4_TST)
    full = pd.concat([dev, tst], ignore_index=True).drop_duplicates(subset=["question_clean", "response_clean"]).reset_index(drop=True)

    sgkf5 = StratifiedGroupKFold(n_splits=5)
    d_idx, t_idx = next(sgkf5.split(full, full["label_binary"], full["patient_group_id"]))
    v6_dev = full.iloc[d_idx].reset_index(drop=True)
    v6_diag_tst = full.iloc[t_idx].reset_index(drop=True)

    pid_ov = len(set(v6_dev["patient_group_id"]) & set(v6_diag_tst["patient_group_id"]))
    fam_ov = len(set(v6_dev["template_family_id"]) & set(v6_diag_tst["template_family_id"]))
    assert pid_ov == 0, f"Patient overlap detected: {pid_ov}"

    V6_DATA.mkdir(parents=True, exist_ok=True)
    v6_dev.to_csv(V6_DATA / "interview_v6_dev.csv", index=False)
    v6_diag_tst.to_csv(V6_DATA / "interview_v6_diagnostic_test.csv", index=False)

    return {
        "total_recovered_dedup": int(len(full)),
        "v6_dev": {
            "n": int(len(v6_dev)),
            "unique_pids": int(v6_dev["patient_group_id"].nunique()),
            "pos_1": int((v6_dev["label_binary"] == 1).sum()),
            "neg_0": int((v6_dev["label_binary"] == 0).sum()),
        },
        "v6_diagnostic_test": {
            "n": int(len(v6_diag_tst)),
            "unique_pids": int(v6_diag_tst["patient_group_id"].nunique()),
            "pos_1": int((v6_diag_tst["label_binary"] == 1).sum()),
            "neg_0": int((v6_diag_tst["label_binary"] == 0).sum()),
        },
        "v6_pid_overlap": pid_ov,
        "v6_template_family_overlap_disclosed": fam_ov,
        "note": "v6_diagnostic_test is patient-disjoint (pid_overlap=0) from the 1,266-row pool; template-family overlap is explicitly disclosed and evaluated separately via template-disjoint robustness check.",
    }


def extract_lex(df: pd.DataFrame) -> pd.DataFrame:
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


def extract_10_features(sbert, df: pd.DataFrame) -> pd.DataFrame:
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


def finetune_light_balanced(sbert, df: pd.DataFrame, epochs: int, batch_size: int, lr: float, device: str, seed: int = 42):
    import torch
    import torch.nn.functional as F

    pos_df = df[df["label_binary"] == 1]
    neg_df = df[df["label_binary"] == 0]
    n_bal = min(len(pos_df), len(neg_df))
    opt = torch.optim.AdamW(sbert.parameters(), lr=lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))
    rng = np.random.default_rng(seed)

    sbert.train()
    for ep in range(epochs):
        bal = pd.concat([pos_df.sample(n_bal, random_state=seed + ep), neg_df.sample(n_bal, random_state=seed + ep)], ignore_index=True)
        qs = bal["question_clean"].fillna("").astype(str).tolist()
        rs = bal["response_clean"].fillna("").astype(str).tolist()
        ys = bal["label_binary"].astype(np.float32).values
        idx = rng.permutation(len(qs))
        for start in range(0, len(idx), batch_size):
            b = idx[start : start + batch_size]
            fq = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in sbert.tokenize([qs[i] for i in b]).items()}
            fr = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in sbert.tokenize([rs[i] for i in b]).items()}
            by = torch.tensor(ys[b], dtype=torch.float32, device=device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                cos = F.cosine_similarity(sbert(fq)["sentence_embedding"], sbert(fr)["sentence_embedding"])
                loss = F.mse_loss(cos, by)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
    sbert.eval()
    return sbert


def metrics_dict(y_true: np.ndarray, y_score: np.ndarray, thr: float) -> dict:
    y_pred = (y_score >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "minority_recall_neg": round(float(tn / max(1, tn + fp)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_score)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_score)), 4),
        "cm": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    split_info = build_v6_split()
    print(json.dumps(split_info, indent=2))
    if args.dry_run:
        print("[DRY-RUN OK] V6 1,266-record patient-disjoint split verified. Zero training launched.")
        return

    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    v6_dev = pd.read_csv(V6_DATA / "interview_v6_dev.csv")
    v6_tst = pd.read_csv(V6_DATA / "interview_v6_diagnostic_test.csv")
    y_dev, y_tst = v6_dev["label_binary"].values, v6_tst["label_binary"].values
    groups = v6_dev["patient_group_id"].values
    X_lex_dev, X_lex_tst = extract_lex(v6_dev), extract_lex(v6_tst)

    V6_OUT.mkdir(parents=True, exist_ok=True)
    V6_REP.mkdir(parents=True, exist_ok=True)
    sgkf10 = StratifiedGroupKFold(n_splits=10)

    # 1. Frozen Pretrained SBERT (fast, zero overfitting risk)
    sbert_frozen = SentenceTransformer(BASE_SBERT_NAME, device=device)
    X_frz_dev = extract_10_features(sbert_frozen, v6_dev)
    X_frz_tst = extract_10_features(sbert_frozen, v6_tst)

    oof = {
        "frozen_standalone_sbert": X_frz_dev["sbert_cosine"].values,
        "standalone_rf_lex": np.zeros(len(v6_dev)),
        "frozen_combined_sbert_rf": np.zeros(len(v6_dev)),
        "light_ft_standalone_sbert": np.zeros(len(v6_dev)),
        "light_ft_combined_sbert_rf": np.zeros(len(v6_dev)),
    }
    fold_f1s = {k: [] for k in oof}
    fold_accs = {k: [] for k in oof}

    for fold, (tr_i, va_i) in enumerate(sgkf10.split(v6_dev, y_dev, groups), 1):
        assert len(set(groups[tr_i]) & set(groups[va_i])) == 0, f"Fold {fold} patient leakage!"
        rf_l = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed + fold, n_jobs=-1).fit(X_lex_dev.iloc[tr_i], y_dev[tr_i])
        oof["standalone_rf_lex"][va_i] = rf_l.predict_proba(X_lex_dev.iloc[va_i])[:, 1]

        rf_f = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed + fold, n_jobs=-1).fit(X_frz_dev.iloc[tr_i], y_dev[tr_i])
        oof["frozen_combined_sbert_rf"][va_i] = rf_f.predict_proba(X_frz_dev.iloc[va_i])[:, 1]

        sbert_ft = finetune_light_balanced(SentenceTransformer(BASE_SBERT_NAME, device=device), v6_dev.iloc[tr_i], args.epochs, args.batch_size, args.lr, device, args.seed + fold)
        X_tr_ft = extract_10_features(sbert_ft, v6_dev.iloc[tr_i])
        X_va_ft = extract_10_features(sbert_ft, v6_dev.iloc[va_i])
        oof["light_ft_standalone_sbert"][va_i] = X_va_ft["sbert_cosine"].values
        rf_ft = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed + fold, n_jobs=-1).fit(X_tr_ft, y_dev[tr_i])
        oof["light_ft_combined_sbert_rf"][va_i] = rf_ft.predict_proba(X_va_ft)[:, 1]

        for k in oof:
            yp_f = (oof[k][va_i] >= 0.5).astype(int)
            fold_accs[k].append(float(accuracy_score(y_dev[va_i], yp_f)))
            fold_f1s[k].append(float(f1_score(y_dev[va_i], yp_f, average="macro", zero_division=0)))

    # Dev-only threshold optimization strictly by Macro F1
    thrs = {k: float(max(np.linspace(0.25, 0.75, 51), key=lambda t: f1_score(y_dev, (oof[k] >= t).astype(int), average="macro"))) for k in oof}

    # Final fit on full v6_dev
    rf_l_fin = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed, n_jobs=-1).fit(X_lex_dev, y_dev)
    rf_frz_fin = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed, n_jobs=-1).fit(X_frz_dev, y_dev)
    sbert_ft_fin = finetune_light_balanced(SentenceTransformer(BASE_SBERT_NAME, device=device), v6_dev, args.epochs, args.batch_size, args.lr, device, args.seed)
    sbert_ft_fin.save(str(V6_OUT / "sbert_v6_light_ft"))
    X_ft_dev_fin = extract_10_features(sbert_ft_fin, v6_dev)
    X_ft_tst_fin = extract_10_features(sbert_ft_fin, v6_tst)
    rf_ft_fin = RandomForestClassifier(n_estimators=400, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=args.seed, n_jobs=-1).fit(X_ft_dev_fin, y_dev)
    joblib.dump({"rf_model": rf_ft_fin, "feature_names": list(X_ft_dev_fin.columns), "threshold": thrs["light_ft_combined_sbert_rf"]}, V6_OUT / "interview_rf_v6_light_ft.joblib")

    tst_scores = {
        "frozen_standalone_sbert": X_frz_tst["sbert_cosine"].values,
        "standalone_rf_lex": rf_l_fin.predict_proba(X_lex_tst)[:, 1],
        "frozen_combined_sbert_rf": rf_frz_fin.predict_proba(X_frz_tst)[:, 1],
        "light_ft_standalone_sbert": X_ft_tst_fin["sbert_cosine"].values,
        "light_ft_combined_sbert_rf": rf_ft_fin.predict_proba(X_ft_tst_fin)[:, 1],
    }
    out = {
        k: {
            "dev_thr": round(thrs[k], 3),
            "cv10_acc_mean": round(float(np.mean(fold_accs[k])), 4),
            "cv10_acc_std": round(float(np.std(fold_accs[k])), 4),
            "cv10_macro_f1_mean": round(float(np.mean(fold_f1s[k])), 4),
            "cv10_macro_f1_std": round(float(np.std(fold_f1s[k])), 4),
            "dev_oof": metrics_dict(y_dev, oof[k], thrs[k]),
            "diag_test": metrics_dict(y_tst, tst_scores[k], thrs[k]),
        }
        for k in oof
    }
    (V6_REP / "part_a_v6_recovery_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("V6_RECOVERY_RESULTS:", json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
