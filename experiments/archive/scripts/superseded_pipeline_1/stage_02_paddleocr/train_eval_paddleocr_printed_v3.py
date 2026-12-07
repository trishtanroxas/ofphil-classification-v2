"""
Pipeline 1 Stage 2 — PaddleOCR Printed Text V3 (Recovery & Clean Overnight Training)
Fixes V2 root cause: locks frozen PPLCNetV3 BatchNorm layers in .eval() mode so
running mean/variance never drift on batch_size=8.
Clean terminal output: epoch, progress, train_loss, val_loss, cer, wer, char_acc.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
import warnings
from pathlib import Path

os.environ["GLOG_minloglevel"] = "3"
os.environ["FLAGS_call_stack_level"] = "0"
warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paddle
import paddle.nn as nn
import pandas as pd
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
import train_eval_paddleocr_printed_v2 as v2

CKPT_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_v3"
INFER_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/inference_model_v3"
CFG_OUT = ROOT / "experiments/configs/pipeline_1/paddleocr_printed_rec_v3_config.yaml"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed_v3"
FIG_DIR = REPORT_DIR / "figures"

for d in (CKPT_DIR, INFER_DIR, CFG_OUT.parent, REPORT_DIR, FIG_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_H, IMG_W_MAX = 48, 640


def set_frozen_bn_eval(model: nn.Layer) -> None:
    """Keep frozen backbone BatchNorm running stats 100% locked."""
    model.backbone.eval()
    for m in model.backbone.sublayers():
        if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D, nn.SyncBatchNorm)):
            m.eval()


def main() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    paddle.seed(SEED)
    paddle.device.set_device("gpu:0")

    chars, c2i = v2.load_char_dict(v2.DICT_PATH)
    df_man = pd.read_csv(v2.DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_tr = df_man[df_man["split"] == "train"].reset_index(drop=True)
    df_va = df_man[df_man["split"] == "val"].reset_index(drop=True)
    df_te = df_man[df_man["split"] == "test"].reset_index(drop=True)

    # Use ALL valid printed training crops (<= 70 chars fits T=80 CTC steps)
    tr_mask = [0 < len(v2.encode_label(v2.norm_raw(t), c2i, 70)) <= 70 for t in df_tr["text"]]
    df_tr = df_tr[tr_mask].reset_index(drop=True)

    # Resume from saved best_model.pdparams (Epoch 9) if present; otherwise load official pretrained
    model = v2.build_ppocrv5_en_model(len(chars))
    resume_ckpt = CKPT_DIR / "best_model.pdparams"
    start_epoch = 1
    if resume_ckpt.exists():
        model.set_state_dict(paddle.load(str(resume_ckpt)))
        start_epoch = 10
        print(f"Resumed from {resume_ckpt.name} -> starting at Epoch {start_epoch:02d}/{50}", flush=True)
    else:
        state = paddle.load(str(v2.PRETRAINED_PATH))
        m_state = model.state_dict()
        matched = {k: v for k, v in state.items() if k in m_state and list(v.shape) == list(m_state[k].shape)}
        model.set_state_dict(matched)

    # Freeze PPLCNetV3 backbone & lock BatchNorm stats
    for p in model.backbone.parameters():
        p.stop_gradient = True
    head_params = [p for p in model.parameters() if not p.stop_gradient]
    set_frozen_bn_eval(model)

    batch_size = 8
    max_epochs = 50
    patience = 5
    lr = 1e-5

    steps_per_ep = math.ceil(len(df_tr) / batch_size)
    total_steps = steps_per_ep * max_epochs
    warmup_steps = steps_per_ep
    scheduler = paddle.optimizer.lr.LinearWarmup(
        learning_rate=paddle.optimizer.lr.CosineAnnealingDecay(learning_rate=lr, T_max=max(1, total_steps - warmup_steps), eta_min=1e-6),
        warmup_steps=warmup_steps,
        start_lr=2e-6,
        end_lr=lr,
    )
    optimizer = paddle.optimizer.AdamW(
        learning_rate=scheduler,
        parameters=head_params,
        weight_decay=1e-4,
        grad_clip=paddle.nn.ClipGradByGlobalNorm(5.0),
    )
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")

    # Save V3 config
    CFG_OUT.write_text(yaml.safe_dump({
        "model": "en_PP-OCRv5_mobile_rec (V3 — Frozen Backbone + Locked BN + Full Train Set)",
        "train_samples_per_epoch": len(df_tr),
        "val_samples": len(df_va),
        "test_samples": len(df_te),
        "input_shape": [3, IMG_H, IMG_W_MAX],
        "batch_size": batch_size,
        "head_lr": lr,
        "max_epochs": max_epochs,
        "early_stopping_patience": patience,
        "bn_locked_eval": True,
        "seed": SEED,
    }, sort_keys=False), encoding="utf-8")

    # Baseline pretrained validation check (n=400 deterministic val subset)
    df_va_mon = df_va.sample(n=min(400, len(df_va)), random_state=SEED).reset_index(drop=True)
    base_val_m, _, _ = v2.evaluate_split(model, df_va_mon, chars, c2i, max_w=IMG_W_MAX, batch_size=16)
    best_val_cer = base_val_m["cer"]
    paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
    print(f"Epoch 00/{max_epochs} [Pretrained Baseline] | val_loss={base_val_m['loss']:.4f} | cer={base_val_m['cer']:.4f} | wer={base_val_m['wer']:.4f} | char_acc={base_val_m['char_accuracy']*100:.2f}%", flush=True)

    rng = random.Random(SEED)
    tr_paths = [v2.DATA_DIR / p for p in df_tr["crop_rel_path"]]
    tr_texts = [v2.norm_raw(t) for t in df_tr["text"]]
    history = []
    no_improve = 0
    best_epoch = 0

    for ep in range(start_epoch, max_epochs + 1):
        model.train()
        set_frozen_bn_eval(model)
        order = list(range(len(tr_paths)))
        rng.shuffle(order)
        ep_losses = []

        for step_i, start in enumerate(range(0, len(order), batch_size), start=1):
            idx = order[start : start + batch_size]
            imgs = np.stack([v2.preprocess_crop(tr_paths[j], IMG_W_MAX, True, rng) for j in idx], axis=0)
            enc = [v2.encode_label(tr_texts[j], c2i, 70) for j in idx]
            ml = max(len(e) for e in enc)
            lbl_a = np.zeros((len(idx), ml), dtype=np.int32)
            for k_i, e in enumerate(enc):
                lbl_a[k_i, : len(e)] = e

            logits = v2.forward_ctc(model, paddle.to_tensor(imgs, dtype="float32"))
            loss = ctc_loss_fn(
                paddle.transpose(logits, [1, 0, 2]),
                paddle.to_tensor(lbl_a, dtype="int32"),
                paddle.full([len(idx)], logits.shape[1], dtype="int64"),
                paddle.to_tensor([len(e) for e in enc], dtype="int64"),
            )
            lv = float(loss.item())
            if not math.isnan(lv) and not math.isinf(lv):
                loss.backward()
                optimizer.step()
                optimizer.clear_grad()
                scheduler.step()
                ep_losses.append(lv)

            if step_i % 100 == 0 or step_i == steps_per_ep:
                pct = 100.0 * step_i / steps_per_ep
                print(f"  Epoch {ep:02d}/{max_epochs} | {pct:5.1f}% ({step_i}/{steps_per_ep}) | train_loss={np.mean(ep_losses[-50:]):.4f}", flush=True)

        val_m, _, _ = v2.evaluate_split(model, df_va_mon, chars, c2i, max_w=IMG_W_MAX, batch_size=16)
        rec = {
            "epoch": ep,
            "train_loss": round(float(np.mean(ep_losses)), 4),
            "val_loss": val_m["loss"],
            "val_cer": val_m["cer"],
            "val_wer": val_m["wer"],
            "val_char_acc": val_m["char_accuracy"],
            "val_exact_match": val_m["exact_match_acc"],
        }
        history.append(rec)
        pd.DataFrame(history).to_csv(REPORT_DIR / "training_history_v3.csv", index=False)
        print(
            f"Epoch {ep:02d}/{max_epochs} [DONE] | train_loss={rec['train_loss']:.4f} | val_loss={rec['val_loss']:.4f} | cer={rec['val_cer']:.4f} | wer={rec['val_wer']:.4f} | char_acc={rec['val_char_acc']*100:.2f}%",
            flush=True,
        )

        if val_m["cer"] < best_val_cer - 1e-4:
            best_val_cer = val_m["cer"]
            best_epoch = ep
            no_improve = 0
            paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"Early stopping at Epoch {ep:02d} (best_epoch={best_epoch}, best_cer={best_val_cer:.4f})", flush=True)
                break

    paddle.save(model.state_dict(), str(CKPT_DIR / "last_model.pdparams"))
    df_hist = pd.DataFrame(history)
    df_hist.to_csv(REPORT_DIR / "training_history_v3.csv", index=False)

    # Reload best checkpoint, export inference model, evaluate on full test (n=1,481) + 200 benchmark
    model.set_state_dict(paddle.load(str(CKPT_DIR / "best_model.pdparams")))
    model.eval()
    try:
        spec = [paddle.static.InputSpec(shape=[None, 3, IMG_H, IMG_W_MAX], dtype="float32", name="x")]
        paddle.jit.save(model, str(INFER_DIR / "inference"), input_spec=spec)
        infer_ok = True
    except Exception:
        infer_ok = False

    test_m, test_preds, test_lats = v2.evaluate_split(model, df_te, chars, c2i, max_w=IMG_W_MAX, batch_size=16)
    df_trocr = pd.read_csv(v2.TROCR_BENCH_CSV, dtype=str).fillna("")
    val_lookup = {(r["file_name"].strip(), v2.norm_raw(r["text"])): r for _, r in df_va.iterrows()}
    df_bench = pd.DataFrame([val_lookup[(r["file_name"].strip(), v2.norm_raw(r["gt"]))] for _, r in df_trocr.iterrows() if (r["file_name"].strip(), v2.norm_raw(r["gt"])) in val_lookup]).reset_index(drop=True)
    bench_m, _, _ = v2.evaluate_split(model, df_bench, chars, c2i, max_w=IMG_W_MAX, batch_size=16)

    improved_over_base = best_val_cer < base_val_m["cer"] - 1e-4
    if improved_over_base and test_m["char_accuracy"] >= 0.90:
        status = "READY"
    elif improved_over_base:
        status = "READY WITH LIMITATIONS"
    else:
        status = "NOT READY"

    out = {
        "final_status": status,
        "best_epoch": best_epoch,
        "pretrained_val_baseline": base_val_m,
        "v3_best_val_cer": round(best_val_cer, 4),
        "v3_200_sample_benchmark": bench_m,
        "v3_full_test_1481": test_m,
        "inference_exported": infer_ok,
    }
    (REPORT_DIR / "paddleocr_printed_v3_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    df_out = df_te[["crop_rel_path", "file_name", "doc_category", "authenticity", "text"]].copy()
    df_out["v3_pred"] = test_preds
    df_out["v3_latency_ms"] = np.round(test_lats, 2)
    df_out.to_csv(REPORT_DIR / "v3_test_predictions.csv", index=False)

    # Save clean learning curves (300 DPI)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_hist["epoch"], df_hist["train_loss"], marker="o", label="Train Loss")
    ax.plot(df_hist["epoch"], df_hist["val_loss"], marker="s", label="Val Loss")
    ax.set_title("PaddleOCR V3: Train vs. Val Loss"); ax.set_xlabel("Epoch"); ax.set_ylabel("CTC Loss"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig01_v3_loss.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_hist["epoch"], df_hist["val_char_acc"] * 100, marker="o", color="#2563eb", label="Val Char Acc (%)")
    ax.axhline(base_val_m["char_accuracy"] * 100, color="gray", ls="--", label=f"Pretrained ({base_val_m['char_accuracy']*100:.2f}%)")
    ax.set_title("PaddleOCR V3: Validation Character Accuracy"); ax.set_xlabel("Epoch"); ax.set_ylabel("Char Acc (%)"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig02_v3_val_acc.png", dpi=300); plt.close(fig)

    print(
        f"\nFINAL TEST (n=1481) | cer={test_m['cer']:.4f} | wer={test_m['wer']:.4f} | char_acc={test_m['char_accuracy']*100:.2f}% | STATUS={status}",
        flush=True,
    )


if __name__ == "__main__":
    main()
