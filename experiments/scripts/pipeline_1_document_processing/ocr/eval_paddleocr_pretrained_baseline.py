"""
Baseline evaluation of pretrained en_PP-OCRv5_mobile_rec on:
1) Exact 200-sample TrOCR printed benchmark (apples-to-apples comparison)
2) Full untouched test split (n=1,481 printed crops)
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from paddleocr import TextRecognition

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_1_paddleocr_printed"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed"
TROCR_BENCH_CSV = ROOT / "experiments/reports/pipeline_1_document_processing/trocr_printed_final_opt/printed_final_opt_predictions.csv"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def norm_raw(s: str) -> str:
    return " ".join(str(s or "").strip().split())


def norm_eval(s: str) -> str:
    s = norm_raw(s).lower()
    s = re.sub(r"[^a-z0-9\s]", "", s)
    return " ".join(s.split())


def edit_dist(ref: list, hyp: list) -> int:
    m, n = len(ref), len(hyp)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            tmp = dp[j]
            if ref[i - 1] == hyp[j - 1]:
                dp[j] = prev
            else:
                dp[j] = 1 + min(prev, dp[j], dp[j - 1])
            prev = tmp
    return dp[n]


def compute_metrics(refs: List[str], hyps: List[str]) -> Dict[str, float]:
    c_dist = c_len = w_dist = w_len = exact = norm_exact = 0
    nc_dist = nc_len = nw_dist = nw_len = 0
    n = 0
    for r, h in zip(refs, hyps):
        r0, h0 = norm_raw(r), norm_raw(h)
        if not r0:
            continue
        n += 1
        c_dist += edit_dist(list(r0), list(h0)); c_len += len(r0)
        rw, hw = r0.split(), h0.split()
        w_dist += edit_dist(rw, hw); w_len += max(1, len(rw))
        if r0 == h0:
            exact += 1
        rn, hn = norm_eval(r0), norm_eval(h0)
        nc_dist += edit_dist(list(rn), list(hn)); nc_len += max(1, len(rn))
        rnw, hnw = rn.split(), hn.split()
        nw_dist += edit_dist(rnw, hnw); nw_len += max(1, len(rnw))
        if rn == hn:
            norm_exact += 1
    cer = c_dist / max(1, c_len)
    wer = w_dist / max(1, w_len)
    ncer = nc_dist / max(1, nc_len)
    nwer = nw_dist / max(1, nw_len)
    return {
        "n": n,
        "cer": round(cer, 4),
        "wer": round(wer, 4),
        "char_accuracy": round(max(0.0, 1.0 - cer), 4),
        "norm_cer": round(ncer, 4),
        "norm_wer": round(nwer, 4),
        "norm_char_accuracy": round(max(0.0, 1.0 - ncer), 4),
        "exact_match_acc": round(exact / max(1, n), 4),
        "norm_exact_match_acc": round(norm_exact / max(1, n), 4),
    }


def predict_batch(rec_model: TextRecognition, img_paths: List[str], batch_size: int = 16) -> Tuple[List[str], List[float]]:
    preds: List[str] = []
    lats_ms: List[float] = []
    for i in range(0, len(img_paths), batch_size):
        chunk = img_paths[i : i + batch_size]
        t0 = time.perf_counter()
        outs = rec_model.predict(input=chunk, batch_size=len(chunk))
        dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(chunk))
        for o in outs:
            txt = o.get("rec_text", "") if isinstance(o, dict) else str(o)
            preds.append(norm_raw(txt))
            lats_ms.append(dt_ms)
    return preds, lats_ms


def main() -> None:
    print("Loading pretrained en_PP-OCRv5_mobile_rec on GPU...")
    rec = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", device="gpu:0")

    df_man = pd.read_csv(DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")

    # 1. Exact 200-sample TrOCR benchmark comparison (val samples matching file_name + gt)
    df_trocr = pd.read_csv(TROCR_BENCH_CSV, dtype=str).fillna("")
    df_val = df_man[df_man["split"] == "val"].copy()
    val_lookup = {}
    for _, r in df_val.iterrows():
        key = (r["file_name"].strip(), norm_raw(r["text"]))
        if key not in val_lookup:
            val_lookup[key] = str(DATA_DIR / r["crop_rel_path"])

    bench_paths, bench_gt, bench_trocr = [], [], []
    for _, r in df_trocr.iterrows():
        key = (r["file_name"].strip(), norm_raw(r["gt"]))
        if key in val_lookup:
            bench_paths.append(val_lookup[key])
            bench_gt.append(norm_raw(r["gt"]))
            bench_trocr.append(norm_raw(r["C2_native_beam4_96"]))

    print(f"Matched {len(bench_paths)}/200 exact TrOCR benchmark crops.")
    paddle_bench_preds, paddle_bench_lats = predict_batch(rec, bench_paths, batch_size=16)
    m_trocr_200 = compute_metrics(bench_gt, bench_trocr)
    m_paddle_200 = compute_metrics(bench_gt, paddle_bench_preds)
    m_paddle_200["avg_latency_ms"] = round(float(np.mean(paddle_bench_lats)), 2)

    # 2. Full untouched test split (n=1,481)
    df_test = df_man[df_man["split"] == "test"].reset_index(drop=True)
    test_paths = [str(DATA_DIR / p) for p in df_test["crop_rel_path"]]
    test_gt = [norm_raw(t) for t in df_test["text"]]
    test_preds, test_lats = predict_batch(rec, test_paths, batch_size=16)
    m_paddle_test = compute_metrics(test_gt, test_preds)
    m_paddle_test["avg_latency_ms"] = round(float(np.mean(test_lats)), 2)

    # Per-category on test
    per_cat = {}
    for cat, g in df_test.groupby("doc_category"):
        idx = g.index.to_list()
        per_cat[cat] = compute_metrics([test_gt[i] for i in idx], [test_preds[i] for i in idx])
    m_paddle_test["per_category"] = per_cat

    out = {
        "model": "en_PP-OCRv5_mobile_rec (pretrained)",
        "identical_trocr_benchmark": {
            "matched_samples": len(bench_paths),
            "trocr_printed_C2": m_trocr_200,
            "paddleocr_pretrained": m_paddle_200,
        },
        "untouched_test_full": m_paddle_test,
    }
    (REPORT_DIR / "paddleocr_pretrained_baseline.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    df_test_out = df_test[["crop_rel_path", "file_name", "doc_category", "authenticity", "text"]].copy()
    df_test_out["pretrained_pred"] = test_preds
    df_test_out["pretrained_latency_ms"] = np.round(test_lats, 2)
    df_test_out.to_csv(REPORT_DIR / "pretrained_test_predictions.csv", index=False)

    print("=== IDENTICAL BENCHMARK COMPARISON ===")
    print("TrOCR Printed C2:   ", json.dumps(m_trocr_200))
    print("PaddleOCR Pretrained:", json.dumps(m_paddle_200))
    print("\n=== UNTOUCHED TEST (n=%d) ===" % len(df_test))
    print(json.dumps({k: v for k, v in m_paddle_test.items() if k != "per_category"}, indent=2))


if __name__ == "__main__":
    main()
