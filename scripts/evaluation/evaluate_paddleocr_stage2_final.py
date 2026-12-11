"""Evaluate Stage 2 PaddleOCR predictions (CSV) with aggregate Levenshtein metrics & 300-DPI charts.

Computes:
- Raw CER, Normalized CER, Raw WER, Normalized WER
- Raw Character Accuracy, Normalized Character Accuracy, Exact Match Accuracy
- Character Substitutions, Insertions, and Deletions
- Printed vs. Handwritten breakdown and Per-Document-Category breakdown
- Exports CSV, JSON, and 300-DPI publication charts.
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def normalize_text(s: str) -> str:
    """Official OFPHIL OCR normalization: Unicode NFC, lowercase, collapse whitespace, keep punctuation."""
    s = unicodedata.normalize("NFC", str(s or "")).lower().strip()
    return re.sub(r"\s+", " ", s)


def levenshtein_ops(ref_seq, hyp_seq):
    """Return (distance, substitutions, insertions, deletions)."""
    n, m = len(ref_seq), len(hyp_seq)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        ri = ref_seq[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ri == hyp_seq[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)

    # Backtrace S/I/D
    i, j = n, m
    subs = ins = dels = 0
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + (0 if ref_seq[i - 1] == hyp_seq[j - 1] else 1):
            if ref_seq[i - 1] != hyp_seq[j - 1]:
                subs += 1
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            dels += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return dp[n][m], subs, ins, dels


def compute_subset_metrics(df: pd.DataFrame, gt_col: str, pred_col: str) -> dict:
    raw_c_err = raw_c_ref = raw_w_err = raw_w_ref = 0
    norm_c_err = norm_c_ref = norm_w_err = norm_w_ref = 0
    c_sub = c_ins = c_del = 0
    raw_em = norm_em = 0

    for gt, pr in zip(df[gt_col], df[pred_col]):
        r_gt = re.sub(r"\s+", " ", str(gt or "").strip())
        r_pr = re.sub(r"\s+", " ", str(pr or "").strip())
        d_c, s, i, d = levenshtein_ops(r_gt, r_pr)
        raw_c_err += d_c
        raw_c_ref += max(len(r_gt), 1)
        c_sub += s
        c_ins += i
        c_del += d
        d_w, _, _, _ = levenshtein_ops(r_gt.split(), r_pr.split())
        raw_w_err += d_w
        raw_w_ref += max(len(r_gt.split()), 1)
        if r_gt == r_pr:
            raw_em += 1

        n_gt, n_pr = normalize_text(r_gt), normalize_text(r_pr)
        nd_c, _, _, _ = levenshtein_ops(n_gt, n_pr)
        norm_c_err += nd_c
        norm_c_ref += max(len(n_gt), 1)
        nd_w, _, _, _ = levenshtein_ops(n_gt.split(), n_pr.split())
        norm_w_err += nd_w
        norm_w_ref += max(len(n_gt.split()), 1)
        if n_gt == n_pr:
            norm_em += 1

    n = len(df)
    raw_cer = raw_c_err / max(raw_c_ref, 1)
    norm_cer = norm_c_err / max(norm_c_ref, 1)
    raw_wer = raw_w_err / max(raw_w_ref, 1)
    norm_wer = norm_w_err / max(norm_w_ref, 1)
    return {
        "n": int(n),
        "raw_cer": round(raw_cer, 4),
        "norm_cer": round(norm_cer, 4),
        "raw_char_accuracy": round(1.0 - raw_cer, 4),
        "norm_char_accuracy": round(1.0 - norm_cer, 4),
        "raw_wer": round(raw_wer, 4),
        "norm_wer": round(norm_wer, 4),
        "raw_exact_match": round(raw_em / max(n, 1), 4),
        "norm_exact_match": round(norm_em / max(n, 1), 4),
        "char_substitutions": int(c_sub),
        "char_insertions": int(c_ins),
        "char_deletions": int(c_del),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Stage 2 PaddleOCR predictions & generate 300-DPI charts.")
    parser.add_argument(
        "--predictions-csv",
        type=Path,
        default=Path("models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/evaluation/PaddleOCR_test.csv"),
    )
    parser.add_argument("--gt-col", type=str, default="text")
    parser.add_argument("--pred-col", type=str, default="prediction")
    parser.add_argument("--output-dir", type=Path, default=Path("reports/pipeline_1/stage_02_text_recognition/stage2_final_eval"))
    args = parser.parse_args()

    df = pd.read_csv(args.predictions_csv, keep_default_na=False)
    gt_col = args.gt_col if args.gt_col in df.columns else ("ground_truth" if "ground_truth" in df.columns else df.columns[2])
    pred_col = args.pred_col if args.pred_col in df.columns else ("predicted_text" if "predicted_text" in df.columns else df.columns[3])

    rows = [{"scope": "overall", "group": "all", **compute_subset_metrics(df, gt_col, pred_col)}]
    if "modality" in df.columns:
        for mod, g in df.groupby("modality"):
            rows.append({"scope": "modality", "group": str(mod), **compute_subset_metrics(g, gt_col, pred_col)})
    if "doc_category" in df.columns:
        for cat, g in df.groupby("doc_category"):
            rows.append({"scope": "doc_category", "group": str(cat), **compute_subset_metrics(g, gt_col, pred_col)})

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_df = pd.DataFrame(rows)
    out_df.to_csv(args.output_dir / "stage2_ocr_metrics.csv", index=False)
    (args.output_dir / "stage2_ocr_metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    # 300-DPI bar chart: Raw vs Normalized Char Accuracy by category & modality
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=300)
    labels = [f"{r['group']} (n={r['n']})" for r in rows]
    raw_vals = [r["raw_char_accuracy"] * 100 for r in rows]
    norm_vals = [r["norm_char_accuracy"] * 100 for r in rows]
    x = range(len(labels))
    ax.bar([i - 0.18 for i in x], raw_vals, width=0.36, label="Raw Char Acc (%)", color="#1E3A8A")
    ax.bar([i + 0.18 for i in x], norm_vals, width=0.36, label="Normalized Char Acc (%)", color="#0B6B3A")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Character Accuracy (%)")
    ax.set_title("OFPHIL Stage 2 PaddleOCR — Character Accuracy (Raw vs. Normalized)")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(args.output_dir / "stage2_ocr_char_accuracy_300dpi.png", dpi=300)
    plt.close(fig)

    print(out_df[["scope", "group", "n", "raw_cer", "norm_cer", "raw_char_accuracy", "norm_char_accuracy", "norm_exact_match"]].to_string(index=False))
    print(f"\nSaved metrics & 300-DPI chart to: {args.output_dir}")


if __name__ == "__main__":
    main()
