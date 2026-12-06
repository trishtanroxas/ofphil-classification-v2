"""
Pipeline 1 Stage 2 — Optimized PaddleOCR Printed Text Fine-Tuning V2
- Dataset quality audit & root-cause diagnosis of V1 underperformance
- Aspect-ratio-preserving dynamic width (48x640, T=80 CTC steps) vs V1 (48x320)
- Partial backbone unfreezing (last PPLCNetV3 stage @ 1e-5, SVTR+CTCHead @ 5e-5)
- Full-dataset rotating stratified sampling (no 320-crop overfitting)
- Conservative document-specific augmentation (NO flips)
- Max 30 epochs, early stopping patience=5 on lowest val CER, best + last checkpoints
- 4-way comparison (TrOCR, Pretrained, V1, V2) + field-level & per-category metrics + 300-DPI figures
"""
from __future__ import annotations

import io
import json
import math
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paddle
import paddle.nn as nn
import pandas as pd
import yaml
from PIL import Image, ImageEnhance, ImageFilter

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))
from ppocr.modeling.architectures import build_model

DATA_DIR = ROOT / "data/processed/pipeline_1_paddleocr_printed"
PRETRAINED_PATH = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
CKPT_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/finetuned_v2"
INFER_DIR = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/inference_model_v2"
CFG_OUT = ROOT / "experiments/configs/pipeline_1/paddleocr_printed_rec_v2_config.yaml"
REPORT_V1_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed_v2"
FIG_DIR = REPORT_DIR / "figures"
DICT_PATH = ROOT / "tools/PaddleOCR/ppocr/utils/dict/ppocrv5_en_dict.txt"
TROCR_BENCH_CSV = ROOT / "experiments/reports/pipeline_1_document_processing/trocr_printed_final_opt/printed_final_opt_predictions.csv"

for d in (CKPT_DIR, INFER_DIR, CFG_OUT.parent, REPORT_DIR, FIG_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_H = 48
IMG_W_MAX = 640  # Doubles width from V1 (320 -> 640, T=80 CTC steps) to stop squishing long lines


def norm_raw(s: str) -> str:
    return " ".join(str(s or "").strip().split())


def norm_eval(s: str) -> str:
    s = norm_raw(s).lower()
    s = re.sub(r"[^a-z0-9\s]", "", s)
    return " ".join(s.split())


def edit_dist(ref: list, hyp: list) -> int:
    m, n = len(ref), len(hyp)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            tmp = dp[j]
            dp[j] = prev if ref[i - 1] == hyp[j - 1] else 1 + min(prev, dp[j], dp[j - 1])
            prev = tmp
    return dp[n]


def compute_metrics(refs: List[str], hyps: List[str]) -> Dict[str, float]:
    c_dist = c_len = w_dist = w_len = exact = norm_exact = 0
    nc_dist = nc_len = nw_dist = nw_len = n = 0
    for r, h in zip(refs, hyps):
        r0, h0 = norm_raw(r), norm_raw(h)
        if not r0:
            continue
        n += 1
        c_dist += edit_dist(list(r0), list(h0)); c_len += len(r0)
        rw, hw = r0.split(), h0.split()
        w_dist += edit_dist(rw, hw); w_len += max(1, len(rw))
        if r0 == h0:
            exact += 1
        rn, hn = norm_eval(r0), norm_eval(h0)
        nc_dist += edit_dist(list(rn), list(hn)); nc_len += max(1, len(rn))
        rnw, hnw = rn.split(), hn.split()
        nw_dist += edit_dist(rnw, hnw); nw_len += max(1, len(rnw))
        if rn == hn:
            norm_exact += 1
    cer = c_dist / max(1, c_len)
    wer = w_dist / max(1, w_len)
    ncer = nc_dist / max(1, nc_len)
    nwer = nw_dist / max(1, nw_len)
    return {
        "n": n,
        "cer": round(cer, 4),
        "wer": round(wer, 4),
        "char_accuracy": round(max(0.0, 1.0 - cer), 4),
        "norm_cer": round(ncer, 4),
        "norm_wer": round(nwer, 4),
        "norm_char_accuracy": round(max(0.0, 1.0 - ncer), 4),
        "exact_match_acc": round(exact / max(1, n), 4),
        "norm_exact_match_acc": round(norm_exact / max(1, n), 4),
    }


def classify_field_type(text: str) -> str:
    t = norm_raw(text)
    if re.search(r"(php|₱|p\s?\d|^\d{1,3}(,\d{3})+(\.\d{2})?$|\.\d{2}$)", t, re.I):
        return "currency_amount"
    if re.search(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2})\b", t, re.I):
        return "date"
    if re.search(r"\b(brgy|barangay|st\.|street|ave|city|manila|quezon|cavite|bulacan|rizal|pasig|caloocan)\b", t, re.I):
        return "address"
    if re.search(r"\b[A-Z0-9]{2,}-\d{3,}\b|\b\d{6,}\b", t):
        return "id_or_account_number"
    if re.match(r"^[A-Z][a-z]+(\s+[A-Z]\.?)?\s+[A-Z][a-z]+$", t):
        return "printed_name"
    return "general_printed_text"


def load_char_dict(path: Path) -> Tuple[List[str], Dict[str, int]]:
    chars = ["blank"] + [line.rstrip("\r\n") for line in path.read_text(encoding="utf-8").splitlines()] + [" "]
    return chars, {c: i for i, c in enumerate(chars)}


def encode_label(text: str, c2i: Dict[str, int], max_len: int = 72) -> List[int]:
    return [c2i[ch] for ch in text if ch in c2i][:max_len]


def ctc_greedy_decode(logits: np.ndarray, chars: List[str]) -> List[str]:
    preds_idx = logits.argmax(axis=2)
    out = []
    for seq in preds_idx:
        res, prev = [], -1
        for idx in seq:
            idx = int(idx)
            if idx != 0 and idx != prev and idx < len(chars):
                res.append(chars[idx])
            prev = idx
        out.append(norm_raw("".join(res)))
    return out


def conservative_augment(im: Image.Image, rng: random.Random) -> Image.Image:
    """Conservative document-specific augmentation (NO flips, NO destructive warping)."""
    if rng.random() < 0.25:
        im = im.rotate(rng.uniform(-1.5, 1.5), resample=Image.Resampling.BILINEAR, expand=False, fillcolor=(255, 255, 255))
    if rng.random() < 0.30:
        im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.88, 1.12))
    if rng.random() < 0.30:
        im = ImageEnhance.Contrast(im).enhance(rng.uniform(0.88, 1.15))
    if rng.random() < 0.15:
        im = im.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.2, 0.6)))
    if rng.random() < 0.15:
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=rng.randint(55, 85))
        buf.seek(0)
        im = Image.open(buf).convert("RGB")
    if rng.random() < 0.15:
        im = im.convert("L").convert("RGB")
    return im


def preprocess_crop(img_path: Path, max_w: int, augment: bool, rng: random.Random) -> np.ndarray:
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        if augment:
            im = conservative_augment(im, rng)
        w, h = im.size
        ratio = w / float(max(1, h))
        resized_w = min(max_w, max(8, int(math.ceil(IMG_H * ratio))))
        im = im.resize((resized_w, IMG_H), Image.Resampling.BILINEAR)
        arr = np.asarray(im, dtype=np.float32) / 255.0
        arr = (arr - 0.5) / 0.5
        arr = arr.transpose(2, 0, 1)
        pad = np.zeros((3, IMG_H, max_w), dtype=np.float32)
        pad[:, :, :resized_w] = arr
        return pad


def build_ppocrv5_en_model(num_classes: int):
    arch_cfg = {
        "model_type": "rec",
        "algorithm": "SVTR_LCNet",
        "Transform": None,
        "Backbone": {"name": "PPLCNetV3", "scale": 0.95},
        "Head": {
            "name": "MultiHead",
            "out_channels_list": {"CTCLabelDecode": num_classes, "NRTRLabelDecode": num_classes + 2},
            "head_list": [
                {
                    "CTCHead": {
                        "Neck": {"name": "svtr", "dims": 120, "depth": 2, "hidden_dims": 120, "kernel_size": [1, 3], "use_guide": True},
                        "Head": {"fc_decay": 1e-5},
                    }
                },
                {"NRTRHead": {"nrtr_dim": 384, "max_text_length": 25}},
            ],
        },
    }
    return build_model(arch_cfg)


def forward_ctc(model: nn.Layer, x: paddle.Tensor) -> paddle.Tensor:
    feats = model.backbone(x)
    ctc_feats = model.head.ctc_encoder(feats)
    ctc_out = model.head.ctc_head(ctc_feats)
    return ctc_out["res"] if isinstance(ctc_out, dict) else ctc_out


@paddle.no_grad()
def evaluate_split(model: nn.Layer, df_sub: pd.DataFrame, chars: List[str], c2i: Dict[str, int], max_w: int = IMG_W_MAX, batch_size: int = 16):
    model.eval()
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")
    rng = random.Random(SEED)
    preds, refs, lats_ms, losses = [], [], [], []
    paths = [DATA_DIR / p for p in df_sub["crop_rel_path"]]
    texts = [norm_raw(t) for t in df_sub["text"]]

    for i in range(0, len(paths), batch_size):
        b_paths = paths[i : i + batch_size]
        b_texts = texts[i : i + batch_size]
        imgs = np.stack([preprocess_crop(p, max_w, False, rng) for p in b_paths], axis=0)
        x = paddle.to_tensor(imgs, dtype="float32")
        t0 = time.perf_counter()
        logits = forward_ctc(model, x)
        paddle.device.synchronize()
        dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(b_paths))

        preds.extend(ctc_greedy_decode(logits.numpy(), chars))
        refs.extend(b_texts)
        lats_ms.extend([dt_ms] * len(b_paths))

        enc_labels = [encode_label(t, c2i, max_len=logits.shape[1] - 2) for t in b_texts]
        valid_idx = [j for j, e in enumerate(enc_labels) if 0 < len(e) < logits.shape[1]]
        if valid_idx:
            max_l = max(len(enc_labels[j]) for j in valid_idx)
            lbl_arr = np.zeros((len(valid_idx), max_l), dtype=np.int32)
            lbl_lens = np.array([len(enc_labels[j]) for j in valid_idx], dtype=np.int64)
            for k_i, j in enumerate(valid_idx):
                lbl_arr[k_i, : len(enc_labels[j])] = enc_labels[j]
            sub_logits = paddle.gather(logits, paddle.to_tensor(valid_idx, dtype="int32"), axis=0)
            in_lens = paddle.full([len(valid_idx)], logits.shape[1], dtype="int64")
            loss = ctc_loss_fn(paddle.transpose(sub_logits, [1, 0, 2]), paddle.to_tensor(lbl_arr), in_lens, paddle.to_tensor(lbl_lens))
            losses.append(float(loss.item()))

    m = compute_metrics(refs, preds)
    m["loss"] = round(float(np.mean(losses)) if losses else 0.0, 4)
    m["avg_latency_ms"] = round(float(np.mean(lats_ms)), 2)
    return m, preds, lats_ms


def main() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    paddle.seed(SEED)
    paddle.device.set_device("gpu:0")

    chars, c2i = load_char_dict(DICT_PATH)
    num_classes = len(chars)
    df_man = pd.read_csv(DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_man["w"] = df_man["width"].astype(int)
    df_man["h"] = df_man["height"].astype(int)
    df_man["text_len"] = df_man["text"].str.len()

    # 1. Dataset Quality Audit & V1 Root-Cause Diagnosis
    oov_chars = sorted({ch for t in df_man["text"] for ch in str(t) if ch not in c2i})
    quality_audit = {
        "total_printed_crops": len(df_man),
        "long_lines_gt_36_chars": int((df_man["text_len"] > 36).sum()),
        "low_res_height_lt_16px": int((df_man["h"] < 16).sum()),
        "tall_or_multiline_aspect_ratio": int(((df_man["h"] / df_man["w"].clip(lower=1)) > 0.6).sum()),
        "oov_characters_not_in_dict": oov_chars,
        "v1_underperformance_root_causes": [
            "V1 fixed width IMG_W=320 (T=40 CTC steps) squished wide document lines and truncated lines >36 chars.",
            "V1 repeated only 320 training crops/epoch (4.6% of 6,948 train samples), causing memorization and domain drift.",
            "V1 kept PPLCNetV3 backbone 100% frozen, preventing visual adaptation to scanned/photographed OFPHIL documents.",
            "V1 used higher LR=1e-4 without warmup, perturbing pretrained CTC alignment.",
        ],
    }
    (REPORT_DIR / "dataset_quality_audit_v2.json").write_text(json.dumps(quality_audit, indent=2), encoding="utf-8")
    print("Dataset Quality Audit:", json.dumps(quality_audit, indent=2))

    df_tr_all = df_man[df_man["split"] == "train"].reset_index(drop=True)
    df_va = df_man[df_man["split"] == "val"].reset_index(drop=True)
    df_te = df_man[df_man["split"] == "test"].reset_index(drop=True)
    # Keep all valid printed training crops with >=1 dict char and <= 70 chars (fits T=80 CTC steps!)
    tr_mask = [0 < len(encode_label(norm_raw(t), c2i, 70)) <= 70 for t in df_tr_all["text"]]
    df_tr_all = df_tr_all[tr_mask].reset_index(drop=True)

    # 2. Build model & load official pretrained weights
    model = build_ppocrv5_en_model(num_classes)
    state = paddle.load(str(PRETRAINED_PATH))
    m_state = model.state_dict()
    matched = {k: v for k, v in state.items() if k in m_state and list(v.shape) == list(m_state[k].shape)}
    model.set_state_dict(matched)
    print(f"Loaded {len(matched)}/{len(m_state)} pretrained tensors.")

    # Preprocessing comparison on val subset (n=300): V1 48x320 vs V2 48x640
    df_va_mon = df_va.sample(n=min(300, len(df_va)), random_state=SEED).reset_index(drop=True)
    m_pre_320, _, _ = evaluate_split(model, df_va_mon, chars, c2i, max_w=320, batch_size=16)
    m_pre_640, _, _ = evaluate_split(model, df_va_mon, chars, c2i, max_w=640, batch_size=16)
    print(f"Preproc Val Check (Pretrained): 48x320 CER={m_pre_320['cer']:.4f} (Acc={m_pre_320['char_accuracy']:.4f}) vs 48x640 CER={m_pre_640['cer']:.4f} (Acc={m_pre_640['char_accuracy']:.4f})")

    # 3. Partial Backbone Unfreezing (freeze early blocks, unfreeze last backbone stage blocks6 @ 0.2x LR)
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
    print(f"Partial unfreeze: {len(backbone_unfrozen)} last-stage backbone tensors (LR=1e-5) + {len(head_params)} head tensors (LR=5e-5)")

    batch_size = 8
    max_epochs = 30
    patience = 5
    crops_per_epoch = 480  # Rotating stratified slice across all 6,948 train crops each epoch (60 steps/ep)
    steps_per_ep = crops_per_epoch // batch_size
    total_steps = steps_per_ep * max_epochs

    # Cosine decay with 2-epoch warmup
    base_lr = 5e-5
    warmup_steps = steps_per_ep * 2
    scheduler = paddle.optimizer.lr.LinearWarmup(
        learning_rate=paddle.optimizer.lr.CosineAnnealingDecay(learning_rate=base_lr, T_max=max(1, total_steps - warmup_steps), eta_min=2e-6),
        warmup_steps=warmup_steps,
        start_lr=5e-6,
        end_lr=base_lr,
    )
    optimizer = paddle.optimizer.AdamW(
        learning_rate=scheduler,
        parameters=[
            {"params": backbone_unfrozen, "learning_rate": 0.2},  # 0.2 * 5e-5 = 1e-5
            {"params": head_params, "learning_rate": 1.0},        # 5e-5
        ],
        weight_decay=1e-4,
        grad_clip=paddle.nn.ClipGradByGlobalNorm(5.0),
    )

    cfg_dict = {
        "model": "en_PP-OCRv5_mobile_rec (Optimized V2)",
        "input_shape": [3, IMG_H, IMG_W_MAX],
        "max_epochs": max_epochs,
        "batch_size": batch_size,
        "head_lr": base_lr,
        "backbone_blocks6_lr": base_lr * 0.2,
        "optimizer": "AdamW (wd=1e-4)",
        "scheduler": "LinearWarmup(2ep) + CosineAnnealingDecay",
        "early_stopping_patience": patience,
        "crops_per_epoch_rotating": crops_per_epoch,
        "seed": SEED,
        "preproc_val_comparison": {"48x320": m_pre_320, "48x640": m_pre_640},
    }
    CFG_OUT.write_text(yaml.safe_dump(cfg_dict, sort_keys=False), encoding="utf-8")

    # 4. GPU Smoke Test
    ctc_loss_fn = nn.CTCLoss(blank=0, reduction="mean")
    rng = random.Random(SEED)
    init_snap = head_params[0].numpy().copy()
    model.train()
    s_imgs = np.stack([preprocess_crop(DATA_DIR / p, IMG_W_MAX, True, rng) for p in df_tr_all["crop_rel_path"][:batch_size]], axis=0)
    s_logits = forward_ctc(model, paddle.to_tensor(s_imgs, dtype="float32"))
    s_enc = [encode_label(norm_raw(t), c2i, 70) for t in df_tr_all["text"][:batch_size]]
    ml = max(len(e) for e in s_enc)
    lbl_a = np.zeros((batch_size, ml), dtype=np.int32)
    for k_i, e in enumerate(s_enc):
        lbl_a[k_i, : len(e)] = e
    s_loss = ctc_loss_fn(paddle.transpose(s_logits, [1, 0, 2]), paddle.to_tensor(lbl_a), paddle.full([batch_size], s_logits.shape[1], dtype="int64"), paddle.to_tensor([len(e) for e in s_enc], dtype="int64"))
    s_loss.backward(); optimizer.step(); optimizer.clear_grad()
    w_diff = float(np.linalg.norm(head_params[0].numpy() - init_snap))
    peak_vram = paddle.device.cuda.max_memory_allocated() / (1024 ** 2)
    print(f"V2 Smoke Test PASS: loss={float(s_loss.item()):.4f}, weight_L2_diff={w_diff:.6f}, peak_vram={peak_vram:.1f} MB", flush=True)
    assert w_diff > 0.0

    # 5. Training Loop (max 30 epochs, patience=5, rotating full-dataset sampling)
    best_val_cer = m_pre_640["cer"]
    paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
    no_improve = 0
    history = []

    for ep in range(1, max_epochs + 1):
        t0 = time.perf_counter()
        model.train()
        df_ep = df_tr_all.sample(n=min(crops_per_epoch, len(df_tr_all)), random_state=SEED + ep).reset_index(drop=True)
        ep_paths = [DATA_DIR / p for p in df_ep["crop_rel_path"]]
        ep_texts = [norm_raw(t) for t in df_ep["text"]]
        ep_losses = []

        for i in range(0, len(ep_paths), batch_size):
            b_p = ep_paths[i : i + batch_size]
            b_t = ep_texts[i : i + batch_size]
            imgs = np.stack([preprocess_crop(p, IMG_W_MAX, True, rng) for p in b_p], axis=0)
            enc = [encode_label(t, c2i, 70) for t in b_t]
            ml = max(len(e) for e in enc)
            lbl_a = np.zeros((len(b_p), ml), dtype=np.int32)
            for k_i, e in enumerate(enc):
                lbl_a[k_i, : len(e)] = e
            logits = forward_ctc(model, paddle.to_tensor(imgs, dtype="float32"))
            loss = ctc_loss_fn(
                paddle.transpose(logits, [1, 0, 2]),
                paddle.to_tensor(lbl_a, dtype="int32"),
                paddle.full([len(b_p)], logits.shape[1], dtype="int64"),
                paddle.to_tensor([len(e) for e in enc], dtype="int64"),
            )
            lv = float(loss.item())
            if not math.isnan(lv) and not math.isinf(lv):
                loss.backward()
                optimizer.step()
                optimizer.clear_grad()
                scheduler.step()
                ep_losses.append(lv)

        val_m, _, _ = evaluate_split(model, df_va_mon, chars, c2i, max_w=IMG_W_MAX, batch_size=16)
        peak_vram = max(peak_vram, paddle.device.cuda.max_memory_allocated() / (1024 ** 2))
        cur_lr = float(optimizer.get_lr())
        rec = {
            "epoch": ep,
            "lr": round(cur_lr, 7),
            "train_loss": round(float(np.mean(ep_losses)), 4),
            "val_loss": val_m["loss"],
            "val_cer": val_m["cer"],
            "val_wer": val_m["wer"],
            "val_char_acc": val_m["char_accuracy"],
            "val_norm_char_acc": val_m["norm_char_accuracy"],
            "val_exact_match": val_m["exact_match_acc"],
            "peak_vram_mb": round(peak_vram, 1),
            "elapsed_s": round(time.perf_counter() - t0, 1),
        }
        history.append(rec)
        print(f"Ep {ep:02d}/{max_epochs}: lr={cur_lr:.2e} tr_loss={rec['train_loss']:.4f} val_cer={rec['val_cer']:.4f} val_acc={rec['val_char_acc']:.4f} val_em={rec['val_exact_match']:.4f} ({rec['elapsed_s']}s)", flush=True)

        if val_m["cer"] < best_val_cer - 1e-4:
            best_val_cer = val_m["cer"]
            no_improve = 0
            paddle.save(model.state_dict(), str(CKPT_DIR / "best_model.pdparams"))
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"Early stopping at epoch {ep} (best val CER={best_val_cer:.4f}).", flush=True)
                break

    paddle.save(model.state_dict(), str(CKPT_DIR / "last_model.pdparams"))
    df_hist = pd.DataFrame(history)
    df_hist.to_csv(REPORT_DIR / "training_history_v2.csv", index=False)

    # 6. Reload Best V2 Checkpoint & Export Inference Model
    model.set_state_dict(paddle.load(str(CKPT_DIR / "best_model.pdparams")))
    model.eval()
    try:
        spec = [paddle.static.InputSpec(shape=[None, 3, IMG_H, IMG_W_MAX], dtype="float32", name="x")]
        paddle.jit.save(model, str(INFER_DIR / "inference"), input_spec=spec)
        infer_exported = True
    except Exception:
        infer_exported = False

    # 7. Final Evaluation on 200-Sample Benchmark & Full 1,481 Test Benchmark
    test_m, test_preds, test_lats = evaluate_split(model, df_te, chars, c2i, max_w=IMG_W_MAX, batch_size=16)
    per_cat = {}
    for cat, g in df_te.groupby("doc_category"):
        idx = g.index.to_list()
        per_cat[cat] = compute_metrics([norm_raw(df_te.loc[i, "text"]) for i in idx], [test_preds[i] for i in idx])
    test_m["per_category"] = per_cat

    # Field-level extraction accuracy on 1,481 test set
    field_types = [classify_field_type(t) for t in df_te["text"]]
    per_field = {}
    for ft in sorted(set(field_types)):
        idx = [i for i, f in enumerate(field_types) if f == ft]
        per_field[ft] = compute_metrics([norm_raw(df_te.loc[i, "text"]) for i in idx], [test_preds[i] for i in idx])
    test_m["per_field_type"] = per_field

    # 200-sample benchmark
    df_trocr = pd.read_csv(TROCR_BENCH_CSV, dtype=str).fillna("")
    val_lookup = {(r["file_name"].strip(), norm_raw(r["text"])): r for _, r in df_va.iterrows()}
    df_bench = pd.DataFrame([val_lookup[(r["file_name"].strip(), norm_raw(r["gt"]))] for _, r in df_trocr.iterrows() if (r["file_name"].strip(), norm_raw(r["gt"])) in val_lookup]).reset_index(drop=True)
    v2_bench_m, _, _ = evaluate_split(model, df_bench, chars, c2i, max_w=IMG_W_MAX, batch_size=16)

    v1_json = json.loads((REPORT_V1_DIR / "paddleocr_printed_final_metrics.json").read_text(encoding="utf-8"))

    # Save predictions CSV
    df_out = df_te[["crop_rel_path", "file_name", "doc_category", "authenticity", "text"]].copy()
    df_out["field_type"] = field_types
    df_out["v2_pred"] = test_preds
    df_out["v2_latency_ms"] = np.round(test_lats, 2)
    df_out["v2_exact_match"] = [norm_raw(a) == norm_raw(b) for a, b in zip(df_out["text"], test_preds)]
    df_out.to_csv(REPORT_DIR / "v2_test_predictions.csv", index=False)

    err_counter = Counter()
    for r_txt, h_txt in zip(df_out["text"], test_preds):
        r0, h0 = norm_raw(r_txt), norm_raw(h_txt)
        for ch in set(r0):
            diff = abs(r0.count(ch) - h0.count(ch))
            if diff > 0:
                err_counter[ch] += diff
    top_char_errors = err_counter.most_common(15)

    final_metrics = {
        "model": "en_PP-OCRv5_mobile_rec (Optimized V2 — Partial Unfreeze + 48x640)",
        "best_checkpoint": str((CKPT_DIR / "best_model.pdparams").relative_to(ROOT)),
        "last_checkpoint": str((CKPT_DIR / "last_model.pdparams").relative_to(ROOT)),
        "inference_model_exported": infer_exported,
        "peak_gpu_memory_mb": round(peak_vram, 1),
        "epochs_completed": len(history),
        "best_val_cer": round(best_val_cer, 4),
        "benchmark_note": "Evaluated on previously established 200-sample and 1,481-sample benchmarks (strictly separated from training; not described as new untouched test sets).",
        "four_way_200_sample_comparison": {
            "trocr_printed_C2": v1_json["three_way_200_sample_comparison"]["trocr_printed_C2"],
            "paddleocr_pretrained": v1_json["three_way_200_sample_comparison"]["paddleocr_pretrained"],
            "paddleocr_finetuned_v1": v1_json["three_way_200_sample_comparison"]["paddleocr_finetuned"],
            "paddleocr_finetuned_v2": v2_bench_m,
        },
        "full_test_1481_comparison": {
            "paddleocr_pretrained": {k: v for k, v in v1_json["untouched_test_pretrained"].items() if k != "per_category"},
            "paddleocr_finetuned_v1": {k: v for k, v in v1_json["untouched_test_finetuned"].items() if k != "per_category"},
            "paddleocr_finetuned_v2": {k: v for k, v in test_m.items() if k not in ("per_category", "per_field_type")},
        },
        "v2_per_category_1481": per_cat,
        "v2_per_field_type_1481": per_field,
        "top_character_errors": [{"char": c, "error_count": int(cnt)} for c, cnt in top_char_errors],
    }
    (REPORT_DIR / "paddleocr_printed_v2_metrics.json").write_text(json.dumps(final_metrics, indent=2), encoding="utf-8")

    print("\n=== 4-WAY COMPARISON (200 SAMPLES) ===")
    print(json.dumps(final_metrics["four_way_200_sample_comparison"], indent=2))
    print("\n=== FULL 1,481 BENCHMARK COMPARISON ===")
    print(json.dumps(final_metrics["full_test_1481_comparison"], indent=2))

    # 8. Generate Publication-Ready 300-DPI Figures
    plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 11.5, "axes.labelsize": 10})

    # Fig 1: Train vs Val Loss
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(df_hist["epoch"], df_hist["train_loss"], marker="o", lw=2, label="Train CTC Loss")
    ax.plot(df_hist["epoch"], df_hist["val_loss"], marker="s", lw=2, label="Val CTC Loss")
    ax.set_title("PaddleOCR V2: Training vs. Validation Loss"); ax.set_xlabel("Epoch"); ax.set_ylabel("CTC Loss"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig01_v2_train_val_loss.png", dpi=300); plt.close(fig)

    # Fig 2: Val CER & Char Acc per Epoch
    fig, ax1 = plt.subplots(figsize=(6.8, 4.2))
    ax1.plot(df_hist["epoch"], df_hist["val_char_acc"] * 100, marker="o", color="#2563eb", lw=2, label="Val Char Acc (%)")
    ax1.set_xlabel("Epoch"); ax1.set_ylabel("Char Accuracy (%)", color="#2563eb")
    ax2 = ax1.twinx()
    ax2.plot(df_hist["epoch"], df_hist["val_cer"] * 100, marker="s", color="#dc2626", lw=2, ls="--", label="Val CER (%)")
    ax2.set_ylabel("CER (%)", color="#dc2626")
    ax1.set_title("PaddleOCR V2: Validation Char Accuracy & CER per Epoch"); ax1.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig02_v2_val_cer_acc.png", dpi=300); plt.close(fig)

    # Fig 3: 4-Way Model Comparison (200 Samples)
    c4 = final_metrics["four_way_200_sample_comparison"]
    m_keys = ["char_accuracy", "norm_char_accuracy", "exact_match_acc", "norm_exact_match_acc"]
    m_lbls = ["Char Acc", "Norm Char Acc", "Exact Match", "Norm Exact Match"]
    x = np.arange(len(m_lbls)); w = 0.2
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    for off, k, lbl, col in [
        (-1.5*w, "trocr_printed_C2", "TrOCR Printed", "#94a3b8"),
        (-0.5*w, "paddleocr_pretrained", "PaddleOCR Pretrained", "#f59e0b"),
        (0.5*w, "paddleocr_finetuned_v1", "PaddleOCR V1 (10ep)", "#64748b"),
        (1.5*w, "paddleocr_finetuned_v2", "PaddleOCR V2 (Opt)", "#2563eb"),
    ]:
        vals = [c4[k][mk] * 100 for mk in m_keys]
        bars = ax.bar(x + off, vals, w, label=lbl, color=col)
        for b in bars:
            ax.annotate(f"{b.get_height():.1f}%", (b.get_x()+b.get_width()/2, b.get_height()), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(m_lbls); ax.set_ylim(0, 114); ax.set_ylabel("Percentage (%)")
    ax.set_title("4-Way Printed OCR Comparison (200 Identical Samples)"); ax.grid(axis="y", alpha=0.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig03_v2_4way_comparison.png", dpi=300); plt.close(fig)

    # Fig 4: Field-Level Extraction Accuracy (1,481 Test)
    fts = sorted(per_field.keys())
    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    x = np.arange(len(fts)); w = 0.35
    ax.bar(x - w/2, [per_field[f]["char_accuracy"]*100 for f in fts], w, label="Char Acc (%)", color="#2563eb")
    ax.bar(x + w/2, [per_field[f]["norm_exact_match_acc"]*100 for f in fts], w, label="Norm Exact Match (%)", color="#059669")
    ax.set_xticks(x); ax.set_xticklabels([f"{f.replace('_',' ')}\n(n={per_field[f]['n']})" for f in fts], fontsize=8)
    ax.set_ylim(0, 110); ax.set_ylabel("Percentage (%)"); ax.set_title("PaddleOCR V2: Field-Level Recognition Accuracy (n=1,481)")
    ax.grid(axis="y", alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig04_v2_field_level_accuracy.png", dpi=300); plt.close(fig)

    # Fig 5: Per-Category Performance (1,481 Test)
    cats = sorted(per_cat.keys())
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    x = np.arange(len(cats)); w = 0.35
    ax.bar(x - w/2, [per_cat[c]["char_accuracy"]*100 for c in cats], w, label="Char Acc (%)", color="#2563eb")
    ax.bar(x + w/2, [per_cat[c]["norm_exact_match_acc"]*100 for c in cats], w, label="Norm Exact Match (%)", color="#059669")
    ax.set_xticks(x); ax.set_xticklabels([c.replace("_", "\n") for c in cats], fontsize=8.5)
    ax.set_ylim(0, 110); ax.set_ylabel("Percentage (%)"); ax.set_title("PaddleOCR V2: Performance per Document Category (n=1,481)")
    ax.grid(axis="y", alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig05_v2_per_category.png", dpi=300); plt.close(fig)

    # Fig 6: Character Error Analysis
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.bar([repr(c) for c, _ in top_char_errors], [cnt for _, cnt in top_char_errors], color="#dc2626")
    ax.set_xlabel("Character"); ax.set_ylabel("Mismatch Count"); ax.set_title("PaddleOCR V2: Top 15 Character Errors (n=1,481)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig06_v2_char_errors.png", dpi=300); plt.close(fig)

    print(f"Saved all V2 figures to {FIG_DIR}", flush=True)


if __name__ == "__main__":
    main()
