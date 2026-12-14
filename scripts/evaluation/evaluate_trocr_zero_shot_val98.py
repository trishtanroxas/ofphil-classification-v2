"""
Zero-shot baseline evaluation of microsoft/trocr-base-handwritten on the 98-sample
OFPHIL handwritten validation set + dataset integrity & leakage verification.

Does NOT touch the 83-sample locked test set, does NOT modify any datasets, and does NOT train.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import pandas as pd
import torch
from PIL import Image, ImageOps
from transformers import TrOCRProcessor, VisionEncoderDecoderModel

ROOT = Path(__file__).resolve().parents[2]
TRAIN_OFPHIL = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt"
TRAIN_SUPP = ROOT / "data/processed/paddleocr_supplementary/handwritten_supp_dict_verified.txt"
VAL_98 = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
TEST_83 = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"

OUT_DIR = ROOT / "reports/pipeline_1/stage_02_text_recognition/trocr_handwritten_baseline"
OUT_DIR.mkdir(parents=True, exist_ok=True)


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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_datasets() -> dict:
    splits = {
        "train_ofphil": load_list(TRAIN_OFPHIL),
        "train_supp": load_list(TRAIN_SUPP),
        "val_98": load_list(VAL_98),
        "test_83": load_list(TEST_83),
    }
    info = {}
    shas = {}
    for name, items in splits.items():
        missing = 0
        s_set = set()
        dup_in_split = 0
        for rel, _ in items:
            p = ROOT / rel
            if not p.exists():
                missing += 1
            else:
                h = sha256_file(p)
                if h in s_set:
                    dup_in_split += 1
                s_set.add(h)
        shas[name] = s_set
        info[name] = {
            "count": len(items),
            "missing_files": missing,
            "unique_sha256": len(s_set),
            "internal_exact_dups": dup_in_split,
        }

    overlaps = {
        "train_ofphil_vs_val98": len(shas["train_ofphil"] & shas["val_98"]),
        "train_ofphil_vs_test83": len(shas["train_ofphil"] & shas["test_83"]),
        "train_supp_vs_val98": len(shas["train_supp"] & shas["val_98"]),
        "train_supp_vs_test83": len(shas["train_supp"] & shas["test_83"]),
        "val98_vs_test83": len(shas["val_98"] & shas["test_83"]),
    }
    return {"splits": info, "sha256_overlaps": overlaps}


def main():
    t0 = time.time()
    audit = verify_datasets()
    print("=== Dataset Integrity & Leakage Audit ===")
    print(json.dumps(audit, indent=2))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_id = "microsoft/trocr-base-handwritten"
    print(f"\nLoading {model_id} on {device} (FP16 zero-shot)...", flush=True)
    processor = TrOCRProcessor.from_pretrained(model_id)
    model = VisionEncoderDecoderModel.from_pretrained(model_id).to(device).eval()

    val_items = load_list(VAL_98)
    preds, gts, paths = [], [], []
    batch_size = 8
    with torch.no_grad():
        for i in range(0, len(val_items), batch_size):
            batch = val_items[i : i + batch_size]
            imgs = [ImageOps.exif_transpose(Image.open(ROOT / rel)).convert("RGB") for rel, _ in batch]
            pixel_values = processor(images=imgs, return_tensors="pt").pixel_values.to(device)
            with torch.amp.autocast("cuda", enabled=(device == "cuda"), dtype=torch.float16):
                gen_ids = model.generate(pixel_values, max_new_tokens=80)
            decoded = processor.batch_decode(gen_ids, skip_special_tokens=True)
            for (rel, gt), pr in zip(batch, decoded):
                paths.append(rel)
                gts.append(gt)
                preds.append(pr.strip())

    metrics = compute_metrics(preds, gts)
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / 1024**2, 1) if device == "cuda" else 0.0
    elapsed = round(time.time() - t0, 1)

    pd.DataFrame({
        "image_path": paths,
        "ground_truth": gts,
        "trocr_zero_shot_pred": preds,
        "norm_exact_match": [norm_t(p) == norm_t(g) for p, g in zip(preds, gts)],
    }).to_csv(OUT_DIR / "trocr_zero_shot_val98_predictions.csv", index=False)

    out = {
        "model_id": model_id,
        "eval_split": "handwritten_val_ofphil_98_verified.txt (n=98)",
        "locked_test_touched": False,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": elapsed,
        "dataset_audit": audit,
        "trocr_zero_shot_val98": metrics,
    }
    with open(OUT_DIR / "trocr_zero_shot_val98_summary.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print("\n=== TrOCR-base-handwritten Zero-Shot on Val98 ===")
    print(json.dumps(metrics, indent=2))
    print(f"Peak VRAM: {peak_vram_mb} MB | Elapsed: {elapsed}s")


if __name__ == "__main__":
    main()
