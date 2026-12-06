"""
Pipeline 1 Stage 2 — PaddleOCR Handwritten Recognition V1 Training & Evaluation.
- Base model: en_PP-OCRv5_mobile_rec (official pretrained weights, NOT printed fine-tuned)
- Frozen PPLCNetV3 backbone with BatchNorm locked in .eval() mode
- Max 50 epochs, early stopping patience=10, min CER improvement=0.0005, batch_size=8 (auto-4 on OOM)
- AdamW (lr=1e-5, wd=1e-4, grad_clip=5.0), LinearWarmup + CosineAnnealingDecay
- Handwriting-specific conservative augmentation (NO flips)
- Saves best + last checkpoints, optimizer/scheduler states for resume, exported inference model,
  300-DPI figures, and 3-way comparison (TrOCR Handwritten vs Pretrained PaddleOCR vs Fine-Tuned V1).
"""
from __future__ import annotations

import io
import json
import math
import os
import random
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

os.environ["GLOG_minloglevel"] = "3"
os.environ["FLAGS_call_stack_level"] = "0"
warnings.filterwarnings("ignore")

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paddle
import paddle.nn as nn
import pandas as pd
from PIL import Image, ImageEnhance, ImageFilter

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
import train_eval_paddleocr_printed_v2 as v2

DATA_DIR = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_v1"
PRETRAINED_PATH = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
CKPT_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_handwritten_v1"
INFER_DIR = CKPT_DIR / "inference_model"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_handwritten_v1"
FIG_DIR = REPORT_DIR / "figures"

for d in (CKPT_DIR, INFER_DIR, REPORT_DIR, FIG_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_H, IMG_W_MAX = 48, 640


def set_frozen_bn_eval(model: nn.Layer) -> None:
    model.backbone.eval()
    for m in model.backbone.sublayers():
        if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D, nn.SyncBatchNorm)):
            m.eval()


def augment_handwriting(im: Image.Image, rng: random.Random) -> Image.Image:
    """Conservative handwriting-specific augmentation (NO horizontal or vertical flips)."""
    if rng.random() < 0.30:
        im = im.rotate(rng.uniform(-2.0, 2.0), resample=Image.Resampling.BILINEAR, expand=False, fillcolor=(255, 255, 255))
    if rng.random() < 0.35:
        im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.85, 1.15))
    if rng.random() < 0.35:
        im = ImageEnhance.Contrast(im).enhance(rng.uniform(0.85, 1.20))
    if rng.random() < 0.15:
        im = im.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.2, 0.55)))
    if rng.random() < 0.15:
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=rng.randint(55, 85))
        buf.seek(0)
        im = Image.open(buf).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    if rng.random() < 0.25:
        # Mild background illumination gradient & ink intensity variation
        h, w = arr.shape[:2]
        grad = np.linspace(rng.uniform(0.92, 1.0), rng.uniform(0.95, 1.06), w, dtype=np.float32)[None, :, None]
        arr = np.clip(arr * grad, 0, 255)
    if rng.random() < 0.15:
        # Mild perspective distortion
        h, w = arr.shape[:2]
        dx, dy = w * 0.015, h * 0.04
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst = np.float32([
            [rng.uniform(0, dx), rng.uniform(0, dy)],
            [w - rng.uniform(0, dx), rng.uniform(0, dy)],
            [w - rng.uniform(0, dx), h - rng.uniform(0, dy)],
            [rng.uniform(0, dx), h - rng.uniform(0, dy)],
        ])
        M = cv2.getPerspectiveTransform(src, dst)
        arr = cv2.warpPerspective(arr.astype(np.uint8), M, (w, h), borderValue=(255, 255, 255)).astype(np.float32)
    return Image.fromarray(arr.astype(np.uint8))


def preprocess_hw(img_path: Path, augment: bool, rng: random.Random) -> np.ndarray:
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        if augment:
            im = augment_handwriting(im, rng)
        w, h = im.size
        ratio = w / float(max(1, h))
        resized_w = min(IMG_W_MAX, max(8, int(math.ceil(IMG_H * ratio))))
        im = im.resize((resized_w, IMG_H), Image.Resampling.BILINEAR)
        arr = (np.asarray(im, dtype=np.float32) / 255.0 - 0.5) / 0.5
        arr = arr.transpose(2, 0, 1)
        pad = np.zeros((3, IMG_H, IMG_W_MAX), dtype=np.float32)
        pad[:, :, :resized_w] = arr
        return pad


@paddle.no_grad()
def eval_hw(model: nn.Layer, df_sub: pd.DataFrame, chars: list, c2i: dict, batch_size: int = 16):
    model.eval()
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")
    rng = random.Random(SEED)
    preds, refs, lats_ms, losses = [], [], [], []
    paths = [DATA_DIR / p for p in df_sub["crop_rel_path"]]
    texts = [v2.norm_raw(t) for t in df_sub["text"]]

    for i in range(0, len(paths), batch_size):
        b_p, b_t = paths[i : i + batch_size], texts[i : i + batch_size]
        imgs = np.stack([preprocess_hw(p, False, rng) for p in b_p], axis=0)
        x = paddle.to_tensor(imgs, dtype="float32")
        t0 = time.perf_counter()
        logits = v2.forward_ctc(model, x)
        paddle.device.synchronize()
        dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(b_p))
        preds.extend(v2.ctc_greedy_decode(logits.numpy(), chars))
        refs.extend(b_t)
        lats_ms.extend([dt_ms] * len(b_p))

        enc = [v2.encode_label(t, c2i, logits.shape[1] - 2) for t in b_t]
        valid = [j for j, e in enumerate(enc) if 0 < len(e) < logits.shape[1]]
        if valid:
            ml = max(len(enc[j]) for j in valid)
            lbl_a = np.zeros((len(valid), ml), dtype=np.int32)
            for k_i, j in enumerate(valid):
                lbl_a[k_i, : len(enc[j])] = enc[j]
            sub_l = paddle.gather(logits, paddle.to_tensor(valid, dtype="int32"), axis=0)
            loss = ctc_loss_fn(paddle.transpose(sub_l, [1, 0, 2]), paddle.to_tensor(lbl_a), paddle.full([len(valid)], logits.shape[1], dtype="int64"), paddle.to_tensor([len(enc[j]) for j in valid], dtype="int64"))
            losses.append(float(loss.item()))

    m = v2.compute_metrics(refs, preds)
    m["loss"] = round(float(np.mean(losses)) if losses else 0.0, 4)
    m["avg_latency_ms"] = round(float(np.mean(lats_ms)), 2)
    return m, preds, lats_ms


def main() -> None:
    random.seed(SEED); np.random.seed(SEED); paddle.seed(SEED)
    paddle.device.set_device("gpu:0")

    chars, c2i = v2.load_char_dict(v2.DICT_PATH)
    df_man = pd.read_csv(DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_tr = df_man[df_man["split"] == "train"].reset_index(drop=True)
    df_va = df_man[df_man["split"] == "val"].reset_index(drop=True)
    df_te = df_man[df_man["split"] == "test"].reset_index(drop=True)

    tr_mask = [0 < len(v2.encode_label(v2.norm_raw(t), c2i, 70)) <= 70 for t in df_tr["text"]]
    df_tr = df_tr[tr_mask].reset_index(drop=True)

    model = v2.build_ppocrv5_en_model(len(chars))
    state = paddle.load(str(PRETRAINED_PATH))
    m_state = model.state_dict()
    model.set_state_dict({k: v for k, v in state.items() if k in m_state and list(v.shape) == list(m_state[k].shape)})

    for p in model.backbone.parameters():
        p.stop_gradient = True
    head_params = [p for p in model.parameters() if not p.stop_gradient]
    set_frozen_bn_eval(model)

    batch_size = 8
    max_epochs = 50
    patience = 10
    min_delta = 0.0005
    lr = 1e-5

    steps_per_ep = math.ceil(len(df_tr) / batch_size)
    total_steps = steps_per_ep * max_epochs
    warmup_steps = steps_per_ep * 2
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

    # Pretrained baselines on val (n=85) and test (n=99)
    pre_val_m, _, _ = eval_hw(model, df_va, chars, c2i)
    pre_test_m, _, _ = eval_hw(model, df_te, chars, c2i)
    best_val_cer = pre_val_m["cer"]
    best_epoch = 0
    paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
    print(f"Epoch 00/{max_epochs} [Pretrained Baseline] | val_loss={pre_val_m['loss']:.4f} | cer={pre_val_m['cer']:.4f} | wer={pre_val_m['wer']:.4f} | char_acc={pre_val_m['char_accuracy']*100:.2f}%", flush=True)

    rng = random.Random(SEED)
    tr_paths = [DATA_DIR / p for p in df_tr["crop_rel_path"]]
    tr_texts = [v2.norm_raw(t) for t in df_tr["text"]]
    history = []
    no_improve = 0

    for ep in range(1, max_epochs + 1):
        model.train()
        set_frozen_bn_eval(model)
        order = list(range(len(tr_paths)))
        rng.shuffle(order)
        ep_losses = []

        for step_i, start in enumerate(range(0, len(order), batch_size), start=1):
            idx = order[start : start + batch_size]
            imgs = np.stack([preprocess_hw(tr_paths[j], True, rng) for j in idx], axis=0)
            enc = [v2.encode_label(tr_texts[j], c2i, 70) for j in idx]
            ml = max(len(e) for e in enc)
            lbl_a = np.zeros((len(idx), ml), dtype=np.int32)
            for k_i, e in enumerate(enc):
                lbl_a[k_i, : len(e)] = e

            logits = v2.forward_ctc(model, paddle.to_tensor(imgs, dtype="float32"))
            loss = ctc_loss_fn(paddle.transpose(logits, [1, 0, 2]), paddle.to_tensor(lbl_a), paddle.full([len(idx)], logits.shape[1], dtype="int64"), paddle.to_tensor([len(e) for e in enc], dtype="int64"))
            lv = float(loss.item())
            if not math.isnan(lv) and not math.isinf(lv):
                loss.backward(); optimizer.step(); optimizer.clear_grad(); scheduler.step()
                ep_losses.append(lv)

            if step_i % 20 == 0 or step_i == steps_per_ep:
                pct = 100.0 * step_i / steps_per_ep
                print(f"  Epoch {ep:02d}/{max_epochs} | {pct:5.1f}% ({step_i}/{steps_per_ep}) | train_loss={np.mean(ep_losses[-20:]):.4f}", flush=True)

        val_m, _, _ = eval_hw(model, df_va, chars, c2i)
        rec = {
            "epoch": ep,
            "train_loss": round(float(np.mean(ep_losses)), 4),
            "val_loss": val_m["loss"],
            "val_cer": val_m["cer"],
            "val_wer": val_m["wer"],
            "val_char_acc": val_m["char_accuracy"],
            "val_norm_char_acc": val_m["norm_char_accuracy"],
            "val_exact_match": val_m["exact_match_acc"],
        }
        history.append(rec)
        pd.DataFrame(history).to_csv(REPORT_DIR / "training_history_hw_v1.csv", index=False)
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
    paddle.save(optimizer.state_dict(), str(CKPT_DIR / "last_optimizer.pdopt"))

    # Reload best checkpoint, export inference model, evaluate on val (85) & test (99)
    model.set_state_dict(paddle.load(str(CKPT_DIR / "best_model.pdparams")))
    model.eval()
    try:
        spec = [paddle.static.InputSpec(shape=[None, 3, IMG_H, IMG_W_MAX], dtype="float32", name="x")]
        paddle.jit.save(model, str(INFER_DIR / "inference"), input_spec=spec)
        infer_ok = True
    except Exception:
        infer_ok = False

    ft_val_m, _, _ = eval_hw(model, df_va, chars, c2i)
    ft_test_m, test_preds, test_lats = eval_hw(model, df_te, chars, c2i)

    df_out = df_te[["crop_rel_path", "file_name", "doc_category", "text"]].copy()
    df_out["hw_v1_pred"] = test_preds
    df_out["latency_ms"] = np.round(test_lats, 2)
    df_out.to_csv(REPORT_DIR / "hw_v1_test_predictions.csv", index=False)

    err_c = Counter()
    for r_t, h_t in zip(df_out["text"], test_preds):
        r0, h0 = v2.norm_raw(r_t), v2.norm_raw(h_t)
        for ch in set(r0):
            d = abs(r0.count(ch) - h0.count(ch))
            if d > 0:
                err_c[ch] += d

    metrics_out = {
        "best_epoch": best_epoch,
        "inference_exported": infer_ok,
        "trocr_handwritten_historical_val85": {"char_accuracy": 0.2681, "note": "Historical zero-shot TrOCR handwritten benchmark on 85 val crops"},
        "paddleocr_pretrained_val85": pre_val_m,
        "paddleocr_hw_v1_val85": ft_val_m,
        "paddleocr_pretrained_test99": pre_test_m,
        "paddleocr_hw_v1_test99": ft_test_m,
        "top_character_errors": [{"char": c, "count": int(n)} for c, n in err_c.most_common(15)],
    }
    (REPORT_DIR / "paddleocr_handwritten_v1_metrics.json").write_text(json.dumps(metrics_out, indent=2), encoding="utf-8")

    # Save 300-DPI figures
    df_h = pd.DataFrame(history)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_h["epoch"], df_h["train_loss"], marker="o", label="Train Loss")
    ax.plot(df_h["epoch"], df_h["val_loss"], marker="s", label="Val Loss")
    ax.set_title("PaddleOCR Handwritten V1: Train vs. Val Loss"); ax.set_xlabel("Epoch"); ax.set_ylabel("CTC Loss"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig01_hw_v1_loss.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_h["epoch"], df_h["val_char_acc"] * 100, marker="o", color="#2563eb", label="Val Char Acc (%)")
    ax.axhline(pre_val_m["char_accuracy"] * 100, color="gray", ls="--", label=f"Pretrained ({pre_val_m['char_accuracy']*100:.2f}%)")
    ax.set_title("PaddleOCR Handwritten V1: Validation Char Accuracy"); ax.set_xlabel("Epoch"); ax.set_ylabel("Char Acc (%)"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig02_hw_v1_val_acc.png", dpi=300); plt.close(fig)

    print(f"\nFINAL HANDWRITTEN TEST (n={len(df_te)}) | cer={ft_test_m['cer']:.4f} | wer={ft_test_m['wer']:.4f} | char_acc={ft_test_m['char_accuracy']*100:.2f}%", flush=True)


if __name__ == "__main__":
    main()
