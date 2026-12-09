"""
OFPHIL — Stage 1 ResNet-50 Regularized 10-Epoch Training Script
- Dataset: manifest_resnet50_jpeg95_v2_proposed.csv (838 train / 211 val / 205 locked test)
- Fresh ImageNet1K_V2 pretrained ResNet-50, 224x224, batch=8, max_epochs=10
- Regularized augmentation (train only, NO flips):
    RandomAffine(degrees=10, translate=(0.08, 0.08), scale=(0.85, 1.10)),
    RandomPerspective(distortion_scale=0.15, p=0.10),
    RandomGrayscale(p=0.20),
    ColorJitter(brightness=0.25, contrast=0.25, saturation=0.15),
    RandomApply([GaussianBlur(kernel_size=3, sigma=(0.1, 0.8))], p=0.10)
- Regularization: Dropout(0.5), label_smoothing=0.10, AdamW(lr=1e-4, weight_decay=1e-3), CosineAnnealingLR(T_max=10)
- Best checkpoint selected exclusively by Validation Macro F1
- Outputs: models/.../final_v7_reg_10ep/ & reports/pipeline_1/resnet50_reg_10ep/
  (preserves all previous checkpoints untouched)
"""
import csv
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
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv"
OUT_MODEL_DIR = ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v7_reg_10ep"
OUT_REPORT_DIR = ROOT / "reports/pipeline_1/resnet50_reg_10ep"
OUT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = ["government_id", "certificate_of_indigency", "electricity_bill", "water_bill", "medical_certificate"]
SEED = 42
MAX_EPOCHS = 10
BATCH_SIZE = 8
IMG_SIZE = 224
LR = 1e-4
WEIGHT_DECAY = 1e-3
DROPOUT = 0.5
LABEL_SMOOTHING = 0.10


def seed_all(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def get_train_aug_pil():
    return transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.RandomAffine(degrees=10, translate=(0.08, 0.08), scale=(0.85, 1.10)),
        transforms.RandomPerspective(distortion_scale=0.15, p=0.10),
        transforms.RandomGrayscale(p=0.20),
        transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.15),
        transforms.RandomApply([transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 0.8))], p=0.10),
    ])


class DocClsDataset(Dataset):
    def __init__(self, rows, tf):
        self.rows = rows
        self.tf = tf

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        im = Image.open(ROOT / r["file_path"]).convert("RGB")
        return self.tf(im), int(r["label"])


@torch.no_grad()
def eval_split(model, loader, crit, device, desc=None):
    model.eval()
    total_loss = 0.0
    y_true, y_pred, probs = [], [], []
    it = tqdm(loader, desc=desc, leave=False, file=sys.stdout, dynamic_ncols=True) if desc else loader
    for x, y in it:
        x = x.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)
        logits = model(x).float()
        if not torch.isfinite(logits).all():
            raise RuntimeError("Non-finite validation logits detected!")
        loss = crit(logits, y)
        total_loss += loss.item() * x.size(0)
        p = torch.softmax(logits, dim=1).cpu().numpy()
        probs.append(p)
        y_pred.extend(p.argmax(axis=1).tolist())
        y_true.extend(y.cpu().numpy().tolist())
    probs_np = np.vstack(probs)
    yt = np.array(y_true)
    yp = np.array(y_pred)
    try:
        m_auc = float(roc_auc_score(yt, probs_np, multi_class="ovr", average="macro"))
    except Exception:
        m_auc = 0.0
    return {
        "loss": round(total_loss / max(1, len(yt)), 5),
        "accuracy": round(float(accuracy_score(yt, yp)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(yt, yp)), 4),
        "macro_precision": round(float(precision_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4),
        "macro_roc_auc": round(m_auc, 4),
        "y_true": yt,
        "y_pred": yp,
    }


def main():
    seed_all(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_bf16 = (device.type == "cuda" and torch.cuda.is_bf16_supported())
    amp_dtype = torch.bfloat16 if use_bf16 else torch.float16
    gpu_name = torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU"

    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    tr_rows = [r for r in rows if r["split"] == "train"]
    va_rows = [r for r in rows if r["split"] == "val"]
    te_rows = [r for r in rows if r["split"] == "test"]

    print("=" * 84, flush=True)
    print(f" OFPHIL — ResNet-50 Regularized 10-Epoch Training | GPU: {gpu_name}", flush=True)
    print(f" Splits: Train={len(tr_rows)} | Val={len(va_rows)} | Locked Test={len(te_rows)}", flush=True)
    print(f" Reg: Dropout={DROPOUT}, LabelSmooth={LABEL_SMOOTHING}, WD={WEIGHT_DECAY}, LR={LR}, MaxEp={MAX_EPOCHS}", flush=True)
    print("=" * 84, flush=True)

    train_tf = transforms.Compose([
        get_train_aug_pil(),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    tr_loader = DataLoader(DocClsDataset(tr_rows, train_tf), batch_size=BATCH_SIZE, shuffle=True, num_workers=0, pin_memory=(device.type == "cuda"))
    va_loader = DataLoader(DocClsDataset(va_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))
    te_loader = DataLoader(DocClsDataset(te_rows, eval_tf), batch_size=BATCH_SIZE, shuffle=False, num_workers=0, pin_memory=(device.type == "cuda"))

    counts = np.bincount([int(r["label"]) for r in tr_rows], minlength=5)
    cls_w = torch.tensor([len(tr_rows) / (5.0 * max(1, c)) for c in counts], dtype=torch.float32, device=device)

    model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    model.fc = nn.Sequential(nn.Dropout(DROPOUT), nn.Linear(model.fc.in_features, 5))
    model = model.to(device)

    crit = nn.CrossEntropyLoss(weight=cls_w, label_smoothing=LABEL_SMOOTHING)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=MAX_EPOCHS, eta_min=1e-6)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda" and not use_bf16))

    csv_path = OUT_REPORT_DIR / "training_metrics.csv"
    best_ckpt = OUT_MODEL_DIR / "best_model.pt"
    latest_ckpt = OUT_MODEL_DIR / "latest_model.pt"
    fields = [
        "epoch", "lr", "train_loss", "train_acc", "val_loss", "val_acc", "val_bal_acc",
        "val_macro_prec", "val_macro_rec", "val_macro_f1", "val_macro_roc_auc",
        "gpu_mem_mb", "epoch_time_s", "is_best",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writeheader()

    best_mf1, best_ep = -1.0, 0
    epoch_times = []

    try:
        for ep in range(1, MAX_EPOCHS + 1):
            t0 = time.time()
            if device.type == "cuda":
                torch.cuda.reset_peak_memory_stats()
            cur_lr = opt.param_groups[0]["lr"]
            model.train()
            tr_loss_sum = 0.0
            tr_corr = 0

            pbar = tqdm(tr_loader, desc=f"Epoch {ep:02d}/{MAX_EPOCHS} [Train]", leave=False, file=sys.stdout, dynamic_ncols=True)
            for x, y in pbar:
                x = x.to(device, non_blocking=True)
                y = y.to(device, non_blocking=True)
                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", dtype=amp_dtype, enabled=(device.type == "cuda")):
                    logits = model(x)
                loss = crit(logits.float(), y)
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite training loss at epoch {ep}!")
                if scaler.is_enabled():
                    scaler.scale(loss).backward()
                    scaler.step(opt)
                    scaler.update()
                else:
                    loss.backward()
                    opt.step()
                tr_loss_sum += loss.item() * x.size(0)
                tr_corr += int((logits.argmax(dim=1) == y).sum().item())
                pbar.set_postfix(loss=f"{loss.item():.4f}")

            sched.step()
            tr_loss = round(tr_loss_sum / len(tr_rows), 5)
            tr_acc = round(tr_corr / len(tr_rows), 4)
            va = eval_split(model, va_loader, crit, device, desc=f"Epoch {ep:02d}/{MAX_EPOCHS} [Val]  ")
            dur = round(time.time() - t0, 1)
            epoch_times.append(dur)
            eta_min = round((np.mean(epoch_times) * (MAX_EPOCHS - ep)) / 60.0, 1)
            vram = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0

            is_best = va["macro_f1"] > best_mf1 + 1e-4
            if is_best:
                best_mf1, best_ep = va["macro_f1"], ep
                torch.save({"best_epoch": ep, "val_macro_f1": best_mf1, "model_state_dict": model.state_dict()}, best_ckpt)
            torch.save({"epoch": ep, "val_macro_f1": va["macro_f1"], "model_state_dict": model.state_dict()}, latest_ckpt)

            row = {
                "epoch": ep, "lr": f"{cur_lr:.2e}", "train_loss": tr_loss, "train_acc": tr_acc,
                "val_loss": va["loss"], "val_acc": va["accuracy"], "val_bal_acc": va["balanced_accuracy"],
                "val_macro_prec": va["macro_precision"], "val_macro_rec": va["macro_recall"],
                "val_macro_f1": va["macro_f1"], "val_macro_roc_auc": va["macro_roc_auc"],
                "gpu_mem_mb": vram, "epoch_time_s": dur, "is_best": is_best,
            }
            with csv_path.open("a", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=fields).writerow(row)
                f.flush()

            print(
                f"\n[Epoch {ep:02d}/{MAX_EPOCHS}] LR={cur_lr:.2e} | Time={dur:.1f}s | ETA={eta_min:.1f}m | VRAM={vram:.0f}MB | {'*NEW BEST*' if is_best else '          '}\n"
                f"  TRAIN -> Loss: {tr_loss:.4f} | Acc: {tr_acc*100:6.2f}%\n"
                f"  VAL   -> Loss: {va['loss']:.4f} | Acc: {va['accuracy']*100:6.2f}% | BalAcc: {va['balanced_accuracy']*100:6.2f}% | Prec: {va['macro_precision']*100:6.2f}% | Rec: {va['macro_recall']*100:6.2f}% | Macro F1: {va['macro_f1']*100:6.2f}% | AUC: {va['macro_roc_auc']:.4f}",
                flush=True,
            )
    except KeyboardInterrupt:
        print("\n[Interrupted by Ctrl+C] Completed logs and checkpoints safely preserved.", flush=True)

    # Final evaluation on Val (211) & Locked Test (205 / 161 conservative)
    if best_ckpt.exists():
        ckpt = torch.load(best_ckpt, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"])
        va_best = eval_split(model, va_loader, crit, device)
        te_all = eval_split(model, te_loader, crit, device)
        cons_idxs = [i for i, r in enumerate(te_rows) if str(r.get("conservative_eval_eligible")).lower() == "true"]
        yt_c = te_all["y_true"][cons_idxs]
        yp_c = te_all["y_pred"][cons_idxs]

        out = {
            "model": "ResNet-50 (Regularized 10ep)",
            "best_epoch": best_ep,
            "checkpoint": str(best_ckpt.relative_to(ROOT)),
            "val_overall": {k: va_best[k] for k in ("loss", "accuracy", "balanced_accuracy", "macro_precision", "macro_recall", "macro_f1", "macro_roc_auc")},
            "test_overall_205": {k: te_all[k] for k in ("loss", "accuracy", "balanced_accuracy", "macro_precision", "macro_recall", "macro_f1", "macro_roc_auc")},
            "test_conservative_161": {
                "n": len(cons_idxs),
                "accuracy": round(float(accuracy_score(yt_c, yp_c)), 4),
                "balanced_accuracy": round(float(balanced_accuracy_score(yt_c, yp_c)), 4),
                "macro_precision": round(float(precision_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
                "macro_recall": round(float(recall_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
                "macro_f1": round(float(f1_score(yt_c, yp_c, average="macro", zero_division=0)), 4),
            },
            "test_per_class_205": classification_report(te_all["y_true"], te_all["y_pred"], target_names=CLASS_NAMES, output_dict=True, zero_division=0),
            "test_confusion_matrix_205": confusion_matrix(te_all["y_true"], te_all["y_pred"], labels=list(range(5))).tolist(),
        }
        (OUT_REPORT_DIR / "evaluation_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
        print("\n=== FINAL EVALUATION ===", flush=True)
        print("Val Overall (211):", out["val_overall"], flush=True)
        print("Locked Test (205):", out["test_overall_205"], flush=True)
        print("Conservative Test (161):", out["test_conservative_161"], flush=True)


if __name__ == "__main__":
    main()
