"""
Pipeline 1 Stage 2 — PaddleOCR Printed Text V4 (Controlled Performance Boost)
- Initializes from best V3 checkpoint (finetuned_v3/best_model.pdparams; V3 preserved untouched)
- Fixes val_loss (~47.09 double-softmax bug) by computing val CTCLoss on raw pre-softmax logits
- Gradually unfreezes final PPLCNetV3 backbone block (blocks6 @ 2e-6) + recognition head (@ 1e-5)
- Locks ALL BatchNorm running statistics in .eval() mode (including inside unfrozen blocks6)
- Max 30 epochs, early stopping patience=7, min CER improvement=0.0005, batch_size=8, full train set
- Clean terminal output: epoch, progress, train_loss, val_loss, cer, wer, char_acc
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

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
import train_eval_paddleocr_printed_v2 as v2

V3_BEST_CKPT = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_v3/best_model.pdparams"
CKPT_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_v4"
INFER_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/inference_model_v4"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed_v4"
FIG_DIR = REPORT_DIR / "figures"

for d in (CKPT_DIR, INFER_DIR, REPORT_DIR, FIG_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_H, IMG_W_MAX = 48, 640


def lock_all_batchnorm_eval(model: nn.Layer) -> None:
    """Keep ALL BatchNorm running statistics locked in .eval() mode (even in unfrozen blocks6)."""
    for m in model.sublayers():
        if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D, nn.SyncBatchNorm)):
            m.eval()


def forward_raw_ctc_logits(model: nn.Layer, x: paddle.Tensor) -> paddle.Tensor:
    """Always return raw pre-softmax CTC logits in both train() and eval() modes (fixes val_loss ~47 bug)."""
    feats = model.backbone(x)
    ctc_feats = model.head.ctc_encoder(feats)
    return model.head.ctc_head.fc(ctc_feats)


@paddle.no_grad()
def evaluate_v4(model: nn.Layer, df_sub: pd.DataFrame, chars: list, c2i: dict, batch_size: int = 16):
    model.eval()
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")
    rng = random.Random(SEED)
    preds, refs, lats_ms, losses = [], [], [], []
    paths = [v2.DATA_DIR / p for p in df_sub["crop_rel_path"]]
    texts = [v2.norm_raw(t) for t in df_sub["text"]]

    for i in range(0, len(paths), batch_size):
        b_p, b_t = paths[i : i + batch_size], texts[i : i + batch_size]
        imgs = np.stack([v2.preprocess_crop(p, IMG_W_MAX, False, rng) for p in b_p], axis=0)
        x = paddle.to_tensor(imgs, dtype="float32")
        t0 = time.perf_counter()
        raw_logits = forward_raw_ctc_logits(model, x)
        paddle.device.synchronize()
        dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(b_p))

        preds.extend(v2.ctc_greedy_decode(raw_logits.numpy(), chars))
        refs.extend(b_t)
        lats_ms.extend([dt_ms] * len(b_p))

        enc = [v2.encode_label(t, c2i, raw_logits.shape[1] - 2) for t in b_t]
        valid = [j for j, e in enumerate(enc) if 0 < len(e) < raw_logits.shape[1]]
        if valid:
            ml = max(len(enc[j]) for j in valid)
            lbl_a = np.zeros((len(valid), ml), dtype=np.int32)
            for k_i, j in enumerate(valid):
                lbl_a[k_i, : len(enc[j])] = enc[j]
            sub_l = paddle.gather(raw_logits, paddle.to_tensor(valid, dtype="int32"), axis=0)
            loss = ctc_loss_fn(
                paddle.transpose(sub_l, [1, 0, 2]),
                paddle.to_tensor(lbl_a, dtype="int32"),
                paddle.full([len(valid)], raw_logits.shape[1], dtype="int64"),
                paddle.to_tensor([len(enc[j]) for j in valid], dtype="int64"),
            )
            losses.append(float(loss.item()))

    m = v2.compute_metrics(refs, preds)
    m["loss"] = round(float(np.mean(losses)) if losses else 0.0, 4)
    m["avg_latency_ms"] = round(float(np.mean(lats_ms)), 2)
    return m, preds, lats_ms


def main() -> None:
    random.seed(SEED); np.random.seed(SEED); paddle.seed(SEED)
    paddle.device.set_device("gpu:0")

    if not V3_BEST_CKPT.exists():
        raise FileNotFoundError(f"V3 best checkpoint not found: {V3_BEST_CKPT}")

    chars, c2i = v2.load_char_dict(v2.DICT_PATH)
    df_man = pd.read_csv(v2.DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_tr = df_man[df_man["split"] == "train"].reset_index(drop=True)
    df_va = df_man[df_man["split"] == "val"].reset_index(drop=True)
    df_te = df_man[df_man["split"] == "test"].reset_index(drop=True)

    tr_mask = [0 < len(v2.encode_label(v2.norm_raw(t), c2i, 70)) <= 70 for t in df_tr["text"]]
    df_tr = df_tr[tr_mask].reset_index(drop=True)

    # Initialize from best V3 checkpoint
    model = v2.build_ppocrv5_en_model(len(chars))
    model.set_state_dict(paddle.load(str(V3_BEST_CKPT)))

    # Gradually unfreeze final PPLCNetV3 backbone block (blocks6 @ 2e-6) + recognition head (@ 1e-5)
    backbone_unfrozen, head_params = [], []
    for name, param in model.named_parameters():
        if name.startswith("backbone."):
            if "blocks6" in name:
                param.stop_gradient = False
                backbone_unfrozen.append(param)
            else:
                param.stop_gradient = True
        else:
            param.stop_gradient = False
            head_params.append(param)

    batch_size = 8
    max_epochs = 30
    patience = 7
    min_delta = 0.0005
    head_lr = 1e-5

    steps_per_ep = math.ceil(len(df_tr) / batch_size)
    total_steps = steps_per_ep * max_epochs
    warmup_steps = steps_per_ep * 2
    scheduler = paddle.optimizer.lr.LinearWarmup(
        learning_rate=paddle.optimizer.lr.CosineAnnealingDecay(learning_rate=head_lr, T_max=max(1, total_steps - warmup_steps), eta_min=1e-6),
        warmup_steps=warmup_steps,
        start_lr=2e-6,
        end_lr=head_lr,
    )
    optimizer = paddle.optimizer.AdamW(
        learning_rate=scheduler,
        parameters=[
            {"params": backbone_unfrozen, "learning_rate": 0.2},  # 0.2 * 1e-5 = 2e-6
            {"params": head_params, "learning_rate": 1.0},        # 1e-5
        ],
        weight_decay=1e-4,
        grad_clip=paddle.nn.ClipGradByGlobalNorm(5.0),
    )
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")

    # V3 Starting Baseline on val_mon (n=400) with FIXED consistent val_loss
    df_va_mon = df_va.sample(n=min(400, len(df_va)), random_state=SEED).reset_index(drop=True)
    v3_base_m, _, _ = evaluate_v4(model, df_va_mon, chars, c2i, batch_size=16)
    best_val_cer = v3_base_m["cer"]
    best_epoch = 0
    paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
    print(f"Epoch 00/{max_epochs} [V3 Best Baseline] | val_loss={v3_base_m['loss']:.4f} | cer={v3_base_m['cer']:.4f} | wer={v3_base_m['wer']:.4f} | char_acc={v3_base_m['char_accuracy']*100:.2f}%", flush=True)

    rng = random.Random(SEED)
    tr_paths = [v2.DATA_DIR / p for p in df_tr["crop_rel_path"]]
    tr_texts = [v2.norm_raw(t) for t in df_tr["text"]]
    history = []
    no_improve = 0

    for ep in range(1, max_epochs + 1):
        model.train()
        lock_all_batchnorm_eval(model)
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

            logits = forward_raw_ctc_logits(model, paddle.to_tensor(imgs, dtype="float32"))
            loss = ctc_loss_fn(
                paddle.transpose(logits, [1, 0, 2]),
                paddle.to_tensor(lbl_a, dtype="int32"),
                paddle.full([len(idx)], logits.shape[1], dtype="int64"),
                paddle.to_tensor([len(e) for e in enc], dtype="int64"),
            )
            lv = float(loss.item())
            if not math.isnan(lv) and not math.isinf(lv):
                loss.backward(); optimizer.step(); optimizer.clear_grad(); scheduler.step()
                ep_losses.append(lv)

            if step_i % 100 == 0 or step_i == steps_per_ep:
                pct = 100.0 * step_i / steps_per_ep
                print(f"  Epoch {ep:02d}/{max_epochs} | {pct:5.1f}% ({step_i}/{steps_per_ep}) | train_loss={np.mean(ep_losses[-50:]):.4f}", flush=True)

        val_m, _, _ = evaluate_v4(model, df_va_mon, chars, c2i, batch_size=16)
        peak_vram = paddle.device.cuda.max_memory_allocated() / (1024 ** 2)
        rec = {
            "epoch": ep,
            "train_loss": round(float(np.mean(ep_losses)), 4),
            "val_loss": val_m["loss"],
            "val_cer": val_m["cer"],
            "val_wer": val_m["wer"],
            "val_char_acc": val_m["char_accuracy"],
            "val_exact_match": val_m["exact_match_acc"],
            "peak_vram_mb": round(peak_vram, 1),
        }
        history.append(rec)
        pd.DataFrame(history).to_csv(REPORT_DIR / "training_history_v4.csv", index=False)
        print(f"Epoch {ep:02d}/{max_epochs} [DONE] | train_loss={rec['train_loss']:.4f} | val_loss={rec['val_loss']:.4f} | cer={rec['val_cer']:.4f} | wer={rec['val_wer']:.4f} | char_acc={rec['val_char_acc']*100:.2f}%", flush=True)

        if val_m["cer"] < best_val_cer - min_delta:
            best_val_cer = val_m["cer"]
            best_epoch = ep
            no_improve = 0
            paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
            paddle.save(optimizer.state_dict(), str(CKPT_DIR / "best_optimizer.pdopt"))
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"Early stopping at Epoch {ep:02d} (best_epoch={best_epoch}, best_cer={best_val_cer:.4f})", flush=True)
                break

    paddle.save(model.state_dict(), str(CKPT_DIR / "last_model.pdparams"))

    # Reload best V4 checkpoint, export inference model, evaluate full test (1,481) + 200 benchmark
    model.set_state_dict(paddle.load(str(CKPT_DIR / "best_model.pdparams")))
    model.eval()
    try:
        spec = [paddle.static.InputSpec(shape=[None, 3, IMG_H, IMG_W_MAX], dtype="float32", name="x")]
        paddle.jit.save(model, str(INFER_DIR / "inference"), input_spec=spec)
        infer_ok = True
    except Exception:
        infer_ok = False

    test_m, test_preds, test_lats = evaluate_v4(model, df_te, chars, c2i, batch_size=16)
    df_trocr = pd.read_csv(v2.TROCR_BENCH_CSV, dtype=str).fillna("")
    val_lookup = {(r["file_name"].strip(), v2.norm_raw(r["text"])): r for _, r in df_va.iterrows()}
    df_bench = pd.DataFrame([val_lookup[(r["file_name"].strip(), v2.norm_raw(r["gt"]))] for _, r in df_trocr.iterrows() if (r["file_name"].strip(), v2.norm_raw(r["gt"])) in val_lookup]).reset_index(drop=True)
    bench_m, _, _ = evaluate_v4(model, df_bench, chars, c2i, batch_size=16)

    out = {
        "best_epoch": best_epoch,
        "v3_val_baseline_fixed_loss": v3_base_m,
        "v4_best_val_cer": round(best_val_cer, 4),
        "v4_200_sample_benchmark": bench_m,
        "v4_full_test_1481": test_m,
        "inference_exported": infer_ok,
    }
    (REPORT_DIR / "paddleocr_printed_v4_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    df_out = df_te[["crop_rel_path", "file_name", "doc_category", "authenticity", "text"]].copy()
    df_out["v4_pred"] = test_preds
    df_out["v4_latency_ms"] = np.round(test_lats, 2)
    df_out.to_csv(REPORT_DIR / "v4_test_predictions.csv", index=False)

    df_h = pd.DataFrame(history)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_h["epoch"], df_h["train_loss"], marker="o", label="Train Loss (raw logits)")
    ax.plot(df_h["epoch"], df_h["val_loss"], marker="s", label="Val Loss (raw logits, fixed)")
    ax.set_title("PaddleOCR Printed V4: Consistent Train vs. Val CTC Loss"); ax.set_xlabel("Epoch"); ax.set_ylabel("CTC Loss"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig01_v4_loss.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_h["epoch"], df_h["val_char_acc"] * 100, marker="o", color="#2563eb", label="V4 Val Char Acc (%)")
    ax.axhline(v3_base_m["char_accuracy"] * 100, color="gray", ls="--", label=f"V3 Best ({v3_base_m['char_accuracy']*100:.2f}%)")
    ax.set_title("PaddleOCR Printed V4: Validation Character Accuracy"); ax.set_xlabel("Epoch"); ax.set_ylabel("Char Acc (%)"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig02_v4_val_acc.png", dpi=300); plt.close(fig)

    print(f"\nFINAL V4 TEST (n=1481) | cer={test_m['cer']:.4f} | wer={test_m['wer']:.4f} | char_acc={test_m['char_accuracy']*100:.2f}%", flush=True)


if __name__ == "__main__":
    main()
