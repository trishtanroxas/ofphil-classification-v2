"""
Shared TrOCR utilities for OFPHIL Pipeline 1 (Stage 2B Printed & Handwritten).
Provides EXIF-aware cropping, document-level splitting, text normalization,
edit-distance CER/WER/Character Accuracy/Exact Match, repetition diagnostics,
and dedicated vs. reserved GPU VRAM monitoring.
"""
from __future__ import annotations

import gc
import random
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageFile, ImageOps
from torch.utils.data import Dataset

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


def normalize_ocr_text(s: str) -> str:
    """Case-sensitive, punctuation-preserving, whitespace-collapsed normalization."""
    return " ".join(str(s or "").strip().split())


def edit_ops(ref: list, hyp: list) -> Tuple[int, int, int, int]:
    """Exact DP edit distance returning (distance, substitutions, deletions, insertions)."""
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
    i, j = m, n
    subs = dels = ins = 0
    while i > 0 or j > 0:
        c = op[i][j]
        if c == 0: i -= 1; j -= 1
        elif c == 1: subs += 1; i -= 1; j -= 1
        elif c == 2: dels += 1; i -= 1
        else: ins += 1; j -= 1
    return dp[m][n], subs, dels, ins


def has_repeated_token_loop(text: str, min_repeats: int = 4) -> bool:
    """Detect degenerate decoder repetition loops (e.g. 'the the the the')."""
    toks = normalize_ocr_text(text).split()
    if len(toks) < min_repeats:
        return False
    run = 1
    for i in range(1, len(toks)):
        if toks[i] == toks[i - 1]:
            run += 1
            if run >= min_repeats:
                return True
        else:
            run = 1
    return False


def compute_ocr_metrics(refs: List[str], hyps: List[str]) -> Dict[str, object]:
    tot_ref_chars = tot_subs = tot_dels = tot_ins = tot_char_dist = 0
    tot_ref_words = tot_word_dist = exact_matches = n_samples = empty_preds = rep_loops = 0
    for ref_s, hyp_s in zip(refs, hyps):
        ref_s = normalize_ocr_text(ref_s)
        hyp_s = normalize_ocr_text(hyp_s)
        if not ref_s:
            continue
        n_samples += 1
        if not hyp_s:
            empty_preds += 1
        if has_repeated_token_loop(hyp_s):
            rep_loops += 1
        if ref_s == hyp_s:
            exact_matches += 1
        dist, s, d, ins = edit_ops(list(ref_s), list(hyp_s))
        tot_ref_chars += len(ref_s); tot_char_dist += dist
        tot_subs += s; tot_dels += d; tot_ins += ins
        rw, hw = ref_s.split(), hyp_s.split()
        wdist, _, _, _ = edit_ops(rw, hw)
        tot_ref_words += len(rw); tot_word_dist += wdist

    cer = tot_char_dist / max(1, tot_ref_chars)
    wer = tot_word_dist / max(1, tot_ref_words)
    char_acc = max(0.0, (1.0 - cer) * 100.0)
    exact_acc = (exact_matches / max(1, n_samples)) * 100.0
    correct_chars = max(0, tot_ref_chars - tot_subs - tot_dels)
    return {
        "val_samples": n_samples,
        "character_accuracy_pct": round(char_acc, 2),
        "cer": round(cer, 4),
        "wer": round(wer, 4),
        "exact_match_accuracy_pct": round(exact_acc, 2),
        "empty_prediction_count": empty_preds,
        "repeated_token_loop_count": rep_loops,
        "avg_prediction_length": round(float(np.mean([len(normalize_ocr_text(h)) for h in hyps])) if hyps else 0.0, 2),
        "correct_chars": correct_chars,
        "total_ref_chars": tot_ref_chars,
        "substitutions": tot_subs,
        "deletions": tot_dels,
        "insertions": tot_ins,
    }


def get_gpu_memory_snapshot() -> Dict[str, object]:
    """Report dedicated VRAM capacity vs. PyTorch allocated/reserved memory honestly."""
    if not torch.cuda.is_available():
        return {"cuda_available": False}
    free_b, total_b = torch.cuda.mem_get_info()
    alloc_mb = torch.cuda.max_memory_allocated() / 1024**2
    res_mb = torch.cuda.max_memory_reserved() / 1024**2
    total_mb = total_b / 1024**2
    return {
        "cuda_available": True,
        "dedicated_vram_total_mb": round(total_mb, 2),
        "dedicated_vram_free_mb": round(free_b / 1024**2, 2),
        "pytorch_peak_allocated_mb": round(alloc_mb, 2),
        "pytorch_peak_reserved_mb": round(res_mb, 2),
        "exceeded_dedicated_vram": alloc_mb > total_mb or res_mb > total_mb,
    }


def load_verified_ocr_crops(category: str, ocr_csv: Path, det_csv: Path) -> List[Dict[str, object]]:
    """Load verified printed or handwritten crops separately (never mixing categories)."""
    df_ocr = pd.read_csv(ocr_csv, dtype=str).fillna("")
    df_det = pd.read_csv(det_csv, dtype=str).fillna("")
    det_map = {}
    for _, r in df_det.iterrows():
        try:
            bid = str(int(float(r["box_id"])))
            bx, by, bw, bh = float(r["bbox_x"]), float(r["bbox_y"]), float(r["bbox_width"]), float(r["bbox_height"])
            det_map[(r["file_name"].strip(), bid)] = (bx, by, bx + bw, by + bh)
        except Exception:
            pass
    img_index = {p.name: p for p in (ROOT / "data").rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")}
    rows = []
    for _, r in df_ocr.iterrows():
        if r.get("is_ground_truth_verified") != "True" or r.get("annotation_status") != "completed":
            continue
        fn = r.get("file_name", "").strip()
        try:
            bid = str(int(float(r["box_id"])))
        except Exception:
            bid = r.get("box_id", "").strip()
        txt = normalize_ocr_text(r.get("ground_truth_transcription", ""))
        if not txt or txt.startswith("[") or fn not in img_index or (fn, bid) not in det_map:
            continue
        x1, y1, x2, y2 = det_map[(fn, bid)]
        if x2 <= x1 + 2 or y2 <= y1 + 2:
            continue
        mod = r.get("text_modality", "").strip().lower()
        bt = r.get("box_type", "").strip().upper()
        if category == "printed" and mod == "printed" and bt in ("FORM_SECTION", "TABLE_CELL"):
            rows.append({"file_name": fn, "img_path": img_index[fn], "x1": x1, "y1": y1, "x2": x2, "y2": y2, "text": txt})
        elif category == "handwritten" and mod == "handwritten" and bt == "HANDWRITTEN_ENTRY":
            rows.append({"file_name": fn, "img_path": img_index[fn], "x1": x1, "y1": y1, "x2": x2, "y2": y2, "text": txt})
    return rows


def split_by_document(rows: List[Dict[str, object]], seed: int = 42) -> Tuple[List[dict], List[dict], List[dict]]:
    docs = sorted({r["file_name"] for r in rows})
    rng = random.Random(seed); rng.shuffle(docs)
    n_tr = max(1, int(0.70 * len(docs)))
    n_va = max(1, int(0.15 * len(docs)))
    tr_d, va_d, te_d = set(docs[:n_tr]), set(docs[n_tr : n_tr + n_va]), set(docs[n_tr + n_va :])
    return (
        [r for r in rows if r["file_name"] in tr_d],
        [r for r in rows if r["file_name"] in va_d],
        [r for r in rows if r["file_name"] in te_d],
    )
