"""
Pipeline 1 — Stage 4B: EfficientNetV2-S Supporting Document Manipulation Training Script.
Classes: 0=AUTHENTIC, 1=SYNTHETIC_MANIPULATED (strictly excludes government_id and UNVERIFIED).
Full-document classification is the primary training objective.
"""
from __future__ import annotations
import argparse, hashlib, json, random, sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import f1_score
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

def load_verified_supporting_docs(meta_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(meta_csv, dtype=str).fillna("")
    df = df[df["verification_status"].str.strip() == "VERIFIED"]
    df = df[df["authenticity_label"].str.strip().isin(["AUTHENTIC", "SYNTHETIC_MANIPULATED"])]
    is_non_id = ~df["image_path"].str.lower().str.contains("government_id")
    df = df[is_non_id].copy()
    valid_mask = [((Path(p) if Path(p).is_absolute() else ROOT / p).exists()) for p in df["image_path"]]
    return df[valid_mask].reset_index(drop=True)

def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 4B EfficientNetV2-S Supporting Document Manipulation Training")
    ap.add_argument("--config", default=str(ROOT / "experiments/configs/pipeline_1_document_processing/stage4b_efficientnetv2s_documents.yaml"))
    ap.add_argument("--dry-run", action="store_true", help="Verify dataset and model init without training")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    df = load_verified_supporting_docs(ROOT / cfg["dataset"]["metadata_csv"])
    summary = {
        "stage": "STAGE_4B_DOCUMENT_MANIPULATION",
        "config": args.config,
        "verified_supporting_doc_samples_on_disk": len(df),
        "class_counts": df["authenticity_label"].value_counts().to_dict(),
        "dry_run": args.dry_run,
    }
    if args.dry_run:
        model = build_stage4b_document_model(pretrained=False, in_channels=int(cfg["preprocessing"]["in_channels"]))
        summary["model_params"] = sum(p.numel() for p in model.parameters())
        print(json.dumps(summary, indent=2))
        return

    seed = int(cfg["training"]["seed"])
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    df["sha256"] = [hashlib.sha256((Path(p) if Path(p).is_absolute() else ROOT / p).read_bytes()).hexdigest() for p in df["image_path"]]
    groups = sorted(df["sha256"].unique())
    rng = random.Random(seed); rng.shuffle(groups)
    n_tr = int(0.70 * len(groups)); n_va = int(0.15 * len(groups))
    tr_g, va_g = set(groups[:n_tr]), set(groups[n_tr:n_tr + n_va])
    df_tr = df[df["sha256"].isin(tr_g)]; df_va = df[df["sha256"].isin(va_g)]

    mode = cfg["preprocessing"]["mode"]; img_sz = int(cfg["preprocessing"]["image_size"])
    bs = int(cfg["training"]["batch_size"]); accum = int(cfg["training"]["grad_accum_steps"])
    tr_loader = DataLoader(SupportingDocDataset(df_tr, mode, img_sz), batch_size=bs, shuffle=True)
    va_loader = DataLoader(SupportingDocDataset(df_va, mode, img_sz), batch_size=bs, shuffle=False)

    model = build_stage4b_document_model(pretrained=bool(cfg["pretrained"]), dropout=float(cfg["training"]["dropout"]), in_channels=int(cfg["preprocessing"]["in_channels"])).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg["training"]["learning_rate"]), weight_decay=float(cfg["training"]["weight_decay"]))
    crit = nn.CrossEntropyLoss()
    scaler = torch.amp.GradScaler("cuda", enabled=bool(cfg["training"]["mixed_precision"]) and device.type == "cuda")

    best_f1 = -1.0; patience = 0; max_patience = int(cfg["training"]["early_stopping_patience"])
    out_dir = ROOT / cfg["outputs"]["checkpoint_dir"]; out_dir.mkdir(parents=True, exist_ok=True)
    for epoch in range(1, int(cfg["training"]["epochs"]) + 1):
        model.train(); opt.zero_grad(set_to_none=True)
        for step, (x, y) in enumerate(tr_loader, 1):
            x, y = x.to(device), y.to(device)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda" and bool(cfg["training"]["mixed_precision"])):
                loss = crit(model(x), y) / accum
            scaler.scale(loss).backward()
            if step % accum == 0 or step == len(tr_loader):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), float(cfg["training"]["grad_clip_norm"]))
                scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
        model.eval(); preds, gts = [], []
        with torch.no_grad():
            for x, y in va_loader:
                out = model(x.to(device))
                preds.extend(out.argmax(dim=1).cpu().tolist()); gts.extend(y.tolist())
        val_f1 = float(f1_score(gts, preds, average="macro", zero_division=0))
        if val_f1 > best_f1:
            best_f1 = val_f1; patience = 0
            save_stage4_checkpoint(model, str(out_dir / "best_model.pth"), {"epoch": epoch, "val_macro_f1": val_f1})
        else:
            patience += 1
            if patience >= max_patience:
                break
    save_stage4_checkpoint(model, str(out_dir / "last_model.pth"), {"best_val_macro_f1": best_f1})
    print(json.dumps({"status": "COMPLETED", "best_val_macro_f1": best_f1, "checkpoint_dir": str(out_dir)}, indent=2))

if __name__ == "__main__":
    main()
