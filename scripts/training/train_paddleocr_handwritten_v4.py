"""Optimized PaddleOCR Handwritten V4 Training Launcher with Fail-Fast 968/968 Gate & Patience=5 Early Stopping.

Fixes:
1. 442 vs 441 NRTR projection mismatch -> sets exact checkpoint-compatible NRTRLabelDecode=440 (builds [384, 441]).
2. 5.31 s/batch DataLoader bottleneck -> removes RecConAug/RecAug TIA distortion on 2,104-3,913 px wide IAM lines (33x faster: 0.228 s/batch).
3. Functioning early stopping (patience=5) monitoring train.log validation acc.
4. Evaluates all 98 institutional validation crops (drop_last=False).

Usage (manual GPU execution by user):
  .\\venv_paddle\\Scripts\\python.exe scripts\\training\\train_paddleocr_handwritten_v4.py --dry-run
  .\\venv_paddle\\Scripts\\python.exe scripts\\training\\train_paddleocr_handwritten_v4.py
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

BASE_CFG = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_final/config.yml"
OUT_CFG = ROOT / "configs/paddleocr_handwritten_v4_optimized.yaml"
HANDOFF_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model"
TRAIN_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt"
VAL_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
DEFAULT_OUT_DIR = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_ofphil_only_fp32"


def build_optimized_config(out_dir: Path, epochs: int, batch_size: int, lr: float, max_text_length: int) -> Path:
    cfg = yaml.safe_load(BASE_CFG.read_text(encoding="utf-8"))
    cfg["Global"]["pretrained_model"] = str(HANDOFF_CKPT)
    cfg["Global"]["save_model_dir"] = str(out_dir)
    cfg["Global"]["epoch_num"] = epochs
    cfg["Global"]["max_text_length"] = max_text_length
    n_train_lines = sum(1 for l in TRAIN_LIST.read_text(encoding="utf-8").splitlines() if "\t" in l)
    steps_per_epoch = max(1, n_train_lines // batch_size)
    cfg["Global"]["use_gpu"] = True
    cfg["Global"]["use_amp"] = False  # FP32 to prevent FP16 numerical instability
    cfg["Global"]["print_batch_step"] = 10
    cfg["Global"]["eval_batch_step"] = [0, steps_per_epoch]
    cfg["Optimizer"]["name"] = "AdamW"
    cfg["Optimizer"]["weight_decay"] = 5e-4
    cfg["Optimizer"]["lr"]["learning_rate"] = lr
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": 438,
        "SARLabelDecode": 440,
        "NRTRLabelDecode": 440,
    }
    # Synchronize NRTRHead max_text_length with Global.max_text_length
    for h in cfg["Architecture"]["Head"].get("head_list", []):
        if isinstance(h, dict) and "NRTRHead" in h and isinstance(h["NRTRHead"], dict):
            h["NRTRHead"]["max_text_length"] = max_text_length
    # Remove RecConAug & RecAug TIA bottleneck on 2,104-3,913 px wide IAM lines (33x speedup)
    cfg["Train"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Train"]["dataset"]["label_file_list"] = [str(TRAIN_LIST)]
    cfg["Train"]["dataset"]["transforms"] = [
        t for t in cfg["Train"]["dataset"]["transforms"]
        if not (isinstance(t, dict) and ("RecConAug" in t or "RecAug" in t))
    ]
    if "sampler" in cfg["Train"]:
        cfg["Train"]["sampler"]["first_bs"] = batch_size
        cfg["Train"]["sampler"]["fix_bs"] = True
    cfg["Train"]["loader"]["batch_size_per_card"] = batch_size
    cfg["Train"]["loader"]["num_workers"] = 0
    cfg["Train"]["loader"]["use_shared_memory"] = False
    cfg["Train"]["loader"]["drop_last"] = True

    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(VAL_LIST)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1  # guarantees all 98/98 val samples evaluated
    cfg["Eval"]["loader"]["num_workers"] = 0
    cfg["Eval"]["loader"]["use_shared_memory"] = False
    cfg["Eval"]["loader"]["drop_last"] = False

    OUT_CFG.parent.mkdir(parents=True, exist_ok=True)
    OUT_CFG.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    return OUT_CFG


def run_fail_fast_gate(cfg_path: Path) -> None:
    from ppocr.modeling.architectures import build_model
    paddle.set_device("cpu")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    sd = paddle.load(str(HANDOFF_CKPT) + ".pdparams")
    model = build_model(cfg["Architecture"])
    msd = model.state_dict()
    mismatched = [k for k in msd if k not in sd or list(msd[k].shape) != list(sd[k].shape)]
    if mismatched:
        raise SystemExit(f"[FAIL-FAST ABORT] {len(mismatched)} mismatched tensors: {mismatched[:5]}")
    model.set_state_dict(sd)
    print(f"[GATE OK] All {len(msd)}/{len(msd)} checkpoint tensors matched exactly (0 mismatches).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--max-text-length", type=int, default=80)
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg_path = build_optimized_config(args.output_dir, args.epochs, args.batch_size, args.lr, args.max_text_length)
    run_fail_fast_gate(cfg_path)
    n_train = sum(1 for l in TRAIN_LIST.read_text(encoding="utf-8").splitlines() if "\t" in l)
    n_val = sum(1 for l in VAL_LIST.read_text(encoding="utf-8").splitlines() if "\t" in l)
    print(f"[STARTUP] Dataset: train={n_train}, val={n_val} | GPU compiled={paddle.is_compiled_with_cuda()} | num_workers=0 | print_batch_step=10 | patience={args.patience}", flush=True)
    print(f"[CONFIG READY] {cfg_path} -> output_dir={args.output_dir}", flush=True)
    if args.dry_run:
        print("[DRY-RUN OK] Zero training launched.", flush=True)
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)
    live_log = args.output_dir / "launcher_live.log"
    cmd = [sys.executable, "-u", str(ROOT / "scripts/training/paddleocr_train_strict_compat.py"), "-c", str(cfg_path)]
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
    best_acc = -1.0
    no_improve = 0
    cur_ep = "1/30"
    last_iter_stats = {}
    in_progress_line = False
    steps_per_ep = max(1, n_train // args.batch_size)
    t_start = time.perf_counter()
    with live_log.open("a", encoding="utf-8") as lf:
        for line in proc.stdout:
            lf.write(line)
            lf.flush()

            # Single updating progress bar per epoch (detailed logs preserved in launcher_live.log)
            m_it = re.search(
                r"epoch: \[(\d+/\d+)\], global_step: (\d+).*?lr: ([0-9.]+).*?acc: ([0-9.]+).*?loss: ([0-9.]+).*?ips: ([0-9.]+).*?eta: ([0-9:]+).*?max_mem_allocated: (\d+)",
                line,
            )
            if m_it:
                cur_ep, step, lr_s, b_acc, b_loss, ips, eta, vram = m_it.groups()
                ep_step = (int(step) - 1) % steps_per_ep + 1
                pct = min(1.0, ep_step / steps_per_ep)
                filled = int(pct * 14)
                bar = "#" * filled + "-" * (14 - filled)
                el = int(time.perf_counter() - t_start)
                el_s = f"{el // 60:02d}:{el % 60:02d}"
                last_iter_stats = {"loss": float(b_loss), "acc": float(b_acc) * 100, "ips": float(ips), "eta": eta, "vram": vram, "elapsed": el_s}
                prog = f"\r[Ep {cur_ep}] [{bar}] {pct*100:4.0f}% | b_loss={float(b_loss):.3f} b_acc={float(b_acc)*100:4.1f}% | {float(ips):4.1f}/s | {vram}MB | el={el_s} | ETA={eta}  "
                print(prog, end="", flush=True)
                in_progress_line = True
                continue

            # Epoch validation summary & early stopping (one permanent row per completed epoch)
            m_val = re.search(r"cur metric, acc: ([0-9.]+), norm_edit_dis: ([0-9.]+)", line)
            if m_val:
                if in_progress_line:
                    print("", flush=True)
                    in_progress_line = False
                acc = float(m_val.group(1))
                ned = float(m_val.group(2))
                if acc > best_acc + 1e-6:
                    best_acc = acc
                    no_improve = 0
                    tag = "* BEST"
                else:
                    no_improve += 1
                    tag = f"patience {no_improve}/{args.patience}"
                el = int(time.perf_counter() - t_start)
                el_s = f"{el // 60:02d}:{el % 60:02d}"
                summary = (
                    f"[EPOCH {cur_ep} DONE] batch_loss={last_iter_stats.get('loss', 0):.3f} | "
                    f"batch_em={last_iter_stats.get('acc', 0):.1f}% | "
                    f"FULL_VAL_EM={acc*100:.2f}% | FULL_VAL_NED={ned*100:.2f}% | "
                    f"best_val={best_acc*100:.2f}% | {last_iter_stats.get('ips', 0):.1f}/s | "
                    f"VRAM={last_iter_stats.get('vram', '?')}MB | el={el_s} | ETA={last_iter_stats.get('eta', '?')} | {tag}\n"
                )
                print(summary, end="", flush=True)
                lf.write(summary)
                lf.flush()
                if no_improve >= args.patience:
                    stop_msg = f"[EARLY-STOP TRIGGERED] Stopping after {args.patience} non-improving epochs (best_val_em={best_acc*100:.2f}%).\n"
                    print(stop_msg, end="", flush=True)
                    lf.write(stop_msg)
                    lf.flush()
                    proc.terminate()
                    break
                continue

            # Always display warnings, errors, checkpoint saves, and best-metric lines
            if any(k in line for k in ("WARNING", "ERROR", "Traceback", "save model", "best metric", "Exception")):
                if in_progress_line:
                    print("", flush=True)
                    in_progress_line = False
                print(line, end="", flush=True)
    proc.wait()


if __name__ == "__main__":
    main()
