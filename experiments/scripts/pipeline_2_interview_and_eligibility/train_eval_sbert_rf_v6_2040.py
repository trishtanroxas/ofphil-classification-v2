"""
OFPHIL — Pipeline 2 Stage 1: SBERT v6 + RF v6 = V5 protocol + wrong-question hard negatives.

The V5 audit showed the model accepts ~45% of real answers paired with the wrong question.
V6 adds "swapped" negatives: a RELEVANT answer paired with a question from an unrelated category
(same language, same split), labelled IRRELEVANT. They are built separately inside the train split
(for training) and the validation split (for epoch/threshold/config selection). The test split and
EVAL40 are never touched.

Related categories are never swapped with each other (the answer could legitimately fit):
household_size<->number_of_dependents, employment_status<->monthly_family_income,
monthly_household_expenses<->monthly_utility_expenses, medical_procedure<->laterality.

Acceptance rule (fixed before training): V6 replaces V5 only if, versus V5,
  (a) strict swap-test rejection rate on TEST answers rises by >= 0.15,
  (b) RF macro-F1 on the 290-row test split drops by no more than 0.01, and
  (c) RF macro-F1 on EVAL40 is not lower.
"""
from __future__ import annotations

import importlib.util
import json
import time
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
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("v5", HERE / "train_eval_sbert_rf_v5_2040.py")
v5 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v5)
ST1 = v5.ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis"
SBERT_V6, RF_V6 = ST1 / "sbert_v6_2040", ST1 / "rf_v6_2040"
OUT = v5.ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_v6_2040"
FIG = OUT / "figures"
for d in (SBERT_V6, RF_V6, OUT, FIG):
    d.mkdir(parents=True, exist_ok=True)
SEED, SEM, LANGS = 42, v5.SEM, v5.LANGS
SWAP_RATIO = 0.5  # one swapped negative for half of the RELEVANT answers in a split
RELATED = [{"household_size", "number_of_dependents"}, {"employment_status", "monthly_family_income"},
           {"monthly_household_expenses", "monthly_utility_expenses"}, {"medical_procedure", "laterality"}]


def related(a, b):
    return a == b or any({a, b} <= s for s in RELATED)


def make_swaps(split_df: pd.DataFrame, bank: pd.DataFrame, ratio: float, seed: int, strict: bool = True) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rel = split_df[split_df.relevance_status == "RELEVANT"]
    rel = rel.sample(frac=ratio, random_state=seed) if ratio < 1 else rel
    rows = []
    for _, r in rel.iterrows():
        cand = bank[(bank.language == r.language) & ~bank.question_category.map(
            lambda c: related(c, r.question_category) if strict else c == r.question_category)]
        q = cand.iloc[int(rng.integers(len(cand)))]
        new = r.copy()
        new["question"], new["swap_question_category"] = q.question, q.question_category
        new["response_relevance_score"], new["relevance_status"] = 0, "IRRELEVANT"
        new["case_id"] = f"{r.case_id}_SWAP"
        rows.append(new)
    return pd.DataFrame(rows)


def audit_swap_set(df: pd.DataFrame) -> pd.DataFrame:
    """Exactly the swap set used in audit_sbert_rf_v5_2040.py (non-strict: any other category)."""
    rng = np.random.default_rng(SEED)
    te = df[(df.split == "test") & df.encoded_response.notna()]
    rel = te[te.relevance_status == "RELEVANT"]
    bank = df[["question", "question_category", "language"]].drop_duplicates()
    s = rel.copy()
    s["question"] = [bank[(bank.language == l) & (bank.question_category != c)].question.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
                     for l, c in zip(rel.language, rel.question_category)]
    s["response_relevance_score"] = 0
    return s


def main() -> None:
    t0 = time.perf_counter()
    df = pd.read_csv(v5.DATA, encoding="utf-8-sig")
    eval40, _, sha_ok = v5.build_eval40()
    nb = df[df.encoded_response.notna()]
    tr0, va0, te_nb = nb[nb.split == "train"], nb[nb.split == "validation"], nb[nb.split == "test"]
    te_all = df[df.split == "test"]

    bank_tr = tr0[["question", "question_category", "language"]].drop_duplicates()
    bank_va = va0[["question", "question_category", "language"]].drop_duplicates()
    bank_te = te_nb[["question", "question_category", "language"]].drop_duplicates()
    sw_tr = make_swaps(tr0, bank_tr, SWAP_RATIO, SEED)
    sw_va = make_swaps(va0, bank_va, SWAP_RATIO, SEED + 1)
    tr = pd.concat([tr0, sw_tr]).reset_index(drop=True)
    va = pd.concat([va0, sw_va]).reset_index(drop=True)
    # test-side swap sets (evaluation only): strict (unrelated categories, test questions) + the audit set
    sw_te_strict = make_swaps(te_nb, bank_te, 1.0, SEED + 2)
    sw_te_audit = audit_swap_set(df)
    assert not set(sw_tr.patient_group_id) & set(te_nb.patient_group_id)
    data_info = {"train_rows": len(tr0), "train_swaps": len(sw_tr), "val_rows": len(va0), "val_swaps": len(sw_va),
                 "train_relevant_share_after": round(float(tr.response_relevance_score.mean()), 3),
                 "test_strict_swaps": len(sw_te_strict), "test_audit_swaps": len(sw_te_audit), "eval40_sha_ok": sha_ok}
    print("data", data_info, flush=True)

    # SBERT v6
    sbert, hist, best_ep, sbert_thr = v5.finetune_sbert(tr, va, 8, 2, SBERT_V6, "v6")
    pd.DataFrame(hist).to_csv(OUT / "sbert_v6_training_history.csv", index=False)

    # OOF features on augmented train (swap rows grouped with their source patient)
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    oof = pd.DataFrame(index=tr.index, columns=SEM, dtype=float)
    for k, (itr, iva) in enumerate(sgkf.split(tr, tr.response_relevance_score, tr.patient_group_id)):
        fm, _, _, _ = v5.finetune_sbert(tr.iloc[itr], tr.iloc[iva], 5, 2, None, f"oof{k+1}")
        oof.loc[tr.iloc[iva].index] = v5.encode_scalars(fm, tr.iloc[iva])[0]
        del fm; torch.cuda.empty_cache()
    y_tr, y_va = tr.response_relevance_score.astype(int).values, va.response_relevance_score.astype(int).values
    va_sc, _ = v5.encode_scalars(sbert, va)
    grid = []
    for md in (4, 6, 8):
        for msl in (5, 10, 20):
            rf = RandomForestClassifier(n_estimators=400, max_depth=md, min_samples_leaf=msl, max_features="sqrt",
                                        class_weight="balanced", random_state=SEED, n_jobs=-1).fit(oof[SEM], y_tr)
            p = rf.predict_proba(va_sc[SEM])[:, 1]
            th = v5.best_val_threshold(y_va, p)
            grid.append({"max_depth": md, "min_samples_leaf": msl, "val_macro_f1": round(float(f1_score(y_va, (p >= th).astype(int), average="macro")), 4)})
    best = max(grid, key=lambda g: g["val_macro_f1"])
    cfg = {"feature_set": "semantic_only", "max_depth": best["max_depth"], "min_samples_leaf": best["min_samples_leaf"],
           "training_augmentation": f"wrong-question negatives, ratio {SWAP_RATIO}"}
    params = dict(n_estimators=400, max_depth=cfg["max_depth"], min_samples_leaf=cfg["min_samples_leaf"], max_features="sqrt",
                  class_weight="balanced", random_state=SEED, n_jobs=-1)
    in_oof = np.zeros(len(y_tr))
    for itr, iva in sgkf.split(oof, y_tr, tr.patient_group_id):
        in_oof[iva] = RandomForestClassifier(**params).fit(oof[SEM].iloc[itr], y_tr[itr]).predict_proba(oof[SEM].iloc[iva])[:, 1]
    cal = LogisticRegression(C=1.0, max_iter=1000).fit(v5.to_logit(in_oof), y_tr)
    rf6 = RandomForestClassifier(**params).fit(oof[SEM], y_tr)
    rf_thr = v5.best_val_threshold(y_va, cal.predict_proba(v5.to_logit(rf6.predict_proba(va_sc[SEM])[:, 1]))[:, 1])
    bundle = {"rf_model": rf6, "calibrator": cal, "config": cfg, "feature_names": SEM, "threshold": rf_thr}
    joblib.dump(bundle, RF_V6 / "interview_rf_v6_2040.joblib")
    (SBERT_V6 / "ofphil_v6_2040_meta.json").write_text(json.dumps(
        {"sbert_cosine_threshold": round(sbert_thr, 4), "best_epoch": best_ep, "base_model": v5.MODEL_NAME, "dataset": v5.DATA.name,
         "training_augmentation": cfg["training_augmentation"], "empty_response_rule": "blank response -> IRRELEVANT (probability 0.0)"}, indent=2), encoding="utf-8")
    print("trained", round(time.perf_counter() - t0), "s", flush=True)

    # Evaluate V5 vs V6
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    v5meta = json.loads((v5.SBERT_CKPT / "ofphil_v5_2040_meta.json").read_text())
    sc = {"v5": v5.Scorer("V5", SentenceTransformer(str(v5.SBERT_CKPT), device=dev), joblib.load(v5.RF_CKPT / "interview_rf_v5_2040.joblib"), v5meta["sbert_cosine_threshold"]),
          "v6": v5.Scorer("V6", sbert, bundle, sbert_thr)}
    y_all = te_all.response_relevance_score.astype(int).values
    res, cache = {}, {}
    for k, s in sc.items():
        thr = s.b["threshold"]
        _, p, blank, _ = s.score(te_all)
        _, p40, _, _ = s.score(eval40)
        _, ps, _, _ = s.score(sw_te_strict)
        _, pa, _, _ = s.score(sw_te_audit)
        cache[k] = {"p": p, "p40": p40}
        r = {"rf_threshold": thr, "rf_config": s.b["config"],
             "test_full_290": v5.calc_metrics(y_all, p, thr), "test_answered": v5.calc_metrics(y_all[~blank], p[~blank], thr),
             "eval40": v5.calc_metrics(eval40.y_true, p40, thr),
             "swap_strict_rejected": round(float((ps < thr).mean()), 4), "swap_audit_rejected": round(float((pa < thr).mean()), 4),
             "per_language_test": {}, "swap_strict_rejected_by_language": {}, "eval40_by_language": {}}
        for lang in LANGS:
            m = (te_all.language == lang).values
            r["per_language_test"][lang] = v5.calc_metrics(y_all[m], p[m], thr)
            ms = (sw_te_strict.language == lang).values
            r["swap_strict_rejected_by_language"][lang] = round(float((ps[ms] < thr).mean()), 4)
            me = (eval40.language == lang).values
            r["eval40_by_language"][lang] = round(float(((p40[me] >= thr).astype(int) == eval40.y_true.values[me]).mean()), 4)
        cat = te_all.question_category.values
        r["test_accuracy_by_question_category"] = {c: round(float((((p >= thr).astype(int)) == y_all)[cat == c].mean()), 4) for c in sorted(set(cat))}
        res[k] = r
    boot = v5.paired_bootstrap(y_all, cache["v5"]["p"], res["v5"]["rf_threshold"], cache["v6"]["p"], res["v6"]["rf_threshold"])
    rule = {"a_swap_gain": round(res["v6"]["swap_strict_rejected"] - res["v5"]["swap_strict_rejected"], 4),
            "b_test_f1_change": round(res["v6"]["test_full_290"]["macro_f1"] - res["v5"]["test_full_290"]["macro_f1"], 4),
            "c_eval40_f1_change": round(res["v6"]["eval40"]["macro_f1"] - res["v5"]["eval40"]["macro_f1"], 4)}
    rule["v6_accepted"] = bool(rule["a_swap_gain"] >= 0.15 and rule["b_test_f1_change"] >= -0.01 and rule["c_eval40_f1_change"] >= 0)

    # figure: V5 vs V6 on the three checks
    fig, ax = plt.subplots(figsize=(8, 4), dpi=300)
    groups = ["Test macro-F1\n(n=290)", "EVAL40 macro-F1\n(n=40)", "Wrong-question pairs\nrejected (strict)", "Wrong-question pairs\nrejected (audit set)"]
    vals = {k: [res[k]["test_full_290"]["macro_f1"], res[k]["eval40"]["macro_f1"], res[k]["swap_strict_rejected"], res[k]["swap_audit_rejected"]] for k in res}
    x = np.arange(len(groups))
    for off, k, col in ((-0.19, "v5", "#6b7280"), (0.19, "v6", "#2563eb")):
        bars = ax.bar(x + off, vals[k], 0.36, color=col, label=k.upper())
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"{b.get_height():.2f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=8); ax.set_ylim(0, 1.1); ax.legend(); ax.grid(axis="y", alpha=0.3)
    ax.set_title("SBERT+RF V5 vs V6 (wrong-question negatives)")
    fig.tight_layout(); fig.savefig(FIG / "01_v5_vs_v6_summary.png", dpi=300, facecolor="white"); plt.close(fig)

    out = {"data": data_info, "sbert_v6_best_epoch": best_ep, "sbert_v6_threshold": round(sbert_thr, 4), "sbert_v6_history": hist,
           "rf_v6_grid": grid, "rf_v6_config": cfg, "v5": res["v5"], "v6": res["v6"], "bootstrap_test_macro_f1_v6_minus_v5": boot,
           "acceptance_rule": "V6 accepted if strict swap rejection +>=0.15 AND test macro-F1 change >= -0.01 AND EVAL40 macro-F1 change >= 0",
           "acceptance": rule, "elapsed_s": round(time.perf_counter() - t0, 1)}
    (OUT / "v6_2040_evaluation_metrics.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print("=" * 70)
    for k in ("v5", "v6"):
        r = res[k]
        print(f"{k.upper()} test290 acc {r['test_full_290']['accuracy']} F1 {r['test_full_290']['macro_f1']} AUC {r['test_full_290']['roc_auc']} | "
              f"EVAL40 acc {r['eval40']['accuracy']} F1 {r['eval40']['macro_f1']} | swap rejected strict {r['swap_strict_rejected']} audit {r['swap_audit_rejected']}")
        print("    per-lang F1", {l: r["per_language_test"][l]["macro_f1"] for l in LANGS}, "swap by lang", r["swap_strict_rejected_by_language"],
              "EVAL40 by lang", r["eval40_by_language"])
        print("    by category", r["test_accuracy_by_question_category"])
    print("bootstrap", boot)
    print("rule", rule, "| elapsed", out["elapsed_s"])


if __name__ == "__main__":
    main()
