"""
Shared TrOCR utilities for OFPHIL Pipeline 1 (Stage 2B Printed & Handwritten).
Provides EXIF-aware cropping, document-level splitting, text normalization,
edit-distance CER/WER/Character Accuracy/Exact Match, repetition diagnostics,
and dedicated vs. reserved GPU VRAM monitoring.
"""
from __future__ import annotations

import gc
import random
import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageFile, ImageOps
from torch.utils.data import Dataset

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())


def normalize_ocr_text(s: str) -> str:
    """Case-sensitive, punctuation-preserving, whitespace-collapsed normalization."""
    return " ".join(str(s or "").strip().split())


def edit_ops(ref: list, hyp: list) -> Tuple[int, int, int, int]:
    """Exact DP edit distance returning (distance, substitutions, deletions, insertions)."""
    m, n = len(ref), len(hyp)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    op = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        dp[i][0] = i; op[i][0] = 2
    for j in range(1, n + 1):
        dp[0][j] = j; op[0][j] = 3
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]; op[i][j] = 0
            else:
                cs, cd, ci = dp[i - 1][j - 1] + 1, dp[i - 1][j] + 1, dp[i][j - 1] + 1
                best = min(cs, cd, ci)
                dp[i][j] = best
                op[i][j] = 1 if best == cs else (2 if best == cd else 3)
    i, j = m, n
    subs = dels = ins = 0
    while i > 0 or j > 0:
        c = op[i][j]
        if c == 0: i -= 1; j -= 1
        elif c == 1: subs += 1; i -= 1; j -= 1
        elif c == 2: dels += 1; i -= 1
        else: ins += 1; j -= 1
    return dp[m][n], subs, dels, ins


def has_repeated_token_loop(text: str, min_repeats: int = 4) -> bool:
    """Detect degenerate decoder repetition loops (e.g. 'the the the the')."""
    toks = normalize_ocr_text(text).split()
    if len(toks) < min_repeats:
        return False
    run = 1
    for i in range(1, len(toks)):
        if toks[i] == toks[i - 1]:
            run += 1
            if run >= min_repeats:
                return True
        else:
            run = 1
    return False


def compute_ocr_metrics(refs: List[str], hyps: List[str]) -> Dict[str, object]:
    tot_ref_chars = tot_subs = tot_dels = tot_ins = tot_char_dist = 0
    tot_ref_words = tot_word_dist = exact_matches = n_samples = empty_preds = rep_loops = 0
    for ref_s, hyp_s in zip(refs, hyps):
        ref_s = normalize_ocr_text(ref_s)
        hyp_s = normalize_ocr_text(hyp_s)
        if not ref_s:
            continue
        n_samples += 1
        if not hyp_s:
            empty_preds += 1
        if has_repeated_token_loop(hyp_s):
            rep_loops += 1
        if ref_s == hyp_s:
            exact_matches += 1
        dist, s, d, ins = edit_ops(list(ref_s), list(hyp_s))
        tot_ref_chars += len(ref_s); tot_char_dist += dist
        tot_subs += s; tot_dels += d; tot_ins += ins
        rw, hw = ref_s.split(), hyp_s.split()
        wdist, _, _, _ = edit_ops(rw, hw)
        tot_ref_words += len(rw); tot_word_dist += wdist

    cer = tot_char_dist / max(1, tot_ref_chars)
    wer = tot_word_dist / max(1, tot_ref_words)
    char_acc = max(0.0, (1.0 - cer) * 100.0)
    exact_acc = (exact_matches / max(1, n_samples)) * 100.0
    correct_chars = max(0, tot_ref_chars - tot_subs - tot_dels)
    return {
        "val_samples": n_samples,
        "character_accuracy_pct": round(char_acc, 2),
        "cer": round(cer, 4),
        "wer": round(wer, 4),
        "exact_match_accuracy_pct": round(exact_acc, 2),
        "empty_prediction_count": empty_preds,
        "repeated_token_loop_count": rep_loops,
        "avg_prediction_length": round(float(np.mean([len(normalize_ocr_text(h)) for h in hyps])) if hyps else 0.0, 2),
        "correct_chars": correct_chars,
        "total_ref_chars": tot_ref_chars,
        "substitutions": tot_subs,
        "deletions": tot_dels,
        "insertions": tot_ins,
    }


def get_gpu_memory_snapshot() -> Dict[str, object]:
    """Report dedicated VRAM capacity vs. PyTorch allocated/reserved memory honestly."""
    if not torch.cuda.is_available():
        return {"cuda_available": False}
    free_b, total_b = torch.cuda.mem_get_info()
    alloc_mb = torch.cuda.max_memory_allocated() / 1024**2
    res_mb = torch.cuda.max_memory_reserved() / 1024**2
    total_mb = total_b / 1024**2
    return {
        "cuda_available": True,
        "dedicated_vram_total_mb": round(total_mb, 2),
        "dedicated_vram_free_mb": round(free_b / 1024**2, 2),
        "pytorch_peak_allocated_mb": round(alloc_mb, 2),
        "pytorch_peak_reserved_mb": round(res_mb, 2),
        "exceeded_dedicated_vram": alloc_mb > total_mb or res_mb > total_mb,
    }


def load_verified_ocr_crops(category: str, ocr_csv: Path, det_csv: Path) -> List[Dict[str, object]]:
    """Load verified printed or handwritten crops separately (never mixing categories)."""
    df_ocr = pd.read_csv(ocr_csv, dtype=str).fillna("")
    df_det = pd.read_csv(det_csv, dtype=str).fillna("")
    det_map = {}
    for _, r in df_det.iterrows():
        try:
            bid = str(int(float(r["box_id"])))
            bx, by, bw, bh = float(r["bbox_x"]), float(r["bbox_y"]), float(r["bbox_width"]), float(r["bbox_height"])
            det_map[(r["file_name"].strip(), bid)] = (bx, by, bx + bw, by + bh)
        except Exception:
            pass
    img_index = {p.name: p for p in (ROOT / "data").rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")}
    rows = []
    for _, r in df_ocr.iterrows():
        if r.get("is_ground_truth_verified") != "True" or r.get("annotation_status") != "completed":
            continue
        fn = r.get("file_name", "").strip()
        try:
            bid = str(int(float(r["box_id"])))
        except Exception:
            bid = r.get("box_id", "").strip()
        txt = normalize_ocr_text(r.get("ground_truth_transcription", ""))
        if not txt or txt.startswith("[") or fn not in img_index or (fn, bid) not in det_map:
            continue
        x1, y1, x2, y2 = det_map[(fn, bid)]
        if x2 <= x1 + 2 or y2 <= y1 + 2:
            continue
        mod = r.get("text_modality", "").strip().lower()
        bt = r.get("box_type", "").strip().upper()
        if category == "printed" and mod == "printed" and bt in ("FORM_SECTION", "TABLE_CELL"):
            rows.append({"file_name": fn, "img_path": img_index[fn], "x1": x1, "y1": y1, "x2": x2, "y2": y2, "text": txt})
        elif category == "handwritten" and mod == "handwritten" and bt == "HANDWRITTEN_ENTRY":
            rows.append({"file_name": fn, "img_path": img_index[fn], "x1": x1, "y1": y1, "x2": x2, "y2": y2, "text": txt})
    return rows


def _parent_document_stem(file_name: str) -> str:
    """Group physical (_p_) and scan (_s_) counterparts under the same parent document stem."""
    return re.sub(r"_[ps]_", "_", Path(str(file_name)).stem.lower())


def _compute_exif_dhash(img_path: Path, hash_size: int = 8) -> int:
    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im).convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.int16)
        diff = arr[:, 1:] > arr[:, :-1]
        bits = 0
        for b in diff.flatten():
            bits = (bits << 1) | int(b)
        return bits


def split_by_document(rows: List[Dict[str, object]], seed: int = 42, dhash_threshold: int = 2) -> Tuple[List[dict], List[dict], List[dict]]:
    """Leakage-free 70/15/15 split using connected components of (_p_/_s_ stem, SHA-256, EXIF dHash <= 2)."""
    import hashlib

    doc_to_path: Dict[str, Path] = {}
    for r in rows:
        fn = str(r["file_name"])
        if fn not in doc_to_path:
            doc_to_path[fn] = Path(r["img_path"])
    docs = sorted(doc_to_path.keys())

    # Union-Find over unique source documents
    parent = {d: d for d in docs}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    # 1. Union by _p_/_s_ parent document stem
    by_stem: Dict[str, str] = {}
    for d in docs:
        st = _parent_document_stem(d)
        if st in by_stem:
            union(d, by_stem[st])
        else:
            by_stem[st] = d

    # 2. Union by exact SHA-256 and compute EXIF dHash
    by_sha: Dict[str, str] = {}
    dhashes: Dict[str, int] = {}
    for d in docs:
        p = doc_to_path[d]
        if p.exists():
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            if sha in by_sha:
                union(d, by_sha[sha])
            else:
                by_sha[sha] = d
            try:
                dhashes[d] = _compute_exif_dhash(p)
            except Exception:
                pass

    # 3. Union by EXIF dHash <= dhash_threshold
    dh_docs = sorted(dhashes.keys())
    for i in range(len(dh_docs)):
        d1 = dh_docs[i]
        h1 = dhashes[d1]
        for j in range(i + 1, len(dh_docs)):
            d2 = dh_docs[j]
            if (h1 ^ dhashes[d2]).bit_count() <= dhash_threshold:
                union(d1, d2)

    # Split connected components 70 / 15 / 15
    comp_ids = sorted({find(d) for d in docs})
    rng = random.Random(seed); rng.shuffle(comp_ids)
    n_tr = max(1, int(0.70 * len(comp_ids)))
    n_va = max(1, int(0.15 * len(comp_ids)))
    tr_c, va_c, te_c = set(comp_ids[:n_tr]), set(comp_ids[n_tr : n_tr + n_va]), set(comp_ids[n_tr + n_va :])
    tr_d = {d for d in docs if find(d) in tr_c}
    va_d = {d for d in docs if find(d) in va_c}
    te_d = {d for d in docs if find(d) in te_c}
    return (
        [r for r in rows if r["file_name"] in tr_d],
        [r for r in rows if r["file_name"] in va_d],
        [r for r in rows if r["file_name"] in te_d],
    )


def _ensure_valid_rgb_pil(img: Image.Image, min_side: int = 8) -> Image.Image:
    """Ensure PIL image is explicit 3-channel RGB and at least min_side x min_side to prevent (1, W, 3) channel-format ambiguity."""
    if img is None:
        raise ValueError("Received None image in TrOCR loader")
    rgb = img.convert("RGB").copy()
    w, h = rgb.size
    if w <= 0 or h <= 0:
        raise ValueError(f"Invalid empty image dimensions: ({w}, {h})")
    if w < min_side or h < min_side:
        nw, nh = max(w, min_side), max(h, min_side)
        canvas = Image.new("RGB", (nw, nh), (255, 255, 255))
        canvas.paste(rgb, (0, 0))
        rgb = canvas
    return rgb


def _crop_pil(r: Dict[str, object]) -> Image.Image:
    with Image.open(r["img_path"]) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
        w, h = img.size
        x1 = max(0, min(w - 1, int(r["x1"])))
        y1 = max(0, min(h - 1, int(r["y1"])))
        x2 = max(x1 + 1, min(w, int(r["x2"])))
        y2 = max(y1 + 1, min(h, int(r["y2"])))
        crop = img.crop((x1, y1, x2, y2))
    return _ensure_valid_rgb_pil(crop)


class TrOCRCropDataset(Dataset):
    def __init__(self, rows: List[Dict[str, object]], processor, max_target_len: int = 48):
        self.rows = rows
        self.processor = processor
        self.max_target_len = max_target_len

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int):
        r = self.rows[idx]
        img = _crop_pil(r)
        pv = self.processor(images=img, return_tensors="pt").pixel_values.squeeze(0)
        labels = self.processor.tokenizer(
            str(r["text"]), padding="max_length", max_length=self.max_target_len, truncation=True
        ).input_ids
        labels = [l if l != self.processor.tokenizer.pad_token_id else -100 for l in labels]
        return {"pixel_values": pv, "labels": torch.tensor(labels, dtype=torch.long)}


def run_trocr_training(cfg: Dict[str, object], category: str, smoke_test: bool = False) -> Dict[str, object]:
    """VRAM-safe sequential TrOCR fine-tuning loop with per-epoch Character Accuracy & early stopping."""
    import json, math, time
    from torch.utils.data import DataLoader
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel, get_linear_schedule_with_warmup

    tcfg = cfg["training"]
    seed = int(tcfg.get("seed", 42))
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print(f"[TrOCR {category}] Loading verified OCR crops and building leakage-free splits...", flush=True)
    rows = load_verified_ocr_crops(category, ROOT / cfg["dataset"]["ocr_csv"], ROOT / cfg["dataset"]["det_csv"])
    tr_rows, va_rows, te_rows = split_by_document(rows, seed=seed)
    if smoke_test:
        tr_rows = tr_rows[:32]
        va_rows = va_rows[:16]
    print(f"[TrOCR {category}] Splits ready | train={len(tr_rows)} | val={len(va_rows)} | test(untouched)={len(te_rows)}", flush=True)

    model_id = str(cfg["model_id"])
    print(f"[TrOCR {category}] Loading pretrained model {model_id} onto {device}...", flush=True)
    processor = TrOCRProcessor.from_pretrained(model_id, use_fast=False)
    model = VisionEncoderDecoderModel.from_pretrained(model_id).to(device)
    model.config.decoder_start_token_id = processor.tokenizer.cls_token_id
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.vocab_size = model.config.decoder.vocab_size

    if bool(cfg.get("freeze_encoder", True)):
        for p in model.encoder.parameters():
            p.requires_grad = False
    if hasattr(model.decoder, "gradient_checkpointing_enable"):
        model.decoder.gradient_checkpointing_enable()

    bs = int(tcfg.get("batch_size", 1))
    accum = int(tcfg.get("grad_accum_steps", 8))
    max_epochs = 1 if smoke_test else int(tcfg.get("epochs", 20))
    patience = int(tcfg.get("early_stopping_patience", 5))
    max_len = int(tcfg.get("max_target_len", 48))

    tr_loader = DataLoader(TrOCRCropDataset(tr_rows, processor, max_len), batch_size=bs, shuffle=True)
    opt = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=float(tcfg.get("learning_rate", 5e-6)),
        weight_decay=float(tcfg.get("weight_decay", 1e-4)),
    )
    steps_per_epoch = max(1, math.ceil(len(tr_loader) / accum))
    total_steps = max(1, steps_per_epoch * max_epochs)
    sched = get_linear_schedule_with_warmup(
        opt, num_warmup_steps=max(1, int(float(tcfg.get("warmup_ratio", 0.2)) * total_steps)), num_training_steps=total_steps
    )
    use_amp = bool(tcfg.get("mixed_precision", True)) and device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    out_dir = ROOT / (cfg["outputs"]["smoke_checkpoint_dir"] if smoke_test else cfg["outputs"]["checkpoint_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    history = []
    best_acc = -1.0
    best_ckpt_sha256 = ""
    no_improve = 0
    oom_events = 0

    def _checkpoint_sha256(ckpt_dir: Path) -> str:
        import hashlib
        for name in ("model.safetensors", "pytorch_model.bin"):
            cand = ckpt_dir / name
            if cand.is_file():
                h = hashlib.sha256()
                with cand.open("rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
                return h.hexdigest()
        return ""

    va_loader = DataLoader(TrOCRCropDataset(va_rows[:128] if len(va_rows) > 128 and not smoke_test else va_rows, processor, max_len), batch_size=bs, shuffle=False)
    log_interval = min(100, max(1, len(tr_loader) // 4))
    print(f"[TrOCR {category}] Starting training | epochs={max_epochs} | steps/epoch={len(tr_loader)} | log_every={log_interval} steps", flush=True)

    for epoch in range(1, max_epochs + 1):
        t0 = time.perf_counter()
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        model.train()
        opt.zero_grad(set_to_none=True)
        tr_losses = []
        for step, batch in enumerate(tr_loader, 1):
            pv = batch["pixel_values"].to(device)
            lbl = batch["labels"].to(device)
            try:
                with torch.amp.autocast("cuda", enabled=use_amp):
                    loss = model(pixel_values=pv, labels=lbl).loss / accum
                scaler.scale(loss).backward()
                tr_losses.append(float(loss.item() * accum))
                if step % accum == 0 or step == len(tr_loader):
                    scaler.unscale_(opt)
                    torch.nn.utils.clip_grad_norm_(model.parameters(), float(tcfg.get("grad_clip_norm", 1.0)))
                    old_scale = scaler.get_scale() if use_amp else 1.0
                    scaler.step(opt)
                    scaler.update()
                    opt.zero_grad(set_to_none=True)
                    if (not use_amp) or (scaler.get_scale() >= old_scale):
                        sched.step()
            except torch.cuda.OutOfMemoryError:
                oom_events += 1
                opt.zero_grad(set_to_none=True)
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                print(f"[OOM Warning] Epoch {epoch} step {step}/{len(tr_loader)}: skipped batch (oom_events={oom_events})", flush=True)
                continue
            if step % log_interval == 0 or step == len(tr_loader):
                cur_lr = float(opt.param_groups[0]["lr"])
                print(f"  [Epoch {epoch}/{max_epochs} | step {step}/{len(tr_loader)}] running_train_loss={np.mean(tr_losses):.4f} | lr={cur_lr:.2e}", flush=True)

        # Validation: Val Loss + Character Accuracy, CER, WER, Exact Match
        model.eval()
        va_losses = []
        with torch.no_grad():
            for vbatch in va_loader:
                vpv = vbatch["pixel_values"].to(device)
                vlbl = vbatch["labels"].to(device)
                va_losses.append(float(model(pixel_values=vpv, labels=vlbl).loss.item()))

        hyps, refs = [], []
        eval_rows = va_rows[:128] if len(va_rows) > 128 and not smoke_test else va_rows
        with torch.no_grad():
            for r in eval_rows:
                pv = processor(images=_crop_pil(r), return_tensors="pt").pixel_values.to(device)
                ids = model.generate(pv, max_new_tokens=max_len)
                hyps.append(processor.batch_decode(ids, skip_special_tokens=True)[0])
                refs.append(str(r["text"]))
        val_m = compute_ocr_metrics(refs, hyps)
        gpu_snap = get_gpu_memory_snapshot()
        cur_lr = float(opt.param_groups[0]["lr"])
        elapsed = round(time.perf_counter() - t0, 2)

        ep_rec = {
            "epoch": epoch,
            "total_epochs": max_epochs,
            "train_loss": round(float(np.mean(tr_losses)), 4) if tr_losses else None,
            "val_loss": round(float(np.mean(va_losses)), 4) if va_losses else None,
            "learning_rate": cur_lr,
            "val_char_acc_pct": val_m["character_accuracy_pct"],
            "val_cer": val_m["cer"],
            "val_wer": val_m["wer"],
            "val_exact_match_pct": val_m["exact_match_accuracy_pct"],
            "elapsed_s": elapsed,
            "batch_size": bs,
            "oom_events": oom_events,
            "gpu": gpu_snap,
        }
        history.append(ep_rec)
        print(
            f"[Epoch {epoch}/{max_epochs}] train_loss={ep_rec['train_loss']} | val_loss={ep_rec['val_loss']} | "
            f"lr={cur_lr:.2e} | CharAcc={ep_rec['val_char_acc_pct']}% | CER={ep_rec['val_cer']} | "
            f"WER={ep_rec['val_wer']} | Exact={ep_rec['val_exact_match_pct']}% | {elapsed}s | "
            f"VRAM_alloc={gpu_snap.get('pytorch_peak_allocated_mb', 0)}MB / res={gpu_snap.get('pytorch_peak_reserved_mb', 0)}MB",
            flush=True,
        )

        if float(val_m["character_accuracy_pct"]) > best_acc:
            best_acc = float(val_m["character_accuracy_pct"])
            no_improve = 0
            best_dir = out_dir / "best_model"
            model.save_pretrained(str(best_dir))
            processor.save_pretrained(str(best_dir))
            best_ckpt_sha256 = _checkpoint_sha256(best_dir)
            ep_rec["best_checkpoint_sha256"] = best_ckpt_sha256
        else:
            no_improve += 1
            if no_improve >= patience:
                (out_dir / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
                print(f"[EarlyStopping] No val_char_acc improvement for {patience} epochs. Stopping at epoch {epoch}.", flush=True)
                break
        (out_dir / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

    (out_dir / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    return {
        "stage": cfg["stage"],
        "best_val_char_acc_pct": best_acc,
        "best_checkpoint_sha256": best_ckpt_sha256,
        "epochs_completed": len(history),
        "oom_events": oom_events,
        "checkpoint_dir": str(out_dir),
    }
