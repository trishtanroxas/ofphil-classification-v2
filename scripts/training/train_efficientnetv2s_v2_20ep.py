"""
OFPHIL — EfficientNetV2-S Stage 4A Training Script V2 (Strict 20 Max Epochs)
- Separate versioned script (preserves train_efficientnetv2s_optionC2_20ep.py untouched)
- Dataset: manifest_optionC2_locked.csv (758 train / 158 conservative val / 262 conservative test / 380 locked test)
- Encoding: 100% JPEG Q95 (0 Q85 references)
- Precision: Native Ampere BF16 AMP (train) + FP32 master weights, FP32 BCEWithLogitsLoss, FP32 Val/Test
- Dynamic pos_weight recalculated strictly from training split (Authentic=0, Manipulated=1)
- Improved multiline percentage-formatted terminal display + real-time tqdm train/val bars + graceful Ctrl+C
"""
import csv
import io
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v4_optionC2/manifest_optionC2_locked.csv"
OUT_MODEL_DIR = ROOT / "models/pipeline_1/stage_04_authenticity/efficientnetv2_s_v2_20ep"
OUT_REPORT_DIR = ROOT / "reports/pipeline_1/efficientnetv2_s_v2_20ep"
OUT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
IMG_SIZE = 384
BATCH_SIZE = 2
MAX_EPOCHS = 20
PATIENCE = 10
LR = 1e-4
WEIGHT_DECAY = 1e-4


def seed_all(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class RandomJPEGRecompression:
    def __init__(self, qmin=45, qmax=95, p=0.50):
        self.qmin, self.qmax, self.p = qmin, qmax, p

    def __call__(self, img):
        if random.random() > self.p:
            return img
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=random.randint(self.qmin, self.qmax))
        buf.seek(0)
        return Image.open(buf).convert("RGB")


class Stage4Dataset(Dataset):
    def __init__(self, rows, tf):
        self.rows = rows
        self.tf = tf

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        p = Path(r["image_path"])
        if not p.is_absolute():
            p = ROOT / p
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            x = self.tf(im)
        return x, torch.tensor(float(r["label"]), dtype=torch.float32)


def compute_binary_metrics(y_true, probs, threshold=0.5):
    yt = np.asarray(y_true, dtype=np.int32)
    pr = np.asarray(probs, dtype=np.float64)
    yp = (pr >= threshold).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(yt, yp, labels=[0, 1]).ravel()
    spec = tn / max(1, tn + fp)
    auc = float(roc_auc_score(yt, pr)) if len(np.unique(yt)) > 1 else 0.0
    return {
        "accuracy": round(float(accuracy_score(yt, yp)), 4),
        "precision": round(float(precision_score(yt, yp, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, yp, zero_division=0)), 4),
        "f1": round(float(f1_score(yt, yp, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "specificity": round(float(spec), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


@torch.no_grad()
def evaluate_loader(model, loader, crit, device, temperature=1.0, threshold=0.5, desc=None):
    model.eval()
    total_loss = 0.0
    all_logits, all_labels = [], []
    it = tqdm(loader, desc=desc, leave=False, file=sys.stdout, dynamic_ncols=True) if desc else loader
    for x, y in it:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)
        logits = model(x).squeeze(-1).float()
        if not torch.isfinite(logits).all():
            raise RuntimeError("Non-finite validation logits detected!")
        loss = crit(logits, y.float())
        if not torch.isfinite(loss):
            raise RuntimeError("Non-finite validation loss detected!")
        total_loss += loss.item() * x.size(0)
        all_logits.extend(logits.cpu().numpy().tolist())
        all_labels.extend(y.cpu().numpy().tolist())
    logits_np = np.asarray(all_logits, dtype=np.float64)
    probs_np = 1.0 / (1.0 + np.exp(-np.clip(logits_np / max(1e-3, temperature), -50, 50)))
    m = compute_binary_metrics(all_labels, probs_np, threshold=threshold)
    m["loss"] = round(total_loss / max(1, len(all_labels)), 5)
    return m, logits_np, np.asarray(all_labels, dtype=np.int32)


def calibrate_on_val(logits_np, labels_np):
    best_T, best_nll = 1.0, float("inf")
    for T in np.linspace(0.5, 3.0, 51):
        p = np.clip(1.0 / (1.0 + np.exp(-np.clip(logits_np / T, -50, 50))), 1e-7, 1 - 1e-7)
        nll = -float(np.mean(labels_np * np.log(p) + (1 - labels_np) * np.log(1 - p)))
        if nll < best_nll:
            best_nll, best_T = nll, float(round(T, 3))
    probs = 1.0 / (1.0 + np.exp(-np.clip(logits_np / best_T, -50, 50)))
    best_t, best_mf1 = 0.50, -1.0
    for t in np.linspace(0.10, 0.90, 81):
        mf1 = f1_score(labels_np, (probs >= t).astype(np.int32), average="macro", zero_division=0)
        if mf1 > best_mf1:
            best_mf1, best_t = float(mf1), float(round(t, 3))
    return best_T, best_t


def main():
    seed_all(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_bf16 = (device.type == "cuda" and torch.cuda.is_bf16_supported())
    amp_dtype = torch.bfloat16 if use_bf16 else torch.float32
    gpu_name = torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU"

    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    tr_rows = [r for r in rows if r["split"] == "train"]
    va_cons = [r for r in rows if r["split"] == "val" and str(r.get("conservative_val_eligible")).lower() == "true"]
    te_cons = [r for r in rows if r["split"] == "test" and str(r.get("conservative_eval_eligible")).lower() == "true"]
    te_all = [r for r in rows if r["split"] == "test"]

    n_neg = sum(1 for r in tr_rows if int(r["label"]) == 0)
    n_pos = sum(1 for r in tr_rows if int(r["label"]) == 1)
    pos_weight_val = round(n_neg / max(1, n_pos), 4)

    print("=" * 84, flush=True)
    print(f" OFPHIL — EfficientNetV2-S V2 Training | GPU: {gpu_name}", flush=True)
    print(f" Precision: {'BF16 AMP (train) + FP32 (loss/val)' if use_bf16 else 'FP32'} | Max Epochs: {MAX_EPOCHS} | Patience: {PATIENCE}", flush=True)
    print(f" Splits: Train={len(tr_rows)} (Auth={n_neg}, Manip={n_pos}, pos_weight={pos_weight_val}) | Val_Cons={len(va_cons)} | Test_Cons={len(te_cons)} | Test_All={len(te_all)}", flush=True)
    print("=" * 84, flush=True)

    train_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        RandomJPEGRecompression(45, 95, p=0.50),
        transforms.RandomApply([transforms.GaussianBlur(3, sigma=(0.1, 0.8))], p=0.20),
        transforms.RandomGrayscale(p=0.20),
        transforms.ColorJitter(brightness=0.15, contrast=0.20, saturation=0.15, hue=0.02),
        transforms.RandomRotation(degrees=5),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(Stage4Dataset(tr_rows, train_tf), batch_size=BATCH_SIZE, shuffle=True, drop_last=True, num_workers=0, pin_memory=(device.type == "cuda"))
    va_loader = DataLoader(Stage4Dataset(va_cons, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    te_cons_loader = DataLoader(Stage4Dataset(te_cons, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    te_all_loader = DataLoader(Stage4Dataset(te_all, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))

    model = models.efficientnet_v2_s(weights=models.EfficientNet_V2_S_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    model = model.to(device)

    crit = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([pos_weight_val], dtype=torch.float32, device=device))
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=MAX_EPOCHS, eta_min=1e-6)

    csv_path = OUT_REPORT_DIR / "training_metrics.csv"
    log_path = OUT_REPORT_DIR / "training.log"
    best_ckpt = OUT_MODEL_DIR / "best_model.pt"
    latest_ckpt = OUT_MODEL_DIR / "latest_model.pt"

    fields = [
        "epoch", "lr", "train_loss", "train_acc", "train_prec", "train_rec", "train_f1", "train_macro_f1",
        "val_loss", "val_acc", "val_prec", "val_rec", "val_f1", "val_macro_f1", "val_roc_auc", "val_specificity",
        "gpu_mem_mb", "epoch_time_s", "is_best", "early_stop_counter",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writeheader()

    best_mf1, best_ep, no_improve = -1.0, 0, 0
    epoch_times = []

    try:
        for ep in range(1, MAX_EPOCHS + 1):
            t0 = time.time()
            if device.type == "cuda":
                torch.cuda.reset_peak_memory_stats()
            cur_lr = opt.param_groups[0]["lr"]
            model.train()
            tr_loss_sum = 0.0
            tr_logits_all, tr_labels_all = [], []

            pbar = tqdm(tr_loader, desc=f"Epoch {ep:02d}/{MAX_EPOCHS} [Train]", leave=False, file=sys.stdout, dynamic_ncols=True)
            for step_i, (x, y) in enumerate(pbar):
                x = x.to(device, non_blocking=True)
                y = y.to(device, non_blocking=True)
                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", dtype=amp_dtype, enabled=use_bf16):
                    logits = model(x).squeeze(-1)
                loss = crit(logits.float(), y.float())
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite training loss at epoch {ep}, batch {step_i}!")
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                tr_loss_sum += loss.item() * x.size(0)
                tr_logits_all.extend(logits.detach().float().cpu().numpy().tolist())
                tr_labels_all.extend(y.cpu().numpy().tolist())
                pbar.set_postfix(loss=f"{loss.item():.4f}")

            sched.step()
            tr_probs = 1.0 / (1.0 + np.exp(-np.clip(np.asarray(tr_logits_all), -50, 50)))
            tr_m = compute_binary_metrics(tr_labels_all, tr_probs, threshold=0.5)
            tr_loss = round(tr_loss_sum / max(1, len(tr_labels_all)), 5)

            va_m, _, _ = evaluate_loader(model, va_loader, crit, device, desc=f"Epoch {ep:02d}/{MAX_EPOCHS} [Val]  ")
            dur = round(time.time() - t0, 1)
            epoch_times.append(dur)
            eta_min = round((np.mean(epoch_times) * (MAX_EPOCHS - ep)) / 60.0, 1)
            vram = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

            is_best = va_m["macro_f1"] > best_mf1 + 1e-4
            if is_best:
                best_mf1, best_ep, no_improve = va_m["macro_f1"], ep, 0
                torch.save({"epoch": ep, "val_macro_f1": best_mf1, "state_dict": model.state_dict()}, best_ckpt)
            else:
                no_improve += 1
            torch.save({"epoch": ep, "val_macro_f1": va_m["macro_f1"], "state_dict": model.state_dict()}, latest_ckpt)

            row = {
                "epoch": ep, "lr": f"{cur_lr:.2e}",
                "train_loss": tr_loss, "train_acc": tr_m["accuracy"], "train_prec": tr_m["precision"],
                "train_rec": tr_m["recall"], "train_f1": tr_m["f1"], "train_macro_f1": tr_m["macro_f1"],
                "val_loss": va_m["loss"], "val_acc": va_m["accuracy"], "val_prec": va_m["precision"],
                "val_rec": va_m["recall"], "val_f1": va_m["f1"], "val_macro_f1": va_m["macro_f1"],
                "val_roc_auc": va_m["roc_auc"], "val_specificity": va_m["specificity"],
                "gpu_mem_mb": vram, "epoch_time_s": dur, "is_best": is_best,
                "early_stop_counter": f"{no_improve}/{PATIENCE}",
            }
            with csv_path.open("a", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=fields).writerow(row)
                f.flush()

            summary_block = (
                f"\n[Epoch {ep:02d}/{MAX_EPOCHS}] LR={cur_lr:.2e} | Time={dur:.1f}s | ETA={eta_min:.1f}m | VRAM={vram:.0f}MB | {'*NEW BEST*' if is_best else 'No improv '} | ES={no_improve}/{PATIENCE}\n"
                f"  TRAIN -> Loss: {tr_loss:.4f} | Acc: {tr_m['accuracy']*100:6.2f}% | Prec: {tr_m['precision']*100:6.2f}% | Rec: {tr_m['recall']*100:6.2f}% | F1: {tr_m['f1']*100:6.2f}% | Macro F1: {tr_m['macro_f1']*100:6.2f}%\n"
                f"  VAL   -> Loss: {va_m['loss']:.4f} | Acc: {va_m['accuracy']*100:6.2f}% | Prec: {va_m['precision']*100:6.2f}% | Rec: {va_m['recall']*100:6.2f}% | F1: {va_m['f1']*100:6.2f}% | Macro F1: {va_m['macro_f1']*100:6.2f}% | AUC: {va_m['roc_auc']:.4f} | Spec: {va_m['specificity']*100:6.2f}%"
            )
            print(summary_block, flush=True)
            with log_path.open("a", encoding="utf-8") as lf:
                lf.write(summary_block + "\n")
                lf.flush()

            if no_improve >= PATIENCE:
                print(f"\n[Early Stopping] Stopped at epoch {ep} (Best Epoch: {best_ep}, Best Val Macro F1: {best_mf1*100:.2f}%)", flush=True)
                break
    except KeyboardInterrupt:
        print("\n[Interrupted by Ctrl+C] Completed epoch logs and checkpoints safely preserved.", flush=True)

    if best_ckpt.exists():
        ckpt = torch.load(best_ckpt, map_location=device, weights_only=True)
        model.load_state_dict(ckpt["state_dict"])
        _, val_logits, val_labels = evaluate_loader(model, va_loader, crit, device)
        best_T, best_t = calibrate_on_val(val_logits, val_labels)
        va_cal, _, _ = evaluate_loader(model, va_loader, crit, device, temperature=best_T, threshold=best_t)
        te_c, _, _ = evaluate_loader(model, te_cons_loader, crit, device, temperature=best_T, threshold=best_t)
        te_l, _, _ = evaluate_loader(model, te_all_loader, crit, device, temperature=best_T, threshold=best_t)
        ckpt["temperature"] = best_T
        ckpt["calibrated_threshold"] = best_t
        torch.save(ckpt, best_ckpt)

        res = {
            "model": "EfficientNetV2-S",
            "best_epoch": best_ep,
            "temperature": best_T,
            "calibrated_threshold": best_t,
            "val_conservative_158": va_cal,
            "test_primary_conservative_262": te_c,
            "test_supplementary_locked_380": te_l,
        }
        (OUT_REPORT_DIR / "evaluation_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        print("\n=== FINAL CALIBRATED EVALUATION ===", flush=True)
        print(f"Best Epoch={best_ep} | Temp={best_T} | Threshold={best_t}", flush=True)
        print("Val Conservative (158):", va_cal, flush=True)
        print("Test Primary Conservative (262):", te_c, flush=True)
        print("Test Supplementary Locked (380):", te_l, flush=True)


if __name__ == "__main__":
    main()
