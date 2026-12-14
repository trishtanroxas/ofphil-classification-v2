"""
Isolated TrOCR Handwritten Fine-Tuning Script (microsoft/trocr-base-handwritten)
Optimized for 4.0 GB VRAM (NVIDIA RTX 3050 Laptop GPU):
  - FP16 AMP + Gradient Checkpointing + batch_size=2, grad_accum_steps=8 (effective BS=16)
  - Validation-based checkpoint selection (Normalized Character Accuracy on val_98)
  - Early stopping, checkpoint saving, and --resume support
  - Automatic training curves, model comparison figure, and final evaluation on the
    locked 83-sample handwritten test set (used ONLY once after best checkpoint selection).

Does NOT modify PaddleOCR production models, printed OCR, SOP 1, or locked test sets.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageOps
from torch.utils.data import DataLoader, Dataset
from transformers import TrOCRProcessor, VisionEncoderDecoderModel, get_cosine_schedule_with_warmup

ROOT = Path(__file__).resolve().parents[2]
TRAIN_OFPHIL = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt"
TRAIN_SUPP = ROOT / "data/processed/paddleocr_supplementary/handwritten_supp_dict_verified.txt"
VAL_98 = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
TEST_83 = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"

DEFAULT_OUT = ROOT / "models/pipeline_1/stage_02_ocr/experimental_trocr_handwritten"
MODEL_ID = "microsoft/trocr-base-handwritten"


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


def load_list(path: Path) -> list[tuple[str, str]]:
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" in line:
            rel, txt = line.split("\t", 1)
            items.append((rel.strip(), txt.strip()))
    return items


class TrOCRDataset(Dataset):
    def __init__(self, items: list[tuple[str, str]], processor: TrOCRProcessor, max_target_len: int = 80):
        self.items = items
        self.processor = processor
        self.max_target_len = max_target_len

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        rel, text = self.items[idx]
        with Image.open(ROOT / rel) as im:
            rgb = ImageOps.exif_transpose(im).convert("RGB")
        pixel_values = self.processor(images=rgb, return_tensors="pt").pixel_values.squeeze(0)
        labels = self.processor.tokenizer(
            text,
            padding="max_length",
            max_length=self.max_target_len,
            truncation=True,
        ).input_ids
        labels = [l if l != self.processor.tokenizer.pad_token_id else -100 for l in labels]
        return {
            "pixel_values": pixel_values,
            "labels": torch.tensor(labels, dtype=torch.long),
            "text": text,
            "path": rel,
        }


@torch.no_grad()
def evaluate_split(model, processor, items: list[tuple[str, str]], device: str, batch_size: int = 8):
    model.eval()
    preds, gts, paths = [], [], []
    for i in range(0, len(items), batch_size):
        batch = items[i : i + batch_size]
        imgs = [ImageOps.exif_transpose(Image.open(ROOT / rel)).convert("RGB") for rel, _ in batch]
        px = processor(images=imgs, return_tensors="pt").pixel_values.to(device)
        with torch.amp.autocast("cuda", enabled=(device == "cuda"), dtype=torch.float16):
            gen_ids = model.generate(px, max_new_tokens=80)
        decoded = processor.batch_decode(gen_ids, skip_special_tokens=True)
        for (rel, gt), pr in zip(batch, decoded):
            paths.append(rel)
            gts.append(gt)
            preds.append(pr.strip())
    return compute_metrics(preds, gts), preds, gts, paths


def export_figures(hist_df: pd.DataFrame, test_metrics: dict, out_dir: Path):
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].plot(hist_df["epoch"], hist_df["train_loss"], marker="o", color="#2B6CB0")
    axes[0].set_title("TrOCR Training Loss per Epoch", fontweight="bold")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Cross-Entropy Loss")
    axes[0].grid(alpha=0.3)

    axes[1].plot(hist_df["epoch"], hist_df["val_norm_char_acc"] * 100, marker="o", color="#2B6CB0", label="Val Norm Char Acc")
    axes[1].plot(hist_df["epoch"], hist_df["val_norm_exact_match"] * 100, marker="s", color="#D97706", label="Val Norm Exact Match")
    axes[1].set_title("TrOCR Validation Metrics (n=98)", fontweight="bold")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Percentage (%)")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "training_curves.png")
    plt.close(fig)

    # Model comparison on locked 83-sample test set
    models_lbl = ["PaddleOCR\nOfficial", "PaddleOCR\nV5 Fine-Tune", "TrOCR-base\nFine-Tuned"]
    char_accs = [49.69, 52.25, test_metrics["norm_char_acc"] * 100]
    ems = [32.53, 16.87, test_metrics["norm_exact_match"] * 100]
    x = np.arange(len(models_lbl))
    w = 0.35
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    b1 = ax.bar(x - w / 2, char_accs, w, label="Norm Char Acc (%)", color="#2B6CB0")
    b2 = ax.bar(x + w / 2, ems, w, label="Norm Exact Match (%)", color="#D97706")
    ax.set_xticks(x)
    ax.set_xticklabels(models_lbl)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("Locked Handwritten Test Set (n=83): Model Comparison", fontweight="bold")
    ax.legend()
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.2f}%", ha="center", fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "model_comparison.png")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description="Isolated TrOCR-base-handwritten Fine-Tuning (4GB VRAM Optimized)")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch-size", type=int, default=2, help="Per-step batch size (2 is safe for 4GB VRAM)")
    ap.add_argument("--grad-accum", type=int, default=8, help="Gradient accumulation steps (effective BS=16)")
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--weight-decay", type=float, default=1e-2)
    ap.add_argument("--patience", type=int, default=5, help="Early stopping patience on Val Norm Char Acc")
    ap.add_argument("--include-supp", action="store_true", help="Include controlled subset of supplementary handwriting")
    ap.add_argument("--supp-max", type=int, default=500, help="Max supplementary samples when --include-supp is set")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--resume", action="store_true", help="Resume from latest_checkpoint.pt in output-dir")
    ap.add_argument("--dry-run", action="store_true", help="Verify datasets and config without training")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    train_items = load_list(TRAIN_OFPHIL)
    if args.include_supp:
        supp_items = load_list(TRAIN_SUPP)
        rng = np.random.default_rng(args.seed)
        idx = rng.choice(len(supp_items), size=min(args.supp_max, len(supp_items)), replace=False)
        train_items = train_items + [supp_items[i] for i in idx]
    val_items = load_list(VAL_98)
    test_items = load_list(TEST_83)

    print(f"Device: {device} | Train={len(train_items)} | Val={len(val_items)} | Locked Test={len(test_items)}")
    print(f"Config: epochs={args.epochs}, bs={args.batch_size}, grad_accum={args.grad_accum} (eff_bs={args.batch_size*args.grad_accum}), lr={args.lr}, FP16+GradCkpt")

    if args.dry_run:
        for rel, _ in train_items[:2] + val_items[:2] + test_items[:2]:
            assert (ROOT / rel).exists(), f"Missing {rel}"
        print("DRY RUN PASS: Datasets and configuration verified. Zero training launched.")
        return

    args.output_dir.mkdir(parents=True, exist_ok=True)
    processor = TrOCRProcessor.from_pretrained(MODEL_ID)
    model = VisionEncoderDecoderModel.from_pretrained(MODEL_ID)
    model.config.decoder_start_token_id = processor.tokenizer.cls_token_id
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.vocab_size = model.config.decoder.vocab_size
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model = model.to(device)

    train_ds = TrOCRDataset(train_items, processor, max_target_len=80)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=(device == "cuda"))

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    total_steps = max(1, (len(train_loader) // args.grad_accum) * args.epochs)
    scheduler = get_cosine_schedule_with_warmup(optimizer, num_warmup_steps=max(1, int(0.1 * total_steps)), num_training_steps=total_steps)
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    start_epoch = 1
    best_val_acc = -1.0
    best_epoch = 0
    no_improve = 0
    history = []
    resume_ckpt = args.output_dir / "latest_checkpoint.pt"
    if args.resume and resume_ckpt.exists():
        st = torch.load(resume_ckpt, map_location=device, weights_only=False)
        model.load_state_dict(st["model_state_dict"])
        optimizer.load_state_dict(st["optimizer_state_dict"])
        scheduler.load_state_dict(st["scheduler_state_dict"])
        start_epoch = st["epoch"] + 1
        best_val_acc = st["best_val_acc"]
        best_epoch = st["best_epoch"]
        history = st["history"]
        print(f"Resumed from epoch {st['epoch']} (best_val_norm_char_acc={best_val_acc:.4f})")

    t0 = time.time()
    best_dir = args.output_dir / "best_model"

    for epoch in range(start_epoch, args.epochs + 1):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        loss_sum, steps_done = 0.0, 0
        for step, batch in enumerate(train_loader, 1):
            px = batch["pixel_values"].to(device)
            labels = batch["labels"].to(device)
            with torch.amp.autocast("cuda", enabled=(device == "cuda"), dtype=torch.float16):
                outputs = model(pixel_values=px, labels=labels)
                loss = outputs.loss / args.grad_accum
            scaler.scale(loss).backward()
            loss_sum += float(outputs.loss.item())
            steps_done += 1

            if step % args.grad_accum == 0 or step == len(train_loader):
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
                scheduler.step()

        avg_loss = loss_sum / max(1, steps_done)
        val_m, _, _, _ = evaluate_split(model, processor, val_items, device, batch_size=4)
        row = {
            "epoch": epoch,
            "train_loss": round(avg_loss, 4),
            "val_norm_char_acc": val_m["norm_char_acc"],
            "val_norm_cer": val_m["norm_cer"],
            "val_norm_wer": val_m["norm_wer"],
            "val_norm_exact_match": val_m["norm_exact_match"],
            "val_norm_ned": val_m["norm_ned"],
        }
        history.append(row)
        print(
            f"Epoch {epoch:02d}/{args.epochs} | train_loss={avg_loss:.4f} | "
            f"val_char_acc={val_m['norm_char_acc']*100:.2f}% | val_em={val_m['norm_exact_match']*100:.2f}% | "
            f"val_ned={val_m['norm_ned']*100:.2f}%",
            flush=True,
        )

        if val_m["norm_char_acc"] > best_val_acc:
            best_val_acc = val_m["norm_char_acc"]
            best_epoch = epoch
            no_improve = 0
            model.save_pretrained(best_dir)
            processor.save_pretrained(best_dir)
        else:
            no_improve += 1

        torch.save(
            {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "scheduler_state_dict": scheduler.state_dict(),
                "best_val_acc": best_val_acc,
                "best_epoch": best_epoch,
                "history": history,
            },
            resume_ckpt,
        )
        if no_improve >= args.patience:
            print(f"Early stopping at epoch {epoch} (best epoch {best_epoch}, val_char_acc={best_val_acc*100:.2f}%)")
            break

    hist_df = pd.DataFrame(history)
    hist_df.to_csv(args.output_dir / "training_history.csv", index=False)

    # Final evaluation on LOCKED 83-sample test set using best validation checkpoint ONLY
    best_model = VisionEncoderDecoderModel.from_pretrained(best_dir).to(device).eval()
    val_final, _, _, _ = evaluate_split(best_model, processor, val_items, device, batch_size=4)
    test_final, test_preds, test_gts, test_paths = evaluate_split(best_model, processor, test_items, device, batch_size=4)

    pd.DataFrame({
        "image_path": test_paths,
        "ground_truth": test_gts,
        "trocr_pred": test_preds,
        "norm_exact_match": [norm_t(p) == norm_t(g) for p, g in zip(test_preds, test_gts)],
    }).to_csv(args.output_dir / "test_predictions.csv", index=False)

    export_figures(hist_df, test_final, args.output_dir)

    summary = {
        "model_id": MODEL_ID,
        "best_epoch": best_epoch,
        "elapsed_seconds": round(time.time() - t0, 1),
        "val_metrics": val_final,
        "locked_test_83_metrics": test_final,
    }
    with open(args.output_dir / "final_evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== FINAL LOCKED TEST SET (n=83) ===")
    print(json.dumps(test_final, indent=2))


if __name__ == "__main__":
    main()
