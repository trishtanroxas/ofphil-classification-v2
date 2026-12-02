"""
Evaluate Pretrained en_PP-OCRv5_mobile_rec baseline on:
1. Exact 200-sample TrOCR Printed Benchmark (identical samples, identical normalization)
2. Full untouched Test Set (n=1,481 printed crops)
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import List, Tuple

import numpy as np
import pandas as pd
from paddleocr import TextRecognition

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_1_paddleocr_printed"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed"
TROCR_BENCH_CSV = ROOT / "experiments/reports/pipeline_1_document_processing/trocr_printed_final_opt/printed_final_opt_predictions.csv"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_ocr_text(s: str) -> str:
    return " ".join(str(s or "").strip().split())


def normalize_casefold(s: str) -> str:
    return " ".join(str(s or "").strip().lower().split())


def edit_distance(a: list, b: list) -> int:
    m, n = len(a), len(b)
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        curr = [i] + [0] * n
        ai = a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[n]


def compute_metrics(refs: List[str], hyps: List[str]) -> dict:
    tot_c = tot_cd = tot_nc = tot_ncd = tot_w = tot_wd = exact = norm_exact = n = 0
    for r, h in zip(refs, hyps):
        rs, hs = normalize_ocr_text(r), normalize_ocr_text(h)
        if not rs:
            continue
        n += 1
        rn, hn = normalize_casefold(rs), normalize_casefold(hs)
        if rs == hs:
            exact += 1
        if rn == hn:
            norm_exact += 1
        tot_c += len(rs)
        tot_cd += edit_distance(list(rs), list(hs))
        tot_nc += len(rn)
        tot_ncd += edit_distance(list(rn), list(hn))
        rw, hw = rn.split(), hn.split()
        tot_w += len(rw)
        tot_wd += edit_distance(rw, hw)
    cer = tot_cd / max(1, tot_c)
    norm_cer = tot_ncd / max(1, tot_nc)
    wer = tot_wd / max(1, tot_w)
    return {
        "n": n,
        "cer": round(cer, 4),
        "norm_cer": round(norm_cer, 4),
        "wer": round(wer, 4),
        "char_acc": round(max(0.0, 1.0 - cer), 4),
        "norm_char_acc": round(max(0.0, 1.0 - norm_cer), 4),
        "exact_match": round(exact / max(1, n), 4),
        "norm_exact_match": round(norm_exact / max(1, n), 4),
    }


def eval_split(model: TextRecognition, df_sub: pd.DataFrame, label: str) -> Tuple[dict, pd.DataFrame]:
    preds, lats = [], []
    for _, row in df_sub.iterrows():
        img_p = str(DATA_DIR / row["crop_rel_path"])
        t0 = time.perf_counter()
        out = model.predict(input=img_p, batch_size=1)
        lats.append((time.perf_counter() - t0) * 1000.0)
        txt = ""
        if out and isinstance(out, list) and isinstance(out[0], dict):
            txt = str(out[0].get("rec_text", ""))
        elif out and hasattr(out[0], "get"):
            txt = str(out[0].get("rec_text", ""))
        preds.append(txt)
    m = compute_metrics(df_sub["text"].tolist(), preds)
    m["avg_latency_ms"] = round(float(np.mean(lats)), 2)
    m["p95_latency_ms"] = round(float(np.percentile(lats, 95)), 2)
    df_out = df_sub.copy()
    df_out["pred_pretrained"] = preds
    df_out["latency_ms"] = np.round(lats, 2)
    print(f"[{label}] {json.dumps(m)}")
    return m, df_out


def main() -> None:
    print("Loading official pretrained en_PP-OCRv5_mobile_rec on GPU...")
    model = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", device="gpu:0")

    df_man = pd.read_csv(DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_val = df_man[df_man["split"] == "val"].reset_index(drop=True)
    df_test = df_man[df_man["split"] == "test"].reset_index(drop=True)

    # 1. Exact 200-sample TrOCR benchmark comparison (val[:200] matched by file_name + gt)
    df_trocr = pd.read_csv(TROCR_BENCH_CSV, dtype=str).fillna("")
    trocr_m = compute_metrics(df_trocr["gt"].tolist(), df_trocr["C2_native_beam4_96"].tolist())
    print(f"[TrOCR Printed C2_native_beam4_96 (n=200)] {json.dumps(trocr_m)}")

    # Match exact 200 val crops
    val_lookup = {}
    for idx, r in df_val.iterrows():
        key = (r["file_name"].strip(), normalize_ocr_text(r["text"]))
        val_lookup.setdefault(key, []).append(idx)

    matched_indices = []
    for _, r in df_trocr.iterrows():
        key = (r["file_name"].strip(), normalize_ocr_text(r["gt"]))
        if key in val_lookup and val_lookup[key]:
            matched_indices.append(val_lookup[key].pop(0))
    df_bench200 = df_val.iloc[matched_indices].reset_index(drop=True)
    print(f"Matched {len(df_bench200)} / {len(df_trocr)} exact crops from 200-sample TrOCR benchmark.")

    m_bench200, df_bench200_out = eval_split(model, df_bench200, "PaddleOCR Pretrained (Bench200)")
    m_test, df_test_out = eval_split(model, df_test, "PaddleOCR Pretrained (Untouched Test)")

    df_bench200_out.to_csv(REPORT_DIR / "baseline_pretrained_bench200_predictions.csv", index=False)
    df_test_out.to_csv(REPORT_DIR / "baseline_pretrained_test_predictions.csv", index=False)

    summary = {
        "model_name": "en_PP-OCRv5_mobile_rec (pretrained)",
        "trocr_printed_baseline_bench200": trocr_m,
        "paddleocr_pretrained_bench200": m_bench200,
        "paddleocr_pretrained_untouched_test": m_test,
    }
    (REPORT_DIR / "baseline_pretrained_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Saved baseline_pretrained_metrics.json")


if __name__ == "__main__":
    main()
