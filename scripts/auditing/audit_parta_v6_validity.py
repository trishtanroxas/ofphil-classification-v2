"""Final CPU-Only Scientific Validity Audit of Pipeline 2 Part A (V4 vs. V6).

Zero retraining, zero checkpoint edits, zero test-set tuning.
Quantifies response-length shortcut, runs length-matched semantic robustness probes,
generates 300-DPI consolidated comparison & confusion matrix plots, and writes audit report.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
V6_DATA = ROOT / "data/processed/pipeline2_ready/part_a_interview_v6_recovery"
V6_REP = ROOT / "reports/pipeline_2/part_a_v6_recovery"
V4_SBERT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/sbert_v4_contrastive"
V4_RF = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/rf_v4_contrastive/interview_rf_v4_contrastive.joblib"
V6_SBERT = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/v6_recovery/sbert_v6_light_ft"
V6_RF = ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/v6_recovery/interview_rf_v6_light_ft.joblib"

# Controlled length-matched robustness probes (same ~12-16 word length for both Relevant=1 and Irrelevant=0)
PROBES = [
    ("Magkano po ang buwanang kita ng inyong pamilya?", "Around six thousand pesos lang po bawat buwan mula sa paglalabada ng asawa ko.", 1),
    ("Magkano po ang buwanang kita ng inyong pamilya?", "Maganda po ang panahon kanina kaya maaga kaming nakarating dito sa ospital ngayon.", 0),
    ("Ano po ang kasalukuyang trabaho o pinagkukunan ng kita?", "Wala po akong regular na trabaho ngayon, paminsan-minsan lang po akong nagtitinda sa palengke.", 1),
    ("Ano po ang kasalukuyang trabaho o pinagkukunan ng kita?", "Paborito po ng bunso ko ang adobo at sinigang tuwing Linggo sa bahay namin.", 0),
    ("Ilan po ang nakatira at umaasa sa inyong tahanan?", "Lima po kami sa bahay, tatlo po ang anak kong nag-aaral pa sa elementarya.", 1),
    ("Ilan po ang nakatira at umaasa sa inyong tahanan?", "Kulay asul po ang pintura ng jeep na sinakyan namin papunta sa klinika kanina.", 0),
    ("What is the estimated cost of your eye surgery?", "The doctor told us the cataract surgery and lens will cost around eighteen thousand pesos.", 1),
    ("What is the estimated cost of your eye surgery?", "We watched a basketball game on television last night with our neighbors down the street.", 0),
]


def main() -> None:
    dev = pd.read_csv(V6_DATA / "interview_v6_dev.csv")
    tst = pd.read_csv(V6_DATA / "interview_v6_diagnostic_test.csv")

    # 1. Quantify response-length label shortcut
    for name, df in [("v6_dev", dev), ("v6_diag_test", tst)]:
        wc = df["response_clean"].fillna("").astype(str).apply(lambda s: len(s.split()))
        y = df["label_binary"].values
        auc_wc = roc_auc_score(y, wc)
        print(f"LENGTH_SHORTCUT {name}: pos_med_words={wc[y==1].median():.1f}, neg_med_words={wc[y==0].median():.1f}, single_feature_wordcount_AUC={auc_wc:.4f}")

    # 2. Length-matched semantic robustness probe (V4 vs V6)
    qs = [p[0] for p in PROBES]
    rs = [p[1] for p in PROBES]
    ys = np.array([p[2] for p in PROBES])

    s4 = SentenceTransformer(str(V4_SBERT), device="cpu")
    rf4_obj = joblib.load(V4_RF)
    rf4 = rf4_obj["rf_model"]
    q4 = s4.encode(qs, normalize_embeddings=True); r4 = s4.encode(rs, normalize_embeddings=True)
    X4 = pd.DataFrame({"sbert_cosine": np.sum(q4*r4, axis=1), "sbert_l2_dist": np.linalg.norm(q4-r4, axis=1), "sbert_l1_mean": np.mean(np.abs(q4-r4), axis=1), "sbert_hadamard_mean": np.mean(q4*r4, axis=1)})
    p4 = (rf4.predict_proba(X4)[:, 1] >= float(rf4_obj.get("threshold", 0.5))).astype(int)

    s6 = SentenceTransformer(str(V6_SBERT), device="cpu")
    rf6_obj = joblib.load(V6_RF)
    rf6 = rf6_obj["rf_model"]
    q6 = s6.encode(qs, normalize_embeddings=True); r6 = s6.encode(rs, normalize_embeddings=True)
    had6, diff6 = q6*r6, np.abs(q6-r6)
    jacc = [len(set(q.lower().split()) & set(r.lower().split())) / max(1, len(set(q.lower().split()) | set(r.lower().split()))) for q, r in zip(qs, rs)]
    X6 = pd.DataFrame({
        "sbert_cosine": np.sum(had6, axis=1), "sbert_l2_dist": np.linalg.norm(q6-r6, axis=1),
        "sbert_l1_mean": np.mean(diff6, axis=1), "sbert_hadamard_mean": np.mean(had6, axis=1),
        "sbert_hadamard_max": np.max(had6, axis=1), "sbert_hadamard_std": np.std(had6, axis=1),
        "sbert_abs_diff_max": np.max(diff6, axis=1), "sbert_abs_diff_std": np.std(diff6, axis=1),
        "resp_word_count": [len(r.split()) for r in rs], "q_r_jaccard": jacc,
    })
    p6 = (rf6.predict_proba(X6)[:, 1] >= float(rf6_obj.get("threshold", 0.5))).astype(int)
    print(f"ROBUSTNESS_PROBE (8 length-matched): V4_acc={(p4==ys).mean()*100:.1f}% (preds={p4.tolist()}) | V6_acc={(p6==ys).mean()*100:.1f}% (preds={p6.tolist()}) | gt={ys.tolist()}")

    # 3. Generate 300-DPI consolidated comparison chart + 5 confusion matrices
    res6 = json.loads((V6_REP / "part_a_v6_recovery_results.json").read_text(encoding="utf-8"))
    keys = ["frozen_standalone_sbert", "frozen_combined_sbert_rf", "standalone_rf_lex", "light_ft_standalone_sbert", "light_ft_combined_sbert_rf"]
    labels = ["Frozen SBERT", "Frozen SBERT+RF", "Standalone RF\n(Lexical Shortcut)", "Light-FT SBERT\n(113 Shared Fam)", "Light-FT SBERT+RF\n(113 Shared Fam)"]
    accs = [res6[k]["diag_test"]["accuracy"] * 100 for k in keys]
    f1s = [res6[k]["diag_test"]["macro_f1"] * 100 for k in keys]
    aucs = [res6[k]["diag_test"]["roc_auc"] * 100 for k in keys]

    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=300)
    x = np.arange(len(keys)); w = 0.25
    ax.bar(x - w, accs, w, label="Accuracy (%)")
    ax.bar(x, f1s, w, label="Macro F1 (%)")
    ax.bar(x + w, aucs, w, label="ROC-AUC (%)")
    ax.axhline(84.19, linestyle="--", color="red", alpha=0.7, label="V4 Template-Disjoint Benchmark (84.19%)")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.5); ax.set_ylim(0, 108); ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)
    ax.set_title("Pipeline 2 Part A — V6 Sensitivity & Shortcut Audit (n=251 Diagnostic Test)")
    plt.tight_layout(); plt.savefig(V6_REP / "part_a_v6_consolidated_300dpi.png", dpi=300); plt.close()

    # 5 Confusion Matrices in one 300-DPI grid
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.2), dpi=300)
    for ax, k, lbl in zip(axes, keys, labels):
        cm = np.array(res6[k]["diag_test"]["cm"])
        ax.imshow(cm, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > cm.max()/2 else "black", fontsize=11)
        ax.set_title(lbl.split("\n")[0], fontsize=9); ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    plt.tight_layout(); plt.savefig(V6_REP / "part_a_v6_5_confusion_matrices_300dpi.png", dpi=300); plt.close()
    print("PLOTS_SAVED_OK")


if __name__ == "__main__":
    main()
