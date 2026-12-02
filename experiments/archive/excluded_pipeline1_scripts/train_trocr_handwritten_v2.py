"""
Pipeline 1 — Stage 2B: Handwritten TrOCR V2 Domain-Specific Fine-Tuning.
- Controlled top-2 encoder layer unfreezing + differential LRs (encoder 5e-6, decoder 2e-5)
- Gradient checkpointing + FP16 AMP (RTX 3050 4 GB VRAM safe)
- Full resumable checkpointing (model, optimizer, scheduler, scaler, epoch, global_step, RNG states, config)
- Early stopping on validation Normalized CER (patience=3, max 10 epochs)
- Held-out test set (99 samples) strictly untouched.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import re
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import yaml
from PIL import Image, ImageDraw
from torch.utils.data import DataLoader
from transformers import TrOCRProcessor, VisionEncoderDecoderModel, get_cosine_schedule_with_warmup

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
from trocr_common import (
    TrOCRCropDataset,
    _crop_pil,
    get_gpu_memory_snapshot,
    load_verified_ocr_crops,
    split_by_document,
)


def levenshtein_ops(ref_seq, hyp_seq):
    m, n = len(ref_seq), len(hyp_seq)
    dp = [[(0, 0, 0, 0)] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        dp[i][0] = (i, 0, i, 0)
    for j in range(1, n + 1):
        dp[0][j] = (j, 0, 0, j)
    for i in range(1, m + 1):
        ri = ref_seq[i - 1]
        for j in range(1, n + 1):
            if ri == hyp_seq[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                sub, dl, ins = dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1]
                dp[i][j] = min(
                    (sub[0] + 1, sub[1] + 1, sub[2], sub[3]),
                    (dl[0] + 1, dl[1], dl[2] + 1, dl[3]),
                    (ins[0] + 1, ins[1], ins[2], ins[3] + 1),
                    key=lambda x: x[0],
                )
    return dp[m][n]


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip().lower())


def compute_full_metrics(refs, hyps):
    rc_d = rc_l = rc_s = rc_dl = rc_i = 0
    rw_d = rw_l = nc_d = nc_l = nw_d = nw_l = 0
    ex_r = ex_n = 0
    for r, h in zip(refs, hyps):
        rs, hs = str(r).strip(), str(h).strip()
        if rs == hs:
            ex_r += 1
        d, sb, dl, ins = levenshtein_ops(list(rs), list(hs))
        rc_d += d; rc_l += max(1, len(rs)); rc_s += sb; rc_dl += dl; rc_i += ins
        dw, _, _, _ = levenshtein_ops(rs.split(), hs.split())
        rw_d += dw; rw_l += max(1, len(rs.split()))
        rn, hn = norm_text(rs), norm_text(hs)
        if rn == hn:
            ex_n += 1
        dn, _, _, _ = levenshtein_ops(list(rn), list(hn))
        nc_d += dn; nc_l += max(1, len(rn))
        dwn, _, _, _ = levenshtein_ops(rn.split(), hn.split())
        nw_d += dwn; nw_l += max(1, len(rn.split()))
    n = max(1, len(refs))
    raw_cer = rc_d / max(1, rc_l)
    norm_cer = nc_d / max(1, nc_l)
    return {
        "n_samples": len(refs),
        "raw_cer": round(raw_cer, 4),
        "norm_cer": round(norm_cer, 4),
        "raw_wer": round(rw_d / max(1, rw_l), 4),
        "norm_wer": round(nw_d / max(1, nw_l), 4),
        "raw_char_acc_pct": round(max(0.0, (1.0 - raw_cer) * 100.0), 2),
        "norm_char_acc_pct": round(max(0.0, (1.0 - norm_cer) * 100.0), 2),
        "raw_exact_match_pct": round(ex_r / n * 100.0, 2),
        "norm_exact_match_pct": round(ex_n / n * 100.0, 2),
        "substitutions": rc_s,
        "deletions": rc_dl,
        "insertions": rc_i,
    }


def save_curves(history, out_path: Path):
    eps = [h["epoch"] for h in history]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.plot(eps, [h["train_loss"] for h in history], marker="o", label="Train Loss")
    ax1.plot(eps, [h["val_loss"] for h in history], marker="s", label="Val Loss")
    ax1.set_title("Handwritten TrOCR V2 — Loss"); ax1.set_xlabel("Epoch"); ax1.legend(); ax1.grid(True, alpha=0.3)

    ax2.plot(eps, [h["val_metrics"]["norm_cer"] for h in history], marker="o", color="tab:red", label="Val Norm CER")
    ax2.plot(eps, [h["val_metrics"]["norm_char_acc_pct"] / 100.0 for h in history], marker="s", color="tab:green", label="Val Norm CharAcc")
    ax2.set_title("Handwritten TrOCR V2 — Val CER & CharAcc"); ax2.set_xlabel("Epoch"); ax2.legend(); ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=140)
    plt.close(fig)


def save_visual_sheet(va_rows, refs, hyps, out_path: Path, max_items: int = 8):
    row_h = 110
    n = min(max_items, len(va_rows))
    sheet = Image.new("RGB", (1100, row_h * n + 30), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 6), "Handwritten TrOCR V2 — Validation Predictions (Crop | Ground Truth | V2 Prediction)", fill=(0, 0, 0))
    for i in range(n):
        y0 = 30 + i * row_h
        crop = _crop_pil(va_rows[i]).copy()
        crop.thumbnail((340, row_h - 14))
        sheet.paste(crop, (10, y0 + 6))
        draw.line([(0, y0), (1100, y0)], fill=(210, 210, 210), width=1)
        draw.text((365, y0 + 8), f"File: {va_rows[i]['file_name']}", fill=(80, 80, 80))
        draw.text((365, y0 + 34), f"GT  : {refs[i][:90]}", fill=(0, 120, 0))
        draw.text((365, y0 + 64), f"PRED: {hyps[i][:90]}", fill=(0, 60, 180))
    sheet.save(out_path)


def main() -> None:
    ap = argparse.ArgumentParser(description="Handwritten TrOCR V2 Resumable Fine-Tuning")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/trocr_handwritten_v2.yaml"))
    ap.add_argument("--resume", action="store_true", help="Resume from resumable_checkpoint.pt if present")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    tcfg = cfg["training"]
    acfg = cfg["adaptation"]
    seed = int(tcfg["seed"])
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ckpt_dir = ROOT / cfg["outputs"]["checkpoint_dir"]
    rep_dir = ROOT / cfg["outputs"]["report_dir"]
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    rows = load_verified_ocr_crops("handwritten", ROOT / cfg["dataset"]["ocr_csv"], ROOT / cfg["dataset"]["det_csv"])
    tr_rows, va_rows, te_rows = split_by_document(rows, seed=seed)
    print(f"[HW-V2] Splits | train={len(tr_rows)} | val={len(va_rows)} | held_out_test(untouched)={len(te_rows)}", flush=True)

    processor = TrOCRProcessor.from_pretrained(cfg["model_id"], use_fast=False)
    model = VisionEncoderDecoderModel.from_pretrained(cfg["model_id"]).to(device)
    model.config.decoder_start_token_id = processor.tokenizer.cls_token_id
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.vocab_size = model.config.decoder.vocab_size

    unfreeze_keys = tuple(acfg.get("unfreeze_encoder_layers", []))
    for name, p in model.encoder.named_parameters():
        p.requires_grad = any(k in name for k in unfreeze_keys)
    if acfg.get("decoder_gradient_checkpointing", True) and hasattr(model.decoder, "gradient_checkpointing_enable"):
        model.decoder.gradient_checkpointing_enable()
    if acfg.get("encoder_gradient_checkpointing", True) and hasattr(model.encoder, "gradient_checkpointing_enable"):
        pass  # encoder top-4 unfrozen without checkpointing warning

    enc_params = [p for p in model.encoder.parameters() if p.requires_grad]
    dec_params = [p for p in model.decoder.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(
        [
            {"params": enc_params, "lr": float(tcfg["encoder_learning_rate"])},
            {"params": dec_params, "lr": float(tcfg["decoder_learning_rate"])},
        ],
        weight_decay=float(tcfg["weight_decay"]),
    )

    bs = int(tcfg["batch_size"]); accum = int(tcfg["grad_accum_steps"])
    max_epochs = int(tcfg["epochs"]); patience = int(tcfg["early_stopping_patience"])
    max_len = int(tcfg["max_target_len"]); val_beams = int(tcfg.get("val_num_beams", 2))

    tr_loader = DataLoader(TrOCRCropDataset(tr_rows, processor, max_len), batch_size=bs, shuffle=True, pin_memory=(device.type == "cuda"))
    va_loader = DataLoader(TrOCRCropDataset(va_rows, processor, max_len), batch_size=bs, shuffle=False, pin_memory=(device.type == "cuda"))

    steps_per_ep = max(1, math.ceil(len(tr_loader) / accum))
    total_steps = max(1, steps_per_ep * max_epochs)
    sched = get_cosine_schedule_with_warmup(opt, num_warmup_steps=max(1, int(float(tcfg["warmup_ratio"]) * total_steps)), num_training_steps=total_steps)
    use_amp = bool(tcfg["mixed_precision"]) and device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    start_epoch = 1; global_step = 0; best_cer = 999.0; no_improve = 0; history = []
    res_ckpt_path = ckpt_dir / "resumable_checkpoint.pt"
    if args.resume and res_ckpt_path.exists():
        st = torch.load(res_ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(st["model_state_dict"])
        opt.load_state_dict(st["optimizer_state_dict"])
        sched.load_state_dict(st["scheduler_state_dict"])
        if use_amp and "scaler_state_dict" in st:
            scaler.load_state_dict(st["scaler_state_dict"])
        start_epoch = int(st["epoch"]) + 1
        global_step = int(st["global_step"])
        best_cer = float(st["best_val_norm_cer"])
        history = st.get("history", [])
        print(f"[HW-V2] Resumed from epoch {start_epoch - 1} (global_step={global_step}, best_cer={best_cer:.4f})", flush=True)

    best_refs, best_hyps = [], []
    for epoch in range(start_epoch, max_epochs + 1):
        t0 = time.perf_counter()
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        model.train(); opt.zero_grad(set_to_none=True)
        tr_losses = []
        for step, batch in enumerate(tr_loader, 1):
            pv = batch["pixel_values"].to(device, non_blocking=True)
            lbl = batch["labels"].to(device, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss = model(pixel_values=pv, labels=lbl).loss / accum
            scaler.scale(loss).backward()
            tr_losses.append(float(loss.item() * accum))
            if step % accum == 0 or step == len(tr_loader):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), float(tcfg["grad_clip_norm"]))
                old_scale = scaler.get_scale() if use_amp else 1.0
                scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
                if (not use_amp) or (scaler.get_scale() >= old_scale):
                    sched.step()
                    global_step += 1

        model.eval(); va_losses = []
        with torch.no_grad():
            for vb in va_loader:
                va_losses.append(float(model(pixel_values=vb["pixel_values"].to(device), labels=vb["labels"].to(device)).loss.item()))

        refs, hyps = [], []
        with torch.no_grad():
            for r in va_rows:
                pv = processor(images=_crop_pil(r), return_tensors="pt").pixel_values.to(device)
                ids = model.generate(pv, num_beams=val_beams, max_new_tokens=max_len, early_stopping=True)
                hyps.append(processor.batch_decode(ids, skip_special_tokens=True)[0].strip())
                refs.append(str(r["text"]).strip())

        vm = compute_full_metrics(refs, hyps)
        gpu_snap = get_gpu_memory_snapshot()
        elapsed = round(time.perf_counter() - t0, 2)
        ep_rec = {
            "epoch": epoch,
            "global_step": global_step,
            "train_loss": round(float(np.mean(tr_losses)), 4),
            "val_loss": round(float(np.mean(va_losses)), 4),
            "enc_lr": float(opt.param_groups[0]["lr"]),
            "dec_lr": float(opt.param_groups[1]["lr"]),
            "val_metrics": vm,
            "gpu": gpu_snap,
            "elapsed_s": elapsed,
        }
        history.append(ep_rec)
        print(
            f"[HW-V2 Ep {epoch:02d}/{max_epochs:02d}] tr_loss={ep_rec['train_loss']:.4f} | va_loss={ep_rec['val_loss']:.4f} | "
            f"NormCER={vm['norm_cer']:.4f} | NormCharAcc={vm['norm_char_acc_pct']:.2f}% | "
            f"NormExact={vm['norm_exact_match_pct']:.2f}% | VRAM={gpu_snap.get('pytorch_peak_allocated_mb', 0)}MB | {elapsed}s",
            flush=True,
        )

        if vm["norm_cer"] < best_cer:
            best_cer = vm["norm_cer"]; no_improve = 0
            best_refs, best_hyps = list(refs), list(hyps)
            best_dir = ckpt_dir / "best_model"
            model.save_pretrained(str(best_dir))
            processor.save_pretrained(str(best_dir))
        else:
            no_improve += 1

        # Save full resumable checkpoint after every epoch
        torch.save({
            "epoch": epoch,
            "global_step": global_step,
            "best_val_norm_cer": best_cer,
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": opt.state_dict(),
            "scheduler_state_dict": sched.state_dict(),
            "scaler_state_dict": scaler.state_dict(),
            "rng_state_torch": torch.get_rng_state(),
            "rng_state_numpy": np.random.get_state(),
            "rng_state_python": random.getstate(),
            "config": cfg,
            "history": history,
        }, res_ckpt_path)
        (rep_dir / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

        if no_improve >= patience:
            print(f"[HW-V2 EarlyStopping] No val_norm_cer improvement for {patience} epochs. Stopping at epoch {epoch}.", flush=True)
            break

    # Save curves, predictions, and visual error comparisons for best epoch
    save_curves(history, rep_dir / "loss_and_cer_curves.png")
    pred_rows = [{"file_name": va_rows[i]["file_name"], "gt": best_refs[i], "pred": best_hyps[i]} for i in range(len(va_rows))]
    with (rep_dir / "val_predictions.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file_name", "gt", "pred"])
        w.writeheader(); w.writerows(pred_rows)
    (rep_dir / "val_predictions.json").write_text(json.dumps(pred_rows, indent=2, ensure_ascii=False), encoding="utf-8")
    save_visual_sheet(va_rows, best_refs, best_hyps, rep_dir / "val_visual_comparisons.png")

    best_ep = min(history, key=lambda h: h["val_metrics"]["norm_cer"])
    print(json.dumps({"status": "COMPLETED", "best_epoch": best_ep["epoch"], "best_val_metrics": best_ep["val_metrics"]}, indent=2))


if __name__ == "__main__":
    main()
