"""
OFPHIL Pipeline 1 Stage 2 — PaddleOCR Handwritten Evaluation & Comparison Script.

Computes Character Accuracy, CER, WER, Exact Match, Normalized Character Accuracy,
stratified by provenance (real / digital / synthetic), plus latency and peak GPU memory.
"""
from __future__ import annotations

import difflib
import re
from typing import Dict, List


def levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def compute_recognition_metrics(gt_list: List[str], pred_list: List[str]) -> Dict[str, float]:
    assert len(gt_list) == len(pred_list)
    if not gt_list:
        return {"cer": 0.0, "char_acc": 0.0, "wer": 0.0, "exact_match": 0.0, "norm_char_acc": 0.0}

    total_chars = 0
    total_char_edits = 0
    total_words = 0
    total_word_edits = 0
    exact_matches = 0
    norm_sims = []

    for gt, pred in zip(gt_list, pred_list):
        g = gt.strip()
        p = pred.strip()
        if g == p:
            exact_matches += 1
        total_chars += max(1, len(g))
        total_char_edits += levenshtein_distance(g, p)

        gw = g.split()
        pw = p.split()
        total_words += max(1, len(gw))
        total_word_edits += levenshtein_distance(" ".join(gw), " ".join(pw)) // max(1, len(gw) or 1) if not gw else int(
            round((1.0 - difflib.SequenceMatcher(None, gw, pw).ratio()) * len(gw))
        )

        ng = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", g.lower())).strip()
        np_ = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", "", p.lower())).strip()
        norm_sims.append(difflib.SequenceMatcher(None, ng, np_).ratio())

    cer = total_char_edits / max(1, total_chars)
    wer = total_word_edits / max(1, total_words)
    return {
        "character_accuracy": round(max(0.0, 1.0 - cer) * 100.0, 2),
        "cer": round(cer * 100.0, 2),
        "wer": round(wer * 100.0, 2),
        "exact_match_accuracy": round((exact_matches / len(gt_list)) * 100.0, 2),
        "normalized_character_accuracy": round((sum(norm_sims) / len(norm_sims)) * 100.0, 2),
    }


if __name__ == "__main__":
    sample = compute_recognition_metrics(["ALBERTO M.", "DIZON"], ["ALBERTO M.", "DIZON"])
    print("Self-check metrics:", sample)
