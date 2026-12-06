"""
Pipeline 1 — Stage 4B: EfficientNetV2-S Supporting Document Manipulation Training Script.
Classes: 0=AUTHENTIC, 1=SYNTHETIC_MANIPULATED (strictly excludes government_id and UNVERIFIED).
Full-document classification is the primary training objective.
"""
from __future__ import annotations
import argparse, hashlib, json, random, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import f1_score, accuracy_score
import yaml

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT))

from experiments.models.pipeline_1_document_processing.forgery_detection.efficientnetv2s_classifier import (
    build_stage4b_document_model, save_stage4_checkpoint
)
from experiments.models.pipeline_1_document_processing.forgery_detection.forensic_preprocessing import preprocess_forensic_tensor

class SupportingDocDataset(Dataset):
    def __init__(self, df: pd.DataFrame, mode: str = "rgb", image_size: int = 384):
        self.rows = df.reset_index(drop=True)
        self.mode = mode
        self.image_size = image_size

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int):
        r = self.rows.iloc[idx]
        p = Path(r["image_path"]) if Path(r["image_path"]).is_absolute() else ROOT / r["image_path"]
        x, _ = preprocess_forensic_tensor(p, mode=self.mode, image_size=self.image_size)
        y = 0 if r["authenticity_label"].strip() == "AUTHENTIC" else 1
        return x, torch.tensor(y, dtype=torch.long)

def resolve_image_path(p_str: str) -> Path:
    p = Path(p_str) if Path(p_str).is_absolute() else ROOT / p_str
    if p.exists():
        return p
    alt = p_str.replace("supporting_docu/", "physical/").replace("supporting_docu\\", "physical\\")
    p_alt = Path(alt) if Path(alt).is_absolute() else ROOT / alt
    return p_alt

def load_verified_supporting_docs(meta_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(meta_csv, dtype=str).fillna("")
    df = df[df["verification_status"].str.strip() == "VERIFIED"]
    df = df[df["authenticity_label"].str.strip().isin(["AUTHENTIC", "SYNTHETIC_MANIPULATED"])]
    is_non_id = ~df["image_path"].str.lower().str.contains("government_id")
    df = df[is_non_id].copy()
    resolved = [resolve_image_path(p) for p in df["image_path"]]
    valid_mask = [p.exists() for p in resolved]
    df["image_path"] = [str(p) for p in resolved]
    return df[valid_mask].reset_index(drop=True)

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 4B EfficientNetV2-S Supporting Document Manipulation Training")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/stage4b_efficientnetv2s_documents.yaml"))
    ap.add_argument("--dry-run", action="store_true", help="Verify dataset and model init without training")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    manifest_p = ROOT / "data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4b_corrected.csv"
    if manifest_p.exists():
        df = pd.read_csv(manifest_p, dtype=str).fillna("")
        valid_mask = [((Path(p) if Path(p).is_absolute() else ROOT / p).exists()) for p in df["image_path"]]
        df = df[valid_mask].reset_index(drop=True)
        using_manifest = True
    else:
        df = load_verified_supporting_docs(ROOT / cfg["dataset"]["metadata_csv"])
        using_manifest = False

    counts = df["authenticity_label"].value_counts().to_dict()
    required_classes = {"AUTHENTIC", "SYNTHETIC_MANIPULATED"}
    if not required_classes.issubset(set(counts.keys())):
        raise ValueError(
            f"[Stage 4B Guardrail] Dataset must contain both classes {sorted(required_classes)}, "
            f"found only {counts}. Aborting."
        )

    summary = {
        "stage": "STAGE_4B_DOCUMENT_MANIPULATION",
        "config": args.config,
        "using_group_split_manifest": using_manifest,
        "verified_supporting_doc_samples_on_disk": len(df),
        "class_counts": counts,
        "dry_run": args.dry_run,
    }
    if using_manifest:
        summary["split_counts"] = {
            s: df[df["split"] == s]["authenticity_label"].value_counts().to_dict()
            for s in ("train", "val", "test")
        }
    if args.dry_run:
        model = build_stage4b_document_model(pretrained=False, in_channels=int(cfg["preprocessing"]["in_channels"]))
        summary["model_params"] = sum(p.numel() for p in model.parameters())
        print(json.dumps(summary, indent=2))
        return

    seed = int(cfg["training"]["seed"])
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if using_manifest:
        df_tr = df[df["split"] == "train"].reset_index(drop=True)
        df_va = df[df["split"] == "val"].reset_index(drop=True)
    else:
        df["sha256"] = [hashlib.sha256((Path(p) if Path(p).is_absolute() else ROOT / p).read_bytes()).hexdigest() for p in df["image_path"]]
        groups = sorted(df["sha256"].unique())
        rng = random.Random(seed); rng.shuffle(groups)
        n_tr = int(0.70 * len(groups)); n_va = int(0.15 * len(groups))
        tr_g, va_g = set(groups[:n_tr]), set(groups[n_tr:n_tr + n_va])
        df_tr = df[df["sha256"].isin(tr_g)]; df_va = df[df["sha256"].isin(va_g)]

    for split_name, split_df in (("train", df_tr), ("val", df_va)):
        if not required_classes.issubset(set(split_df["authenticity_label"].unique())):
            raise ValueError(
                f"[Stage 4B Guardrail] Split '{split_name}' missing required classes: "
                f"{split_df['authenticity_label'].value_counts().to_dict()}. Aborting."
            )

    mode = cfg["preprocessing"]["mode"]; img_sz = int(cfg["preprocessing"]["image_size"])
    bs = int(cfg["training"]["batch_size"]); accum = int(cfg["training"]["grad_accum_steps"])
    tr_loader = DataLoader(SupportingDocDataset(df_tr, mode, img_sz), batch_size=bs, shuffle=True)
    va_loader = DataLoader(SupportingDocDataset(df_va, mode, img_sz), batch_size=bs, shuffle=False)

    model = build_stage4b_document_model(pretrained=bool(cfg["pretrained"]), dropout=float(cfg["training"]["dropout"]), in_channels=int(cfg["preprocessing"]["in_channels"])).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg["training"]["learning_rate"]), weight_decay=float(cfg["training"]["weight_decay"]))
    crit = nn.CrossEntropyLoss()
    scaler = torch.amp.GradScaler("cuda", enabled=bool(cfg["training"]["mixed_precision"]) and device.type == "cuda")

    best_f1 = -1.0; patience = 0; max_patience = int(cfg["training"]["early_stopping_patience"])
    total_epochs = int(cfg["training"]["epochs"])
    out_dir = ROOT / cfg["outputs"]["checkpoint_dir"]; out_dir.mkdir(parents=True, exist_ok=True)
    hist_path = out_dir / "training_history.json"
    existing_best = out_dir / "best_model.pth"
    if existing_best.exists():
        import shutil
        from datetime import datetime
        bak_ckpt = out_dir / f"best_model_pre_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pth"
        shutil.copy2(existing_best, bak_ckpt)
        print(f"[Stage 4B] Backed up previous best_model.pth -> {bak_ckpt.name}", flush=True)
    history = []
    print(f"[Stage 4B] Device: {device} | Train: {len(df_tr)} | Val: {len(df_va)} | Epochs: {total_epochs} | Classes: {df['authenticity_label'].value_counts().to_dict()}", flush=True)
    for epoch in range(1, total_epochs + 1):
        t0 = time.time()
        model.train(); opt.zero_grad(set_to_none=True)
        tr_loss_sum = 0.0; tr_samples = 0
        for step, (x, y) in enumerate(tr_loader, 1):
            x, y = x.to(device), y.to(device)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda" and bool(cfg["training"]["mixed_precision"])):
                raw_loss = crit(model(x), y)
                loss = raw_loss / accum
            tr_loss_sum += float(raw_loss.item()) * x.size(0)
            tr_samples += x.size(0)
            scaler.scale(loss).backward()
            if step % accum == 0 or step == len(tr_loader):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), float(cfg["training"]["grad_clip_norm"]))
                scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
        train_loss = tr_loss_sum / max(tr_samples, 1)
        model.eval(); preds, gts = [], []
        va_loss_sum = 0.0; va_samples = 0
        with torch.no_grad():
            for x, y in va_loader:
                x_d, y_d = x.to(device), y.to(device)
                out = model(x_d)
                va_loss_sum += float(crit(out, y_d).item()) * x_d.size(0)
                va_samples += x_d.size(0)
                preds.extend(out.argmax(dim=1).cpu().tolist()); gts.extend(y.tolist())
        val_loss = va_loss_sum / max(va_samples, 1)
        val_acc = float(accuracy_score(gts, preds)) if gts else 0.0
        val_f1 = float(f1_score(gts, preds, average="macro", zero_division=0))
        elapsed = time.time() - t0
        is_best = val_f1 > best_f1
        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 6),
            "val_loss": round(val_loss, 6),
            "val_acc": round(val_acc, 6),
            "val_macro_f1": round(val_f1, 6),
            "elapsed_s": round(elapsed, 2),
            "is_best": is_best,
        })
        hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
        marker = " *best*" if is_best else ""
        print(f"Epoch {epoch:02d}/{total_epochs:02d} | train_loss={train_loss:.4f} | val_loss={val_loss:.4f} | val_acc={val_acc:.4f} | val_f1={val_f1:.4f} | {elapsed:.1f}s{marker}", flush=True)
        if is_best:
            best_f1 = val_f1; patience = 0
            save_stage4_checkpoint(model, str(out_dir / "best_model.pth"), {"epoch": epoch, "val_macro_f1": val_f1, "val_loss": val_loss, "val_acc": val_acc})
        else:
            patience += 1
            if patience >= max_patience:
                print(f"[Early Stopping] No improvement for {max_patience} epochs. Stopping at epoch {epoch}.", flush=True)
                break
    save_stage4_checkpoint(model, str(out_dir / "last_model.pth"), {"best_val_macro_f1": best_f1})
    hist_path = out_dir / "training_history.json"
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
    print(json.dumps({"status": "COMPLETED", "best_val_macro_f1": best_f1, "epochs_run": len(history), "history_path": str(hist_path), "checkpoint_dir": str(out_dir)}, indent=2))

if __name__ == "__main__":
    main()
