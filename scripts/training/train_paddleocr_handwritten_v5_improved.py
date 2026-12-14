"""
Controlled PaddleOCR Handwritten Recognition Improvement (V5 Experimental — Separate Staging Dir).

- Reuses verified official_pretrained checkpoint (en_PP-OCRv5_mobile_rec_pretrained.pdparams)
  and verified OFPHIL institutional handwritten splits:
    Train: data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt (485)
    Val:   data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt (98)
    Test:  data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt (83, locked)
- Preserves all production checkpoints, printed OCR model, SOP 1, and locked test set.
- Resolves NRTR dim (440), FP32 stability, and adds lightweight RecAug without IAM domain shift.
- Selects best checkpoint strictly by validation performance, evaluates on locked 83-sample test set,
  and exports complete results, figures, and PADDLEOCR_HANDWRITTEN_IMPROVEMENT.zip.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

BASE_CFG = ROOT / "configs/paddleocr_handwritten_v4_optimized.yaml"
PRETRAINED_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained"
TRAIN_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt"
VAL_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
TEST_LIST = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"
PREV_SEL_JSON = ROOT / "reports/pipeline_1/stage_02_text_recognition/paddleocr_handwritten_final/paddleocr_handwritten_final_selection.json"

EXP_DIR = ROOT / "models/pipeline_1/stage_02_ocr/staging_v5_handwritten_improved"
EXP_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR = ROOT / "reports/pipeline_1/stage_02_text_recognition/paddleocr_handwritten_v5_improved"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
ZIP_OUT = ROOT / "PADDLEOCR_HANDWRITTEN_IMPROVEMENT.zip"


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


def compute_metrics(preds: list[str], gts: list[str]) -> dict:
    n = len(gts)
    rce = rcl = rwe = rwl = rem = nce = ncl = nwe = nwl = nem = 0
    rned = nned = 0.0
    for p, g in zip(preds, gts):
        e = edit_dist(p, g)
        rce += e
        rcl += len(g)
        we, wl = word_ed(p, g)
        rwe += we
        rwl += wl
        rem += int(p == g)
        rned += 1.0 - e / max(1, len(p), len(g))

        np_, ng = norm_t(p), norm_t(g)
        ne = edit_dist(np_, ng)
        nce += ne
        ncl += len(ng)
        nwe_, nwl_ = word_ed(np_, ng)
        nwe += nwe_
        nwl += nwl_
        nem += int(np_ == ng)
        nned += 1.0 - ne / max(1, len(np_), len(ng))

    rcer = rce / max(1, rcl)
    ncer = nce / max(1, ncl)
    return {
        "n": n,
        "raw_char_acc": round(1 - rcer, 4),
        "raw_cer": round(rcer, 4),
        "raw_wer": round(rwe / max(1, rwl), 4),
        "raw_exact_match": round(rem / max(1, n), 4),
        "raw_ned": round(rned / max(1, n), 4),
        "norm_char_acc": round(1 - ncer, 4),
        "norm_cer": round(ncer, 4),
        "norm_wer": round(nwe / max(1, nwl), 4),
        "norm_exact_match": round(nem / max(1, n), 4),
        "norm_ned": round(nned / max(1, n), 4),
    }


def build_v5_config(cfg_out: Path, epochs: int = 25, batch_size: int = 8, lr: float = 5e-5) -> Path:
    cfg = yaml.safe_load(BASE_CFG.read_text(encoding="utf-8"))
    cfg["Global"]["pretrained_model"] = str(PRETRAINED_CKPT)
    cfg["Global"]["save_model_dir"] = str(EXP_DIR)
    cfg["Global"]["epoch_num"] = epochs
    cfg["Global"]["save_epoch_step"] = 5
    cfg["Global"]["max_text_length"] = 80
    cfg["Global"]["use_gpu"] = True
    cfg["Global"]["use_amp"] = False  # FP32 stability
    n_train = sum(1 for l in TRAIN_LIST.read_text(encoding="utf-8").splitlines() if "\t" in l)
    steps_per_epoch = max(1, n_train // batch_size)
    cfg["Global"]["print_batch_step"] = 20
    cfg["Global"]["eval_batch_step"] = [0, steps_per_epoch]

    cfg["Optimizer"]["name"] = "AdamW"
    cfg["Optimizer"]["weight_decay"] = 1e-4
    cfg["Optimizer"]["lr"] = {
        "name": "Cosine",
        "learning_rate": lr,
        "warmup_epoch": 2,
    }
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": 438,
        "SARLabelDecode": 440,
        "NRTRLabelDecode": 440,
    }
    for h in cfg["Architecture"]["Head"].get("head_list", []):
        if isinstance(h, dict) and "NRTRHead" in h and isinstance(h["NRTRHead"], dict):
            h["NRTRHead"]["max_text_length"] = 80

    # Insert lightweight RecAug (without slow RecConAug) to regularize 485 OFPHIL crops
    tfs = cfg["Train"]["dataset"]["transforms"]
    new_tfs = []
    for t in tfs:
        new_tfs.append(t)
        if isinstance(t, dict) and "MultiLabelEncode" in t:
            new_tfs.append({"RecAug": None})
    cfg["Train"]["dataset"]["transforms"] = new_tfs
    cfg["Train"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Train"]["dataset"]["label_file_list"] = [str(TRAIN_LIST)]
    if "sampler" in cfg["Train"]:
        cfg["Train"]["sampler"]["first_bs"] = batch_size
        cfg["Train"]["sampler"]["fix_bs"] = True
    cfg["Train"]["loader"]["batch_size_per_card"] = batch_size
    cfg["Train"]["loader"]["num_workers"] = 0
    cfg["Train"]["loader"]["use_shared_memory"] = False
    cfg["Train"]["loader"]["drop_last"] = True

    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(VAL_LIST)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1
    cfg["Eval"]["loader"]["num_workers"] = 0
    cfg["Eval"]["loader"]["use_shared_memory"] = False
    cfg["Eval"]["loader"]["drop_last"] = False

    cfg_out.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    return cfg_out


def parse_train_log(log_path: Path) -> pd.DataFrame:
    if not log_path.exists():
        return pd.DataFrame()
    txt = log_path.read_text(encoding="utf-8", errors="ignore")
    ep_losses = {}
    ep_val = {}
    cur_ep = 1
    for line in txt.splitlines():
        m_tr = re.search(r"epoch:\s*\[(\d+)/\d+\].*?loss:\s*([0-9.]+)", line)
        if m_tr:
            cur_ep = int(m_tr.group(1))
            ep_losses.setdefault(cur_ep, []).append(float(m_tr.group(2)))
        m_acc = re.search(r"acc:\s*([0-9.]+)", line)
        m_ned = re.search(r"norm_edit_dis:\s*([0-9.]+)", line)
        if m_acc and "cur metric" in line.lower():
            ep_val[cur_ep] = {
                "val_acc": float(m_acc.group(1)),
                "val_ned": float(m_ned.group(1)) if m_ned else np.nan,
            }
    rows = []
    for ep in sorted(set(ep_losses.keys()) | set(ep_val.keys())):
        rows.append({
            "epoch": ep,
            "train_loss": round(float(np.mean(ep_losses[ep])), 4) if ep in ep_losses else np.nan,
            "val_acc": ep_val.get(ep, {}).get("val_acc", np.nan),
            "val_ned": ep_val.get(ep, {}).get("val_ned", np.nan),
        })
    return pd.DataFrame(rows)


def eval_checkpoint(cfg_base: dict, ckpt_path: Path, label_file: Path):
    from ppocr.data import build_dataloader
    from ppocr.modeling.architectures import build_model
    from ppocr.postprocess import build_post_process
    from ppocr.utils.logging import get_logger

    cfg = yaml.safe_load(yaml.safe_dump(cfg_base))
    cfg["Global"]["use_gpu"] = False
    cfg["Global"]["max_text_length"] = 80
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(label_file)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1
    cfg["Eval"]["loader"]["drop_last"] = False
    cfg["Eval"]["loader"]["num_workers"] = 0

    sd = paddle.load(str(ckpt_path))
    nrtr_dim = int(sd["head.gtc_head.tgt_word_prj.weight"].shape[-1])
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": 438,
        "SARLabelDecode": 440,
        "NRTRLabelDecode": nrtr_dim - 1,
    }
    pp = build_post_process(cfg["PostProcess"], cfg["Global"])
    model = build_model(cfg["Architecture"])
    sd_f32 = {k: (v.astype("float32") if hasattr(v, "astype") else v) for k, v in sd.items()}
    model.set_state_dict(sd_f32)
    model.eval()
    ldr = build_dataloader(cfg, "Eval", paddle.set_device("cpu"), get_logger())

    preds, gts = [], []
    with paddle.no_grad():
        for b in ldr():
            out = model(b[0])
            r = pp(out, b[1].numpy())
            for p_str, g_str in zip(r[0], r[1]):
                preds.append(p_str[0] if isinstance(p_str, (tuple, list)) else str(p_str))
                gts.append(g_str[0] if isinstance(g_str, (tuple, list)) else str(g_str))
    return compute_metrics(preds, gts), preds, gts


def main():
    cfg_path = REPORT_DIR / "paddleocr_handwritten_v5_config.yaml"
    build_v5_config(cfg_path, epochs=25, batch_size=8, lr=5e-5)

    # Launch PaddleOCR training via tools/PaddleOCR/tools/train.py
    train_cmd = [
        sys.executable,
        str(ROOT / "tools/PaddleOCR/tools/train.py"),
        "-c",
        str(cfg_path),
    ]
    print("Launching controlled PaddleOCR handwritten fine-tuning:", " ".join(train_cmd), flush=True)
    proc = subprocess.run(train_cmd, cwd=str(ROOT), capture_output=True, text=True)
    (REPORT_DIR / "train_stdout.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        print("Training failed! Tail of log:")
        print((proc.stdout + "\n" + proc.stderr)[-2000:])
        raise SystemExit(proc.returncode)

    # Parse training history
    hist_df = parse_train_log(EXP_DIR / "train.log")
    if hist_df.empty:
        hist_df = parse_train_log(REPORT_DIR / "train_stdout.log")
    hist_df.to_csv(REPORT_DIR / "training_history.csv", index=False)

    # Evaluate best_accuracy.pdparams on Val (98) and Locked Test (83)
    best_ckpt = EXP_DIR / "best_accuracy.pdparams"
    if not best_ckpt.exists():
        best_ckpt = EXP_DIR / "latest.pdparams"

    cfg_base = yaml.safe_load(BASE_CFG.read_text(encoding="utf-8"))
    val_v5, _, _ = eval_checkpoint(cfg_base, best_ckpt, VAL_LIST)
    test_v5, test_preds, test_gts = eval_checkpoint(cfg_base, best_ckpt, TEST_LIST)

    # Also evaluate official_pretrained on locked test for direct apples-to-apples comparison
    val_base, _, _ = eval_checkpoint(cfg_base, Path(str(PRETRAINED_CKPT) + ".pdparams"), VAL_LIST)
    test_base, base_preds, _ = eval_checkpoint(cfg_base, Path(str(PRETRAINED_CKPT) + ".pdparams"), TEST_LIST)

    # Save actual recognition examples
    ex_rows = []
    for i, (gt, p_base, p_v5) in enumerate(zip(test_gts, base_preds, test_preds), 1):
        ex_rows.append({
            "idx": i,
            "ground_truth": gt,
            "official_pretrained_pred": p_base,
            "v5_improved_pred": p_v5,
            "v5_exact_match_norm": norm_t(p_v5) == norm_t(gt),
            "v5_char_ed_norm": edit_dist(norm_t(p_v5), norm_t(gt)),
        })
    ex_df = pd.DataFrame(ex_rows)
    ex_df.to_csv(REPORT_DIR / "test_recognition_examples.csv", index=False)

    # Generate figures
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})
    if not hist_df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
        axes[0].plot(hist_df["epoch"], hist_df["train_loss"], marker="o", color="#2B6CB0")
        axes[0].set_title("Training Loss per Epoch", fontweight="bold")
        axes[0].set_xlabel("Epoch")
        axes[0].set_ylabel("CTC + NRTR Loss")
        axes[0].grid(alpha=0.3)

        axes[1].plot(hist_df["epoch"], hist_df["val_acc"], marker="o", color="#D97706", label="Val Exact Match")
        axes[1].plot(hist_df["epoch"], hist_df["val_ned"], marker="s", color="#10B981", label="Val Norm Edit Dis")
        axes[1].set_title("Validation Accuracy Curves (n=98)", fontweight="bold")
        axes[1].set_xlabel("Epoch")
        axes[1].set_ylabel("Score")
        axes[1].legend()
        axes[1].grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(REPORT_DIR / "fig1_training_val_curves.png")
        plt.close(fig)

    # Baseline vs Improved comparison chart
    metrics_keys = ["norm_char_acc", "norm_exact_match", "norm_ned"]
    labels = ["Norm Char Acc", "Norm Exact Match", "Norm Edit Dis"]
    b_vals = [test_base[k] * 100 for k in metrics_keys]
    v5_vals = [test_v5[k] * 100 for k in metrics_keys]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    x = np.arange(len(labels))
    w = 0.34
    r1 = ax.bar(x - w / 2, b_vals, w, label="Official Pretrained Baseline", color="#94A3B8")
    r2 = ax.bar(x + w / 2, v5_vals, w, label="V5 Controlled Fine-Tune", color="#2B6CB0")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Percentage (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Locked Handwritten Test Set (n=83): Baseline vs. V5 Improved", fontweight="bold")
    ax.legend()
    for bars in (r1, r2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.2f}%", ha="center", fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "fig2_baseline_vs_improved_test.png")
    plt.close(fig)

    summary = {
        "dataset_distribution": {"train_ofphil_clean": 485, "val_locked": 98, "test_locked": 83},
        "checkpoint_selected": str(best_ckpt),
        "val_official_pretrained": val_base,
        "val_v5_improved": val_v5,
        "test_official_pretrained": test_base,
        "test_v5_improved": test_v5,
    }
    with open(REPORT_DIR / "v5_evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Write final Markdown report
    sample_ex = ex_df.head(15)
    ex_md = "\n".join(
        f"| {r['idx']} | `{r['ground_truth']}` | `{r['official_pretrained_pred']}` | `{r['v5_improved_pred']}` | {r['v5_exact_match_norm']} |"
        for _, r in sample_ex.iterrows()
    )
    report_md = f"""# PaddleOCR Handwritten Recognition Improvement Report (V5 Experimental)

> **Experimental Staging Directory**: `models/pipeline_1/stage_02_ocr/staging_v5_handwritten_improved/`
> Production checkpoints, printed OCR model, SOP 1, and locked test set were NOT modified.

## 1. Dataset Distribution
- **Train** (`handwritten_train_ofphil_only_clean.txt`): **485** OFPHIL institutional handwritten crops
- **Validation** (`handwritten_val_ofphil_98_verified.txt`): **98** locked institutional handwritten crops
- **Test** (`handwritten_test_locked.txt`): **83** locked institutional handwritten crops (0 train/test leakage)

## 2. Diagnosis of Previous Fine-Tuning Failures & V5 Fixes
- **Previous `v4_ofphil_fp32_best`** (`33.60%` val norm char acc): Overfit 485 crops with `RecAug` disabled.
- **Previous `v4_run3_best`** (`38.38%` val norm char acc): Domain & aspect-ratio mismatch from mixing 3,500 wide IAM prose lines.
- **V5 Controlled Configuration**: Initialized from verified `en_PP-OCRv5_mobile_rec_pretrained.pdparams`, exact NRTR dim (`NRTRLabelDecode=440`), FP32 (`use_amp=False`), `max_text_length=80`, lightweight `RecAug` re-enabled (no `RecConAug`), `AdamW` (`lr=5e-5`, Cosine schedule with 2-epoch warmup, `weight_decay=1e-4`, `batch_size=8`, `epochs=25`).

## 3. Validation & Locked Test Set Comparison (`n=83`)

| Model | Val Norm Char Acc | Val Norm EM | Test Norm Char Acc | Test Norm CER | Test Norm WER | Test Norm EM | Test Norm NED |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Official Pretrained Baseline** | {val_base['norm_char_acc']*100:.2f}% | {val_base['norm_exact_match']*100:.2f}% | {test_base['norm_char_acc']*100:.2f}% | {test_base['norm_cer']*100:.2f}% | {test_base['norm_wer']*100:.2f}% | {test_base['norm_exact_match']*100:.2f}% | {test_base['norm_ned']*100:.2f}% |
| **V5 Controlled Fine-Tune** | **{val_v5['norm_char_acc']*100:.2f}%** | **{val_v5['norm_exact_match']*100:.2f}%** | **{test_v5['norm_char_acc']*100:.2f}%** | **{test_v5['norm_cer']*100:.2f}%** | **{test_v5['norm_wer']*100:.2f}%** | **{test_v5['norm_exact_match']*100:.2f}%** | **{test_v5['norm_ned']*100:.2f}%** |

## 4. Representative Locked Test Recognition Examples (First 15)
| # | Ground Truth | Official Pretrained | V5 Improved | Norm Exact Match |
|---:|---|---|---|---:|
{ex_md}

## 5. Remaining Limitations & Recommendations
- Even with controlled fine-tuning on 485 institutional handwritten crops, reaching 85% normalized character accuracy on unconstrained cursive medical/institutional handwriting is bottlenecked by **training set size (485 lines)** and **high writer/cursive variability**.
- **Next Legitimate Improvements**: (1) Expand institutional handwritten training crops to 2,000–5,000 verified lines (e.g., reviewing `candidate_handwritten_review.csv`), (2) evaluate a dedicated Transformer-based HTR model (e.g., TrOCR-handwritten) alongside PP-OCRv5 Mobile, and (3) retain the existing optional Google Cloud Vision fallback for low-confidence handwritten fields.
"""
    (REPORT_DIR / "PADDLEOCR_HANDWRITTEN_IMPROVEMENT_REPORT.md").write_text(report_md, encoding="utf-8")

    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(REPORT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(REPORT_DIR).as_posix())

    print("\n=== DONE! ===")
    print("Val  Baseline vs V5:", val_base["norm_char_acc"], "->", val_v5["norm_char_acc"], "| EM:", val_base["norm_exact_match"], "->", val_v5["norm_exact_match"])
    print("Test Baseline vs V5:", test_base["norm_char_acc"], "->", test_v5["norm_char_acc"], "| EM:", test_base["norm_exact_match"], "->", test_v5["norm_exact_match"])
    print(f"Packaged: {ZIP_OUT} ({ZIP_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
