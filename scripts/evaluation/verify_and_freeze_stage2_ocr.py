"""
OFPHIL Pipeline 1 Stage 2 OCR — Final Verification, Combined 1,561-Sample Aggregation & 300-DPI Graphs.

CPU-only, read-only on all checkpoints and datasets (zero training, zero checkpoint modification).
Verifies:
  1. Checkpoint SHA-256 hashes (Printed V4, Handwritten Official, Handwritten Handoff V7).
  2. Loaded tensor value equality between Official Pretrained and Handoff V7 Handwritten.
  3. Prediction equality on all 83 locked handwritten test samples.
  4. Exact aggregated edit distances, GT character counts, word counts, exact-match counts,
     and NED across all 1,561 locked test samples (1,478 printed + 83 handwritten).
  5. Generates 300-DPI Chapter 4 evaluation figures.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

from ppocr.data import build_dataloader  # noqa: E402
from ppocr.modeling.architectures import build_model  # noqa: E402
from ppocr.postprocess import build_post_process  # noqa: E402
from ppocr.utils.logging import get_logger  # noqa: E402

CFG_PATH = ROOT / "configs/paddleocr_handwritten_v4_optimized.yaml"
HW_TEST_LIST = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"
PRINTED_PRED_CSV = ROOT / "reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final/locked_test_predictions.csv"

PRINTED_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams"
OFFICIAL_HW_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
HANDOFF_HW_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model.pdparams"

OUT_DIR = ROOT / "reports/pipeline_1/stage_02_text_recognition/stage2_frozen_final"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def edit_dist(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1]


def word_ed(a: str, b: str) -> tuple[int, int]:
    wa, wb = a.split(), b.split()
    if not wb:
        return len(wa), 0
    prev = list(range(len(wb) + 1))
    for i, ca in enumerate(wa, 1):
        curr = [i] + [0] * len(wb)
        for j, cb in enumerate(wb, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1], len(wb)


def norm_t(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def aggregate_counts(preds: list[str], gts: list[str]) -> dict:
    n = len(gts)
    rce = rcl = rwe = rwl = rem = 0
    nce = ncl = nwe = nwl = nem = 0
    rned_sum = nned_sum = 0.0
    for p, g in zip(preds, gts):
        e = edit_dist(p, g)
        rce += e
        rcl += len(g)
        we, wl = word_ed(p, g)
        rwe += we
        rwl += wl
        rem += int(p == g)
        rned_sum += 1.0 - e / max(1, len(p), len(g))

        np_, ng = norm_t(p), norm_t(g)
        ne = edit_dist(np_, ng)
        nce += ne
        ncl += len(ng)
        nwe_, nwl_ = word_ed(np_, ng)
        nwe += nwe_
        nwl += nwl_
        nem += int(np_ == ng)
        nned_sum += 1.0 - ne / max(1, len(np_), len(ng))
    return {
        "n": n,
        "raw_char_edit_dist": rce,
        "raw_gt_chars": rcl,
        "raw_word_edit_dist": rwe,
        "raw_gt_words": rwl,
        "raw_exact_matches": rem,
        "raw_ned_sum": round(rned_sum, 6),
        "norm_char_edit_dist": nce,
        "norm_gt_chars": ncl,
        "norm_word_edit_dist": nwe,
        "norm_gt_words": nwl,
        "norm_exact_matches": nem,
        "norm_ned_sum": round(nned_sum, 6),
    }


def metrics_from_counts(c: dict) -> dict:
    n = max(1, c["n"])
    rcer = c["raw_char_edit_dist"] / max(1, c["raw_gt_chars"])
    ncer = c["norm_char_edit_dist"] / max(1, c["norm_gt_chars"])
    return {
        **c,
        "raw_char_acc": round(1.0 - rcer, 4),
        "raw_cer": round(rcer, 4),
        "raw_wer": round(c["raw_word_edit_dist"] / max(1, c["raw_gt_words"]), 4),
        "raw_exact_match": round(c["raw_exact_matches"] / n, 4),
        "raw_ned": round(c["raw_ned_sum"] / n, 4),
        "norm_char_acc": round(1.0 - ncer, 4),
        "norm_cer": round(ncer, 4),
        "norm_wer": round(c["norm_word_edit_dist"] / max(1, c["norm_gt_words"]), 4),
        "norm_exact_match": round(c["norm_exact_matches"] / n, 4),
        "norm_ned": round(c["norm_ned_sum"] / n, 4),
    }


def compare_tensors(path_a: Path, path_b: Path) -> dict:
    sd_a = paddle.load(str(path_a))
    sd_b = paddle.load(str(path_b))
    keys_a, keys_b = set(sd_a.keys()), set(sd_b.keys())
    same_keys = keys_a == keys_b
    max_abs_diff = 0.0
    mismatched_keys = 0
    for k in keys_a & keys_b:
        va = np.asarray(sd_a[k])
        vb = np.asarray(sd_b[k])
        if va.shape != vb.shape or not np.array_equal(va, vb):
            mismatched_keys += 1
            if va.shape == vb.shape:
                max_abs_diff = max(max_abs_diff, float(np.max(np.abs(va.astype(np.float64) - vb.astype(np.float64)))))
    return {
        "num_tensors_official": len(keys_a),
        "num_tensors_handoff_v7": len(keys_b),
        "same_keys": same_keys,
        "mismatched_tensors": mismatched_keys,
        "max_abs_diff": max_abs_diff,
        "tensors_identical": bool(same_keys and mismatched_keys == 0),
    }


def run_hw_predictions(ckpt_path: Path) -> tuple[list[str], list[str]]:
    cfg = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))
    cfg["Global"]["use_gpu"] = False
    cfg["Global"]["max_text_length"] = 80
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(HW_TEST_LIST)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1
    cfg["Eval"]["loader"]["drop_last"] = False
    cfg["Eval"]["loader"]["shuffle"] = False
    cfg["Eval"]["loader"]["num_workers"] = 0

    paddle.set_device("cpu")
    logger = get_logger()
    post_process = build_post_process(cfg["PostProcess"], cfg["Global"])
    char_num = len(getattr(post_process, "character"))
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": char_num,
        "SARLabelDecode": char_num + 2,
        "NRTRLabelDecode": char_num + 3,
    }
    model = build_model(cfg["Architecture"])
    model.set_state_dict(paddle.load(str(ckpt_path)))
    model.eval()

    loader = build_dataloader(cfg, "Eval", paddle.device.get_device(), logger)
    preds, gts = [], []
    with paddle.no_grad():
        for batch in loader():
            out = model(batch[0])
            post = post_process(out, batch[1].numpy())
            for (p_txt, _), (g_txt, _) in zip(post[0], post[1]):
                preds.append(p_txt)
                gts.append(g_txt)
    return preds, gts


def plot_charts(printed_m: dict, hw_m: dict, combined_m: dict) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.labelsize": 10})

    # Chart 1: Final Locked Test Performance (Printed V4 vs Handwritten Official vs Combined 1,561)
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=300)
    labels = ["Norm Char Acc", "Norm Exact Match", "Norm NED", "Word Acc (1 - WER)"]
    printed_vals = [
        printed_m["norm_char_acc"] * 100,
        printed_m["norm_exact_match"] * 100,
        printed_m["norm_ned"] * 100,
        (1.0 - printed_m["norm_wer"]) * 100,
    ]
    hw_vals = [
        hw_m["norm_char_acc"] * 100,
        hw_m["norm_exact_match"] * 100,
        hw_m["norm_ned"] * 100,
        (1.0 - hw_m["norm_wer"]) * 100,
    ]
    comb_vals = [
        combined_m["norm_char_acc"] * 100,
        combined_m["norm_exact_match"] * 100,
        combined_m["norm_ned"] * 100,
        (1.0 - combined_m["norm_wer"]) * 100,
    ]
    x = np.arange(len(labels))
    w = 0.25
    b1 = ax.bar(x - w, printed_vals, w, label=f"Printed V4 Fine-Tuned (n={printed_m['n']})", color="#1f77b4")
    b2 = ax.bar(x, hw_vals, w, label=f"Handwritten Official PP-OCRv5 (n={hw_m['n']})", color="#ff7f0e")
    b3 = ax.bar(x + w, comb_vals, w, label=f"Combined Stage 2 Locked Test (n={combined_m['n']})", color="#2ca02c")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")
    ax.set_ylabel("Percentage (%)")
    ax.set_title("OFPHIL Stage 2 Frozen OCR — Locked Test Performance (n = 1,561)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 108)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", frameon=True)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "stage2_ocr_final_metrics_comparison_300dpi.png", dpi=300)
    plt.close(fig)

    # Chart 2: Model Selection Justification (Printed Baseline vs V4; Handwritten Official vs Fine-Tuned)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), dpi=300)

    # Left: Printed Locked Test (n=1,478)
    ax = axes[0]
    p_models = ["Handoff V7\nBaseline", "Official\nPretrained", "V4 Fine-Tuned\n(Selected)"]
    p_em = [59.47, 70.37, printed_m["norm_exact_match"] * 100]
    p_ca = [85.38, 88.90, printed_m["norm_char_acc"] * 100]
    xp = np.arange(len(p_models))
    b_ca = ax.bar(xp - 0.18, p_ca, 0.35, label="Norm Char Acc (%)", color="#4c78a8")
    b_em = ax.bar(xp + 0.18, p_em, 0.35, label="Norm Exact Match (%)", color="#f58518")
    for bars in (b_ca, b_em):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")
    ax.set_title("Stage 2A Printed (Locked Test, n = 1,478)")
    ax.set_xticks(xp)
    ax.set_xticklabels(p_models)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Percentage (%)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=8)

    # Right: Handwritten Validation Selection (n=98)
    ax = axes[1]
    h_models = ["V4 OFPHIL\nFP32", "V4 Run 3\n(IAM+OFPHIL)", "Official PP-OCRv5\n(Selected)"]
    h_em = [12.24, 14.29, 17.35]
    h_ca = [33.60, 38.38, 40.11]
    xh = np.arange(len(h_models))
    b_ca = ax.bar(xh - 0.18, h_ca, 0.35, label="Norm Char Acc (%)", color="#4c78a8")
    b_em = ax.bar(xh + 0.18, h_em, 0.35, label="Norm Exact Match (%)", color="#f58518")
    for bars in (b_ca, b_em):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}%", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")
    ax.set_title("Stage 2B Handwritten (Validation Selection, n = 98)")
    ax.set_xticks(xh)
    ax.set_xticklabels(h_models)
    ax.set_ylim(0, 55)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=8)

    fig.suptitle("OFPHIL Stage 2 Hybrid Specialist Selection Justification", fontsize=13, y=0.98)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "stage2_ocr_selection_justification_300dpi.png", dpi=300)
    plt.close(fig)


def main() -> None:
    # 1. SHA-256 verification
    sha_printed = sha256_file(PRINTED_CKPT)
    sha_official_hw = sha256_file(OFFICIAL_HW_CKPT)
    sha_handoff_hw = sha256_file(HANDOFF_HW_CKPT)

    # 2. Loaded tensor equality
    tensor_cmp = compare_tensors(OFFICIAL_HW_CKPT, HANDOFF_HW_CKPT)

    # 3. Prediction equality on 83 locked handwritten test samples
    preds_official, gts_hw = run_hw_predictions(OFFICIAL_HW_CKPT)
    preds_handoff, gts_hw2 = run_hw_predictions(HANDOFF_HW_CKPT)
    assert gts_hw == gts_hw2
    pred_equal_count = sum(a == b for a, b in zip(preds_official, preds_handoff))

    # 4. Printed 1,478 locked test predictions
    printed_preds, printed_gts = [], []
    with PRINTED_PRED_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            printed_gts.append(row["gt"])
            printed_preds.append(row["pred"])

    printed_counts = aggregate_counts(printed_preds, printed_gts)
    hw_counts = aggregate_counts(preds_official, gts_hw)
    combined_counts = {
        k: (printed_counts[k] + hw_counts[k]) if not isinstance(printed_counts[k], float)
        else round(printed_counts[k] + hw_counts[k], 6)
        for k in printed_counts
    }

    printed_m = metrics_from_counts(printed_counts)
    hw_m = metrics_from_counts(hw_counts)
    combined_m = metrics_from_counts(combined_counts)

    # 5. Generate 300-DPI charts
    plot_charts(printed_m, hw_m, combined_m)

    summary = {
        "checkpoints": {
            "printed_v4_selected": {
                "path": str(PRINTED_CKPT.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha_printed,
            },
            "handwritten_official_selected": {
                "path": str(OFFICIAL_HW_CKPT.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha_official_hw,
            },
            "handwritten_handoff_v7": {
                "path": str(HANDOFF_HW_CKPT.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha_handoff_hw,
            },
        },
        "official_vs_handoff_v7_verification": {
            "sha256_identical": sha_official_hw == sha_handoff_hw,
            **tensor_cmp,
            "locked_test_predictions_equal": f"{pred_equal_count}/{len(gts_hw)}",
            "predictions_100pct_identical": pred_equal_count == len(gts_hw),
        },
        "locked_test_aggregated_metrics": {
            "printed_v4_1478": printed_m,
            "handwritten_official_83": hw_m,
            "combined_1561": combined_m,
        },
    }
    out_json = OUT_DIR / "stage2_ocr_frozen_verification.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
