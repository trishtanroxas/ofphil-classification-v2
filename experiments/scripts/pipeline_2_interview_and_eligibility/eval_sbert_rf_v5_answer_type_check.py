"""
OFPHIL — Pipeline 2 Stage 1: SBERT+RF V5 + rule-based answer-type check (hybrid).

V5 accepts many real answers paired with the wrong question (strict swap rejection 0.627). This script
adds the deterministic answer-type check in answer_type_check.py (question category inferred from the
question text; expected / conflicting answer cues) and combines it with V5 using a 3-input logistic
stacker:  [logit(V5 calibrated probability), expected_cue, conflicting_cue].

No retraining of SBERT or RF. The stacker and its threshold are fitted ONLY on the validation split plus
wrong-question pairs built from validation answers and validation questions. Test, EVAL40 and the test
swap sets are evaluation-only.

Acceptance rule (fixed before running, same style as V6): the hybrid replaces V5 only if, versus V5,
  (a) strict swap-test rejection on TEST answers rises by >= 0.15,
  (b) macro-F1 on the 290-row test split drops by no more than 0.01, and
  (c) macro-F1 on EVAL40 is not lower.
Note: the question-category regex was written from TRAIN questions; two EVAL40 questions ("What eye treatment ...",
"Anong eye procedure ...") were first routed to laterality and the laterality pattern was narrowed before this
script was run. The answer cues were not changed after looking at EVAL40.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import answer_type_check as atc  # noqa: E402

spec = importlib.util.spec_from_file_location("v6", HERE / "train_eval_sbert_rf_v6_2040.py")
v6 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v6)
v5 = v6.v5
OUT = v5.ROOT / "reports/pipeline_2/stage_01_interview_semantic_analysis/final_v5_2040_answer_type_check"
MODEL_DIR = v5.ROOT / "models/pipeline_2/stage_01_interview_semantic_analysis/answer_type_stacker_v5_2040"
for d in (OUT, MODEL_DIR):
    d.mkdir(parents=True, exist_ok=True)
SEED, LANGS = v5.SEED, v5.LANGS

# Natural, short patient answers (written for this check, not from the dataset). y=1 with the right question.
NATURAL = [
    ("Magkano ang kabuuang buwanang kita ng inyong pamilya?", "Nasa 8,500 pesos po kada buwan mula sa pagtitinda ng gulay ng asawa ko."),
    ("Aling mata po ang ooperahan?", "Yung kanan po."),
    ("Ilan po kayo sa bahay?", "Lima po kami, kasama na yung dalawang apo ko."),
    ("May trabaho po ba kayo ngayon?", "Wala na po, retirado na ako at maliit na pensyon lang."),
    ("Inuupahan po ba ninyo ang bahay o sarili ninyo?", "Nangungupahan po kami, 2,500 isang buwan."),
]


def natural_df():
    rows = []
    n = len(NATURAL)
    for i, (q, a) in enumerate(NATURAL):
        rows.append({"question": q, "encoded_response": a, "y_true": 1, "pair": "right_question", "language": "Filipino"})
        rows.append({"question": NATURAL[(i + 2) % n][0], "encoded_response": a, "y_true": 0, "pair": "wrong_question", "language": "Filipino"})
    d = pd.DataFrame(rows)
    d["case_id"] = [f"NAT_{i:02d}" for i in range(len(d))]
    return d


def rule_feats(df, use_label_category=False):
    out = []
    for r in df.itertuples():
        cat = getattr(r, "question_category", None) if use_label_category else None
        f = atc.answer_type_features(r.question, r.encoded_response if isinstance(r.encoded_response, str) else "", cat)
        out.append((f["expected_cue"], f["conflicting_cue"], f["category"]))
    return np.array([o[0] for o in out]), np.array([o[1] for o in out]), [o[2] for o in out]


def stack_X(p, exp, conf):
    return np.column_stack([v5.to_logit(p).ravel(), exp, conf])


def main():
    t0 = time.perf_counter()
    df = pd.read_csv(v5.DATA, encoding="utf-8-sig")
    eval40, _, sha_ok = v5.build_eval40()
    nb = df[df.encoded_response.notna()]
    va0, te_nb = nb[nb.split == "validation"], nb[nb.split == "test"]
    te_all = df[df.split == "test"]
    bank_va = va0[["question", "question_category", "language"]].drop_duplicates()
    bank_te = te_nb[["question", "question_category", "language"]].drop_duplicates()
    sw_va = v6.make_swaps(va0, bank_va, 1.0, SEED + 1)
    fit_df = pd.concat([va0, sw_va]).reset_index(drop=True)
    sw_te_strict = v6.make_swaps(te_nb, bank_te, 1.0, SEED + 2)
    sw_te_audit = v6.audit_swap_set(df)
    nat = natural_df()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    meta = json.loads((v5.SBERT_CKPT / "ofphil_v5_2040_meta.json").read_text())
    bundle = joblib.load(v5.RF_CKPT / "interview_rf_v5_2040.joblib")
    sc = v5.Scorer("V5", SentenceTransformer(str(v5.SBERT_CKPT), device=dev), bundle, meta["sbert_cosine_threshold"])
    thr5 = bundle["threshold"]

    sets = {"fit_val": fit_df, "test290": te_all, "eval40": eval40, "swap_strict": sw_te_strict, "swap_audit": sw_te_audit, "natural": nat}
    P, R = {}, {}
    for k, d in sets.items():
        _, p, blank, _ = sc.score(d)
        exp, conf, cat = rule_feats(d)
        P[k], R[k] = (p, blank), (exp, conf, cat)

    # category inference accuracy (where labels exist)
    # (swap rows keep the ANSWER's category in question_category, so they are scored against swap_question_category)
    cat_acc = {"validation_rows": round(float(np.mean([atc.infer_category(q) == c for q, c in zip(va0.question, va0.question_category)])), 4),
               "test290": round(float(np.mean([a == b for a, b in zip(R["test290"][2], te_all.question_category)])), 4),
               "test_strict_swaps": round(float(np.mean([a == b for a, b in zip(R["swap_strict"][2], sw_te_strict.swap_question_category)])), 4)}

    # fit stacker on validation + validation swaps (answered rows only)
    p, blank = P["fit_val"]
    y_fit = fit_df.response_relevance_score.astype(int).values
    m = ~blank
    st = LogisticRegression(C=1.0, max_iter=1000).fit(stack_X(p[m], R["fit_val"][0][m], R["fit_val"][1][m]), y_fit[m])
    ph_fit = st.predict_proba(stack_X(p[m], R["fit_val"][0][m], R["fit_val"][1][m]))[:, 1]
    thr_h = v5.best_val_threshold(y_fit[m], ph_fit)
    joblib.dump({"stacker": st, "threshold": thr_h, "inputs": ["logit(v5_rf_calibrated_prob)", "expected_cue", "conflicting_cue"],
                 "base": "sbert_v5_2040+rf_v5_2040", "rule_module": "answer_type_check.py"}, MODEL_DIR / "answer_type_stacker.joblib")

    def hybrid(k):
        p, blank = P[k]
        exp, conf, _ = R[k]
        h = st.predict_proba(stack_X(p, exp, conf))[:, 1]
        h[blank] = 0.0  # empty-response rule kept
        return h

    def veto(k):  # secondary diagnostic: V5 decision, but a conflicting cue forces IRRELEVANT
        p, _ = P[k]
        return np.where(R[k][1] == 1, 0.0, p)

    models = {"v5": (lambda k: P[k][0], thr5), "hybrid": (hybrid, thr_h), "v5_veto_rule": (veto, thr5)}
    y = {"test290": te_all.response_relevance_score.astype(int).values, "eval40": eval40.y_true.values}
    res = {}
    for name, (fn, thr) in models.items():
        pt, p40 = fn("test290"), fn("eval40")
        ps, pa, pn = fn("swap_strict"), fn("swap_audit"), fn("natural")
        r = {"threshold": round(float(thr), 4),
             "test290": v5.calc_metrics(y["test290"], pt, thr), "eval40": v5.calc_metrics(y["eval40"], p40, thr),
             "swap_strict_rejected": round(float((ps < thr).mean()), 4), "swap_audit_rejected": round(float((pa < thr).mean()), 4),
             "per_language_test_f1": {}, "swap_strict_rejected_by_language": {}, "eval40_acc_by_language": {},
             "natural": [{"q": q, "a": a, "pair": pr, "y": int(yy), "prob": round(float(pp), 3), "pred": int(pp >= thr)}
                         for q, a, pr, yy, pp in zip(nat.question, nat.encoded_response, nat.pair, nat.y_true, pn)]}
        for lang in LANGS:
            mt = (te_all.language == lang).values
            r["per_language_test_f1"][lang] = v5.calc_metrics(y["test290"][mt], pt[mt], thr)["macro_f1"]
            ms = (sw_te_strict.language == lang).values
            r["swap_strict_rejected_by_language"][lang] = round(float((ps[ms] < thr).mean()), 4)
            me = (eval40.language == lang).values
            r["eval40_acc_by_language"][lang] = round(float(((p40[me] >= thr).astype(int) == y["eval40"][me]).mean()), 4)
        cat = te_all.question_category.values
        r["test_acc_by_category"] = {c: round(float((((pt >= thr).astype(int)) == y["test290"])[cat == c].mean()), 4) for c in sorted(set(cat))}
        scat = sw_te_strict.question_category.values
        r["swap_strict_rejected_by_answer_category"] = {c: round(float((ps[scat == c] < thr).mean()), 4) for c in sorted(set(scat))}
        r["natural_right_accepted"] = int(sum(n["pred"] == 1 for n in r["natural"] if n["y"] == 1))
        r["natural_wrong_rejected"] = int(sum(n["pred"] == 0 for n in r["natural"] if n["y"] == 0))
        res[name] = r
    boot = v5.paired_bootstrap(y["test290"], P["test290"][0], thr5, hybrid("test290"), thr_h)
    rule = {"a_swap_gain": round(res["hybrid"]["swap_strict_rejected"] - res["v5"]["swap_strict_rejected"], 4),
            "b_test_f1_change": round(res["hybrid"]["test290"]["macro_f1"] - res["v5"]["test290"]["macro_f1"], 4),
            "c_eval40_f1_change": round(res["hybrid"]["eval40"]["macro_f1"] - res["v5"]["eval40"]["macro_f1"], 4)}
    rule["hybrid_accepted"] = bool(rule["a_swap_gain"] >= 0.15 and rule["b_test_f1_change"] >= -0.01 and rule["c_eval40_f1_change"] >= 0)

    out = {"data": {"fit_rows": int(m.sum()), "fit_swaps": len(sw_va), "test_strict_swaps": len(sw_te_strict),
                    "test_audit_swaps": len(sw_te_audit), "eval40_sha_ok": sha_ok},
           "question_category_inference_accuracy": cat_acc,
           "stacker_coefficients": dict(zip(["logit_v5", "expected_cue", "conflicting_cue"], np.round(st.coef_[0], 3).tolist())),
           "stacker_intercept": round(float(st.intercept_[0]), 3), "hybrid_threshold": round(float(thr_h), 4),
           "results": res, "bootstrap_test_macro_f1_hybrid_minus_v5": boot,
           "acceptance_rule": "hybrid accepted if strict swap rejection +>=0.15 AND test macro-F1 change >= -0.01 AND EVAL40 macro-F1 change >= 0",
           "acceptance": rule, "elapsed_s": round(time.perf_counter() - t0, 1)}
    (OUT / "answer_type_check_metrics.json").write_text(json.dumps(out, indent=2, default=str, ensure_ascii=False), encoding="utf-8")
    print("cat acc", cat_acc, "| stacker", out["stacker_coefficients"], out["stacker_intercept"], "thr", out["hybrid_threshold"])
    for k, r in res.items():
        print(f"{k:<13} test acc {r['test290']['accuracy']} F1 {r['test290']['macro_f1']} | EVAL40 acc {r['eval40']['accuracy']} F1 {r['eval40']['macro_f1']} "
              f"| swap rej strict {r['swap_strict_rejected']} audit {r['swap_audit_rejected']} | natural right {r['natural_right_accepted']}/5 wrong-rejected {r['natural_wrong_rejected']}/5")
        print("     lang F1", r["per_language_test_f1"], "swap by lang", r["swap_strict_rejected_by_language"], "E40 by lang", r["eval40_acc_by_language"])
        print("     test acc by cat", r["test_acc_by_category"])
        print("     swap rej by answer cat", r["swap_strict_rejected_by_answer_category"])
    for n in res["hybrid"]["natural"]:
        print("   NAT", n["pair"], n["y"], "v5", next(x["prob"] for x in res["v5"]["natural"] if x["q"] == n["q"] and x["a"] == n["a"]), "hyb", n["prob"], n["pred"], "|", n["a"][:45])
    print("bootstrap", boot)
    print("rule", rule, "| elapsed", out["elapsed_s"])


if __name__ == "__main__":
    main()
