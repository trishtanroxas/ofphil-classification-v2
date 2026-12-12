"""CPU-Only Final Evaluation of PaddleOCR Printed V4 Checkpoints vs. Handoff Baseline.

Evaluates on identical institutional validation (1,475) and locked test (1,478) datasets.
Generates per-sample predictions CSV, error analysis CSV, metrics JSON, and 300-DPI plots.
Zero GPU usage, zero training, zero checkpoint overwriting.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
PADDLEOCR_DIR = ROOT / "tools/PaddleOCR"
sys.path.insert(0, str(PADDLEOCR_DIR))

from ppocr.data import build_dataloader
from ppocr.modeling.architectures import build_model
from ppocr.postprocess import build_post_process
from ppocr.utils.logging import get_logger
from ppocr.utils.save_load import load_model

OUT_DIR = ROOT / "reports/pipeline_1/stage_02_text_recognition/paddleocr_printed_v4_final"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CFG_PATH = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/config.yml"
VAL_LIST = ROOT / "data/processed/paddleocr_supplementary/printed_val_ofphil_v4_verified.txt"
TEST_LIST = ROOT / "data/processed/pipeline_1_paddleocr_line_v3/printed_test_locked.txt"
TRAIN_LOG = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/train.log"

CANDIDATES = {
    "handoff_v7_baseline": ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/best_model",
    "v4_ep04_best_acc": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy",
    "v4_ep18_best_ned": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/iter_epoch_18",
    "v4_ep30_final": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_printed_final/iter_epoch_30",
}


def edit_distance(a: str, b: str) -> int:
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


def word_edit_distance(a: str, b: str) -> tuple[int, int]:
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


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def compute_metrics(preds: list[str], gts: list[str]) -> dict:
    n = len(gts)
    raw_c_err = raw_c_len = raw_w_err = raw_w_len = raw_em = 0
    norm_c_err = norm_c_len = norm_w_err = norm_w_len = norm_em = 0
    raw_ned_sum = norm_ned_sum = 0.0

    for p, g in zip(preds, gts):
        ed = edit_distance(p, g)
        raw_c_err += ed
        raw_c_len += len(g)
        we, wl = word_edit_distance(p, g)
        raw_w_err += we
        raw_w_len += wl
        if p == g:
            raw_em += 1
        raw_ned_sum += 1.0 - ed / max(1, len(p), len(g))

        np_, ng = norm_text(p), norm_text(g)
        ned = edit_distance(np_, ng)
        norm_c_err += ned
        norm_c_len += len(ng)
        nwe, nwl = word_edit_distance(np_, ng)
        norm_w_err += nwe
        norm_w_len += nwl
        if np_ == ng:
            norm_em += 1
        norm_ned_sum += 1.0 - ned / max(1, len(np_), len(ng))

    raw_cer = raw_c_err / max(1, raw_c_len)
    norm_cer = norm_c_err / max(1, norm_c_len)
    return {
        "n": n,
        "raw_char_acc": round(1.0 - raw_cer, 4),
        "raw_cer": round(raw_cer, 4),
        "raw_wer": round(raw_w_err / max(1, raw_w_len), 4),
        "raw_exact_match": round(raw_em / max(1, n), 4),
        "raw_norm_edit_sim": round(raw_ned_sum / max(1, n), 4),
        "norm_char_acc": round(1.0 - norm_cer, 4),
        "norm_cer": round(norm_cer, 4),
        "norm_wer": round(norm_w_err / max(1, norm_w_len), 4),
        "norm_exact_match": round(norm_em / max(1, n), 4),
        "norm_edit_sim": round(norm_ned_sum / max(1, n), 4),
    }


def eval_checkpoint(cfg_base: dict, ckpt_prefix: Path, label_file: Path, split_name: str) -> tuple[dict, list[dict]]:
    cfg = yaml.safe_load(yaml.safe_dump(cfg_base))
    cfg["Global"]["use_gpu"] = False
    cfg["Global"]["checkpoints"] = str(ckpt_prefix)
    cfg["Global"]["pretrained_model"] = None
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(label_file)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 32
    cfg["Eval"]["loader"]["num_workers"] = 0

    post_process = build_post_process(cfg["PostProcess"], cfg["Global"])
    char_num = len(getattr(post_process, "character"))
    if cfg["Architecture"]["Head"]["name"] == "MultiHead":
        cfg["Architecture"]["Head"]["out_channels_list"] = {"CTCLabelDecode": char_num, "SARLabelDecode": char_num + 2, "NRTRLabelDecode": char_num + 3}
    else:
        cfg["Architecture"]["Head"]["out_channels"] = char_num

    model = build_model(cfg["Architecture"])
    load_model(cfg, model)
    model.eval()
    loader = build_dataloader(cfg, "Eval", paddle.set_device("cpu"), get_logger())

    manifest_lines = [l.split("\t", 1) for l in label_file.read_text(encoding="utf-8").splitlines() if "\t" in l]
    preds: list[str] = []
    gts: list[str] = []
    confs: list[float] = []
    t0 = time.perf_counter()
    with paddle.no_grad():
        for batch in loader():
            out = model(batch[0])
            res = post_process(out, batch[1].numpy())
            for (p_txt, p_conf), (g_txt, _) in zip(res[0], res[1]):
                preds.append(p_txt)
                gts.append(g_txt)
                confs.append(float(p_conf))
    elapsed = time.perf_counter() - t0
    metrics = compute_metrics(preds, gts)
    metrics["avg_latency_ms_cpu"] = round(1000.0 * elapsed / max(1, len(gts)), 2)

    rows = []
    for i, (p, g, c) in enumerate(zip(preds, gts, confs)):
        ed = edit_distance(p, g)
        cer_i = ed / max(1, len(g))
        img_rel = manifest_lines[i][0] if i < len(manifest_lines) else f"idx_{i}"
        rows.append({"image": img_rel, "gt": g, "pred": p, "conf": round(c, 4), "exact_match": int(p == g), "edit_dist": ed, "cer": round(cer_i, 4)})
    print(f"[{split_name}] {ckpt_prefix.parent.name}/{ckpt_prefix.name}: n={metrics['n']} | raw_em={metrics['raw_exact_match']:.4f} | raw_cer={metrics['raw_cer']:.4f} | raw_ned={metrics['raw_norm_edit_sim']:.4f}")
    return metrics, rows


def plot_learning_curves() -> None:
    lines = TRAIN_LOG.read_text(encoding="utf-8").splitlines()
    eps, losses, vacc, vned = [], [], [], []
    cur = None
    for l in lines:
        m1 = re.search(r"epoch: \[(\d+)/30\].*loss: ([0-9.]+)", l)
        if m1:
            cur = (int(m1.group(1)), float(m1.group(2)))
        m2 = re.search(r"cur metric, acc: ([0-9.]+), norm_edit_dis: ([0-9.]+)", l)
        if m2 and cur:
            eps.append(cur[0]); losses.append(cur[1]); vacc.append(float(m2.group(1)) * 100); vned.append(float(m2.group(2)) * 100)
            cur = None

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), dpi=300)
    ax1.plot(eps, losses, marker="o", linewidth=1.8, color="#1f77b4")
    ax1.set_title("PaddleOCR Printed V4 — Training Loss (30 Epochs)")
    ax1.set_xlabel("Epoch"); ax1.set_ylabel("Total Loss (CTC + NRTR)"); ax1.grid(True, alpha=0.3)

    ax2.plot(eps, vacc, marker="o", linewidth=1.8, label="Val Exact Match (%)", color="#2ca02c")
    ax2.plot(eps, vned, marker="s", linewidth=1.8, label="Val Char Similarity (%)", color="#ff7f0e")
    ax2.axvline(4, linestyle="--", color="red", alpha=0.6, label="Best Acc (Ep 4)")
    ax2.set_title("Validation Accuracy & Char Similarity")
    ax2.set_xlabel("Epoch"); ax2.set_ylabel("Percentage (%)"); ax2.legend(); ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "paddleocr_printed_v4_learning_curves_300dpi.png", dpi=300)
    plt.close()


def plot_comparison(test_base: dict, test_sel: dict, sel_name: str) -> None:
    labels = ["Raw Char Acc", "Norm Char Acc", "Raw Exact Match", "Norm Exact Match", "Norm Edit Sim"]
    v_base = [test_base["raw_char_acc"]*100, test_base["norm_char_acc"]*100, test_base["raw_exact_match"]*100, test_base["norm_exact_match"]*100, test_base["raw_norm_edit_sim"]*100]
    v_sel = [test_sel["raw_char_acc"]*100, test_sel["norm_char_acc"]*100, test_sel["raw_exact_match"]*100, test_sel["norm_exact_match"]*100, test_sel["raw_norm_edit_sim"]*100]
    x = np.arange(len(labels)); w = 0.35
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=300)
    ax.bar(x - w/2, v_base, w, label="Handoff V7 Baseline", color="#7f7f7f")
    ax.bar(x + w/2, v_sel, w, label=f"Selected V4 ({sel_name})", color="#1f77b4")
    ax.set_ylabel("Score (%)"); ax.set_title("Locked Printed Test Set (n=1,478) — Baseline vs. V4")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=15); ax.set_ylim(0, 100); ax.legend(); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "paddleocr_printed_v4_test_comparison_300dpi.png", dpi=300)
    plt.close()


def main() -> None:
    paddle.set_device("cpu")
    cfg_base = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))

    # 1. Validation evaluation of all 4 candidates
    val_results = {}
    for name, ckpt in CANDIDATES.items():
        m, _ = eval_checkpoint(cfg_base, ckpt, VAL_LIST, "VAL")
        val_results[name] = m

    # 2. Select best V4 candidate strictly on validation (highest raw_exact_match, tie-break lowest raw_cer)
    v4_keys = [k for k in val_results if k.startswith("v4_")]
    selected_name = max(v4_keys, key=lambda k: (val_results[k]["raw_exact_match"], -val_results[k]["raw_cer"]))
    print(f"SELECTED_BY_VAL: {selected_name}")

    # 3. Locked Test evaluation (1,478 crops): Handoff baseline vs. Selected V4
    test_base, _ = eval_checkpoint(cfg_base, CANDIDATES["handoff_v7_baseline"], TEST_LIST, "LOCKED_TEST")
    test_sel, test_rows = eval_checkpoint(cfg_base, CANDIDATES[selected_name], TEST_LIST, "LOCKED_TEST")

    # 4. Save predictions, top-50 error analysis, JSON, and 300-DPI plots
    with (OUT_DIR / "locked_test_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["image", "gt", "pred", "conf", "exact_match", "edit_dist", "cer"])
        w.writeheader(); w.writerows(test_rows)
    worst = sorted([r for r in test_rows if r["exact_match"] == 0], key=lambda r: (-r["cer"], -r["edit_dist"]))[:50]
    with (OUT_DIR / "locked_test_error_analysis_top50.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["image", "gt", "pred", "conf", "exact_match", "edit_dist", "cer"])
        w.writeheader(); w.writerows(worst)

    plot_learning_curves()
    plot_comparison(test_base, test_sel, selected_name)

    summary = {
        "selected_checkpoint_by_val": selected_name,
        "selected_checkpoint_path": str(CANDIDATES[selected_name].relative_to(ROOT).as_posix()) + ".pdparams",
        "validation_results_1475": val_results,
        "locked_test_results_1478": {
            "handoff_v7_baseline": test_base,
            selected_name: test_sel,
        },
    }
    (OUT_DIR / "paddleocr_printed_v4_final_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("ALL_DONE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
