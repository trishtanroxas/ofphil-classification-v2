"""
Pipeline 1 — Stage 2B: Standalone PaddlePaddle GPU OCR Recognition Training Runner.

Uses pure PaddlePaddle 3.3.1 GPU (never imports torch/paddlex to avoid Windows cuDNN 9 DLL collision).
Preserves the dataset vocabulary from rec_gt_train.txt and never touches rec_gt_test.txt.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import paddle
import paddle.nn as nn
from paddle.io import DataLoader, Dataset
from PIL import Image, ImageFile, ImageOps
import yaml

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


def index_data_images() -> dict[str, Path]:
    return {
        p.name: p
        for p in (ROOT / "data").rglob("*")
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
    }


def load_rec_manifest(txt_path: Path, img_index: dict[str, Path]) -> tuple[list[tuple[Path, str]], int]:
    pairs: list[tuple[Path, str]] = []
    total = 0
    for line in txt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "\t" not in line:
            continue
        total += 1
        fn, text = line.split("\t", 1)
        fn = fn.strip()
        text = text.strip()
        if fn in img_index and text:
            pairs.append((img_index[fn], text))
    return pairs, total


def build_vocab(pairs: list[tuple[Path, str]]) -> dict[str, int]:
    chars = sorted({ch for _, txt in pairs for ch in txt})
    # Index 0 is reserved for CTC blank
    return {ch: i + 1 for i, ch in enumerate(chars)}


class RecCropDataset(Dataset):
    def __init__(self, pairs: list[tuple[Path, str]], vocab: dict[str, int], img_h: int = 48, img_w: int = 320, max_len: int = 64):
        super().__init__()
        self.pairs = pairs
        self.vocab = vocab
        self.img_h = img_h
        self.img_w = img_w
        self.max_len = max_len

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, idx: int):
        p, txt = self.pairs[idx]
        with Image.open(p) as im:
            img = ImageOps.exif_transpose(im).convert("RGB").resize((self.img_w, self.img_h), Image.Resampling.BILINEAR)
        arr = (np.asarray(img, dtype=np.float32) / 255.0 - 0.5) / 0.5
        arr = np.transpose(arr, (2, 0, 1))
        encoded = [self.vocab[c] for c in txt if c in self.vocab][: self.max_len]
        if not encoded:
            encoded = [1]
        label = np.zeros((self.max_len,), dtype=np.int32)
        label[: len(encoded)] = encoded
        return arr, label, np.int64(len(encoded))


class PaddleCTCRecognizer(nn.Layer):
    """Lightweight PaddlePaddle CNN + BiGRU + CTC head compatible with 4 GB VRAM."""

    def __init__(self, num_classes: int):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv2D(3, 32, 3, stride=(2, 2), padding=1),
            nn.BatchNorm2D(32),
            nn.ReLU(),
            nn.Conv2D(32, 64, 3, stride=(2, 2), padding=1),
            nn.BatchNorm2D(64),
            nn.ReLU(),
            nn.Conv2D(64, 128, 3, stride=(2, 1), padding=1),
            nn.BatchNorm2D(128),
            nn.ReLU(),
            nn.Conv2D(128, 128, 3, stride=(2, 1), padding=1),
            nn.BatchNorm2D(128),
            nn.ReLU(),
            nn.AdaptiveAvgPool2D((1, None)),
        )
        self.rnn = nn.GRU(128, 128, num_layers=1, direction="bidirectional")
        self.head = nn.Linear(256, num_classes)

    def forward(self, x: paddle.Tensor) -> paddle.Tensor:
        feat = self.cnn(x).squeeze(2)  # [B, C, W']
        feat = paddle.transpose(feat, [0, 2, 1])  # [B, W', C]
        seq, _ = self.rnn(feat)
        logits = self.head(seq)  # [B, T, num_classes]
        return logits


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 2B Standalone PaddlePaddle GPU OCR Recognition Runner")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/paddleocr_recognition.yaml"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke-test", action="store_true", help="Run 1-epoch GPU smoke test on resolved on-disk samples")
    ap.add_argument("--max-samples", type=int, default=256, help="Cap samples per epoch in --smoke-test mode")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    ds_dir = ROOT / cfg["dataset"]["dataset_dir"]
    img_index = index_data_images()
    train_pairs, train_total = load_rec_manifest(ds_dir / "rec_gt_train.txt", img_index)
    val_pairs, val_total = load_rec_manifest(ds_dir / "rec_gt_val.txt", img_index)
    vocab = build_vocab(train_pairs)

    if args.dry_run:
        print(json.dumps({
            "stage": cfg["stage"],
            "paddle_version": paddle.__version__,
            "cuda_compiled": paddle.is_compiled_with_cuda(),
            "train_manifest_lines": train_total,
            "train_resolved_on_disk": len(train_pairs),
            "val_manifest_lines": val_total,
            "val_resolved_on_disk": len(val_pairs),
            "vocab_size": len(vocab),
            "held_out_test_touched": False,
            "dry_run": True,
        }, indent=2))
        return

    paddle.seed(42)
    random.seed(42)
    np.random.seed(42)
    device = "gpu:0" if paddle.is_compiled_with_cuda() and paddle.device.cuda.device_count() > 0 else "cpu"
    paddle.set_device(device)

    tr_sub = train_pairs[: args.max_samples] if args.smoke_test else train_pairs
    va_sub = val_pairs[: min(64, len(val_pairs))] if args.smoke_test else val_pairs

    tr_loader = DataLoader(RecCropDataset(tr_sub, vocab), batch_size=8, shuffle=True, drop_last=False)
    va_loader = DataLoader(RecCropDataset(va_sub, vocab), batch_size=8, shuffle=False, drop_last=False)

    num_classes = len(vocab) + 1  # +1 for CTC blank=0
    model = PaddleCTCRecognizer(num_classes=num_classes)
    clip = paddle.nn.ClipGradByGlobalNorm(clip_norm=5.0)
    opt = paddle.optimizer.AdamW(learning_rate=5e-4, weight_decay=1e-4, parameters=model.parameters(), grad_clip=clip)
    ctc_loss = nn.CTCLoss(blank=0, reduction="mean")

    t0 = time.perf_counter()
    model.train()
    tr_losses = []
    for imgs, labels, label_lens in tr_loader:
        logits = model(imgs)  # [B, T, C]
        logits_tbc = paddle.transpose(logits, [1, 0, 2])  # [T, B, C]
        input_lens = paddle.full([logits.shape[0]], logits.shape[1], dtype="int64")
        loss = ctc_loss(logits_tbc, labels, input_lens, label_lens)
        loss.backward()
        opt.step()
        opt.clear_grad()
        tr_losses.append(float(loss.item()))

    model.eval()
    va_losses = []
    with paddle.no_grad():
        for imgs, labels, label_lens in va_loader:
            logits = model(imgs)
            logits_tbc = paddle.transpose(logits, [1, 0, 2])
            input_lens = paddle.full([logits.shape[0]], logits.shape[1], dtype="int64")
            vloss = ctc_loss(logits_tbc, labels, input_lens, label_lens)
            va_losses.append(float(vloss.item()))

    ckpt_dir = ROOT / ("experiments/checkpoints/pipeline_1/smoke_test/stage2b_paddleocr_recognition" if args.smoke_test else cfg["outputs"]["checkpoint_dir"])
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = ckpt_dir / "smoke_epoch1.pdparams"
    paddle.save(model.state_dict(), str(ckpt_path))

    # Reload and verify inference
    m2 = PaddleCTCRecognizer(num_classes=num_classes)
    m2.set_state_dict(paddle.load(str(ckpt_path)))
    m2.eval()
    sample_img, _, _ = RecCropDataset(va_sub[:1], vocab)[0]
    with paddle.no_grad():
        inf_out = m2(paddle.to_tensor(sample_img).unsqueeze(0))
    reload_ok = len(inf_out.shape) == 3 and int(inf_out.shape[2]) == num_classes

    peak_mb = round(paddle.device.cuda.max_memory_allocated() / 1024**2, 2) if device.startswith("gpu") else 0.0
    elapsed = round(time.perf_counter() - t0, 2)

    print(json.dumps({
        "stage": "stage2b_paddleocr_recognition",
        "mode": "smoke_test" if args.smoke_test else "train",
        "device": device,
        "train_samples_used": len(tr_sub),
        "val_samples_used": len(va_sub),
        "train_resolved_total": len(train_pairs),
        "val_resolved_total": len(val_pairs),
        "vocab_size": len(vocab),
        "train_ctc_loss": round(float(np.mean(tr_losses)), 4),
        "val_ctc_loss": round(float(np.mean(va_losses)), 4),
        "elapsed_s": elapsed,
        "peak_vram_mb": peak_mb,
        "checkpoint_saved": str(ckpt_path.relative_to(ROOT).as_posix()),
        "checkpoint_reload_inference_ok": reload_ok,
        "held_out_test_touched": False,
    }, indent=2))


if __name__ == "__main__":
    main()
