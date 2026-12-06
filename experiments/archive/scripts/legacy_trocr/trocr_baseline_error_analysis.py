"""
Pipeline 1 — TrOCR Baseline Validation Evaluation & Character-Level Error Analysis.
- Strictly validation-only (held-out test sets untouched).
- Zero retraining; preserves all original datasets, manifests, and checkpoints.
- Computes both raw (NFC + whitespace) and normalized (case-insensitive + punctuation-normalized)
  CER, Character Accuracy, WER, Exact-Match, Substitutions, Deletions, Insertions,
  top substitution pairs, sequence-length truncation audit (>64 tokens), and worst samples.
"""
from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
import yaml
from PIL import Image, ImageOps
from transformers import TrOCRProcessor, VisionEncoderDecoderModel

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
from trocr_common import load_verified_ocr_crops, split_by_document, edit_ops

OUT_DIR = ROOT / "experiments" / "reports" / "pipeline_1_document_processing" / "trocr_optimization"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def norm_raw(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", str(s or "")).strip().split())


def norm_relaxed(s: str) -> str:
    t = norm_raw(s).lower()
    t = re.sub(r"[^\w\s]", "", t)
    return " ".join(t.split())


def align_substitutions(ref: List[str], hyp: List[str]) -> List[Tuple[str, str]]:
    m, n = len(ref), len(hyp)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    op = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        dp[i][0] = i; op[i][0] = 2
    for j in range(1, n + 1):
        dp[0][j] = j; op[0][j] = 3
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]; op[i][j] = 0
            else:
                cs, cd, ci = dp[i - 1][j - 1] + 1, dp[i - 1][j] + 1, dp[i][j - 1] + 1
                best = min(cs, cd, ci)
                dp[i][j] = best
                op[i][j] = 1 if best == cs else (2 if best == cd else 3)
    pairs = []
    i, j = m, n
    while i > 0 or j > 0:
        c = op[i][j]
        if c == 0: i -= 1; j -= 1
        elif c == 1: pairs.append((ref[i - 1], hyp[j - 1])); i -= 1; j -= 1
        elif c == 2: i -= 1
        else: j -= 1
    return pairs


def evaluate_model(model_path_or_id: str, val_rows: List[dict], label: str, max_samples: int | None = None) -> Dict:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    t0 = time.perf_counter()
    processor = TrOCRProcessor.from_pretrained(model_path_or_id)
    model = VisionEncoderDecoderModel.from_pretrained(model_path_or_id).to(device)
    model.eval()

    rows = val_rows[:max_samples] if max_samples else val_rows
    refs, hyps, sample_records = [], [], []
    sub_pairs = Counter()
    long_gt_64 = 0

    for r in rows:
        gt = str(r.get("ground_truth", r.get("text", "")))
        tok_len = len(processor.tokenizer(gt).input_ids)
        if tok_len > 64:
            long_gt_64 += 1

        img_path = Path(r["img_path"])
        im = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
        x1, y1, x2, y2 = int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"])
        crop = im.crop((max(0, x1), max(0, y1), min(im.width, x2), min(im.height, y2)))
        pixel_values = processor(images=crop, return_tensors="pt").pixel_values.to(device)
        with torch.no_grad():
            gen_ids = model.generate(pixel_values, max_new_tokens=64)
        pred = processor.batch_decode(gen_ids, skip_special_tokens=True)[0]
        refs.append(gt)
        hyps.append(pred)

        r_raw, h_raw = norm_raw(gt), norm_raw(pred)
        dist, s, d, ins = edit_ops(list(r_raw), list(h_raw))
        cer_i = dist / max(1, len(r_raw))
        for p_pair in align_substitutions(list(r_raw), list(h_raw)):
            sub_pairs[f"{p_pair[0]} -> {p_pair[1]}"] += 1

        sample_records.append({
            "file_name": r.get("file_name", img_path.name),
            "box_id": r.get("box_id"),
            "ref_raw": r_raw,
            "hyp_raw": h_raw,
            "cer_raw": round(cer_i, 4),
            "subs": s, "dels": d, "ins": ins,
            "tok_len": tok_len,
            "crop_size": [crop.width, crop.height],
        })

    def agg(fn):
        tot_ref_c = tot_dist = tot_s = tot_d = tot_i = tot_ref_w = tot_wdist = exact = 0
        for g, p in zip(refs, hyps):
            rg, hp = fn(g), fn(p)
            if not rg:
                continue
            if rg == hp:
                exact += 1
            dist, s, d, ins = edit_ops(list(rg), list(hp))
            tot_ref_c += len(rg); tot_dist += dist; tot_s += s; tot_d += d; tot_i += ins
            rw, hw = rg.split(), hp.split()
            wd, _, _, _ = edit_ops(rw, hw)
            tot_ref_w += len(rw); tot_wdist += wd
        cer = tot_dist / max(1, tot_ref_c)
        wer = tot_wdist / max(1, tot_ref_w)
        return {
            "n_samples": len(refs),
            "cer": round(cer, 4),
            "char_accuracy_pct": round(max(0.0, (1.0 - cer) * 100.0), 2),
            "wer": round(wer, 4),
            "exact_match_pct": round((exact / max(1, len(refs))) * 100.0, 2),
            "substitutions": tot_s,
            "deletions": tot_d,
            "insertions": tot_i,
            "total_ref_chars": tot_ref_c,
        }

    elapsed = round(time.perf_counter() - t0, 2)
    worst = sorted(sample_records, key=lambda x: x["cer_raw"], reverse=True)[:10]
    res = {
        "label": label,
        "model": str(model_path_or_id),
        "n_evaluated": len(rows),
        "n_total_val": len(val_rows),
        "gt_exceeding_64_tokens": long_gt_64,
        "elapsed_sec": elapsed,
        "raw_metrics": agg(norm_raw),
        "normalized_metrics": agg(norm_relaxed),
        "top_15_substitutions": sub_pairs.most_common(15),
        "worst_10_samples": worst,
    }
    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return res


def main():
    cfg_hw = yaml.safe_load((ROOT / "experiments/configs/pipeline_1_document_processing/trocr_handwritten.yaml").read_text(encoding="utf-8"))
    cfg_pr = yaml.safe_load((ROOT / "experiments/configs/pipeline_1_document_processing/trocr_printed.yaml").read_text(encoding="utf-8"))

    hw_rows = load_verified_ocr_crops("handwritten", ROOT / cfg_hw["dataset"]["ocr_csv"], ROOT / cfg_hw["dataset"]["det_csv"])
    hw_tr, hw_va, hw_te = split_by_document(hw_rows, seed=int(cfg_hw["training"]["seed"]))

    pr_rows = load_verified_ocr_crops("printed", ROOT / cfg_pr["dataset"]["ocr_csv"], ROOT / cfg_pr["dataset"]["det_csv"])
    pr_tr, pr_va, pr_te = split_by_document(pr_rows, seed=int(cfg_pr["training"]["seed"]))

    results = {
        "dataset_audit": {
            "printed": {"total": len(pr_rows), "train": len(pr_tr), "val": len(pr_va), "held_out_test": len(pr_te)},
            "handwritten": {"total": len(hw_rows), "train": len(hw_tr), "val": len(hw_va), "held_out_test": len(hw_te)},
        },
        "evaluations": {},
    }

    hw_ckpt = ROOT / "experiments/checkpoints/pipeline_1/stage2_trocr_handwritten/best_model"
    if hw_ckpt.exists():
        results["evaluations"]["handwritten_finetuned_ckpt"] = evaluate_model(str(hw_ckpt), hw_va, "Handwritten Trained Checkpoint (best_model)")
    results["evaluations"]["handwritten_pretrained_zeroshot"] = evaluate_model("microsoft/trocr-base-handwritten", hw_va, "Handwritten Pretrained Zero-Shot")
    results["evaluations"]["printed_pretrained_zeroshot_val200"] = evaluate_model("microsoft/trocr-base-printed", pr_va, "Printed Pretrained Zero-Shot (Val 200 Subset)", max_samples=200)

    out_json = OUT_DIR / "trocr_baseline_error_analysis.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("Saved:", out_json)
    for k, v in results["evaluations"].items():
        print(f"\n=== {v['label']} (n={v['n_evaluated']}/{v['n_total_val']}, {v['elapsed_sec']}s) ===")
        print("  RAW :", v["raw_metrics"])
        print("  NORM:", v["normalized_metrics"])
        print("  >64 tokens:", v["gt_exceeding_64_tokens"], "| Top 5 subs:", v["top_15_substitutions"][:5])


if __name__ == "__main__":
    main()
