"""Evaluate Stage 4B Inception V3 signature forgery screener on writer-disjoint SigComp 2011 test split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms


class EvalDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform: transforms.Compose):
        self.paths = df["image_path"].tolist()
        self.labels = df["label"].astype(int).tolist()
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int):
        img = Image.open(self.paths[idx]).convert("RGB")
        return self.transform(img), self.labels[idx]


def compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    fnr = 1.0 - tpr
    eer = float(fpr[int(np.nanargmin(np.abs(fnr - fpr)))])
    return {
        "n_samples": int(len(y_true)),
        "threshold": float(threshold),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "eer": eer,
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": float(tn / max(tn + fp, 1)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


@torch.no_grad()
def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Inception V3 Stage 4B signature screener.")
    parser.add_argument("--manifest", type=Path, default=Path("data/external/sigcomp2011/manifests/sigcomp2011_offline_manifest.csv"))
    parser.add_argument("--checkpoint", type=Path, default=Path("models/pipeline_1/stage_04_authenticity/inceptionv3_sigcomp2011_stage4b/best_inceptionv3_sigcomp2011.pt"))
    parser.add_argument("--output-report", type=Path, default=Path("reports/stage4b_inceptionv3_sigcomp2011_eval.json"))
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"

    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    threshold = float(ckpt["calibrated_threshold"])

    model = models.inception_v3(weights=None, aux_logits=True)
    model.fc = nn.Linear(model.fc.in_features, 1)
    if model.AuxLogits is not None:
        model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, 1)
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device).eval()

    tf = transforms.Compose([
        transforms.Resize((299, 299)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    df = pd.read_csv(args.manifest)
    test_df = df[df["split"] == "test"].reset_index(drop=True)
    loader = DataLoader(EvalDataset(test_df, tf), batch_size=args.batch_size, shuffle=False, num_workers=2)

    all_probs = []
    for x, _ in loader:
        x = x.to(device, non_blocking=True)
        with torch.amp.autocast("cuda", enabled=use_amp):
            logits = model(x)
            if hasattr(logits, "logits"):
                logits = logits.logits
            probs = torch.sigmoid(logits.squeeze(1))
        all_probs.append(probs.cpu().numpy())

    y_true = test_df["label"].to_numpy()
    y_prob = np.concatenate(all_probs)

    report = {
        "checkpoint": str(args.checkpoint),
        "task": "binary_signature_forgery_screening",
        "overall_test": compute_metrics(y_true, y_prob, threshold),
        "by_language": {},
        "local_ofphil_deployment_ready": False,
        "note": "Evaluated on ICDAR SigComp 2011 only. Local OFPHIL signature validation is required before deployment.",
    }
    for lang, sub_idx in test_df.groupby("language").groups.items():
        idx = np.asarray(list(sub_idx))
        if len(np.unique(y_true[idx])) == 2:
            report["by_language"][lang] = compute_metrics(y_true[idx], y_prob[idx], threshold)

    args.output_report.parent.mkdir(parents=True, exist_ok=True)
    args.output_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved evaluation report: {args.output_report}")


if __name__ == "__main__":
    main()
