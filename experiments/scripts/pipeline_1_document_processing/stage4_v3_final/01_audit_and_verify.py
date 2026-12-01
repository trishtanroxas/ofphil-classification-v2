"""
Stage 4A & Stage 4B — Step 1: Historical Prediction Verification & Comprehensive Data/Leakage Audit.
Strictly CPU-only (0 GPU VRAM). Preserves all historical datasets and checkpoints.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[4]
V2_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
V3_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v3_final"
V3_DIR.mkdir(parents=True, exist_ok=True)


def dhash(img: Image.Image, hash_size: int = 8) -> int:
    g = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    px = np.asarray(g, dtype=np.int16)
    diff = px[:, 1:] > px[:, :-1]
    val = 0
    for b in diff.flatten():
        val = (val << 1) | int(b)
    return val


def phash(img: Image.Image, hash_size: int = 8) -> int:
    # Lightweight 2D DCT-like frequency hash via numpy
    g = img.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    arr = np.asarray(g, dtype=np.float32)
    # 2D FFT magnitude low-frequency proxy
    fft = np.abs(np.fft.fft2(arr))[:hash_size, :hash_size]
    med = np.median(fft[1:, 1:])
    bits = (fft > med).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return val


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def verify_v2_predictions() -> Dict:
    results = {}
    for st in ["stage4a", "stage4b"]:
        df = pd.read_csv(V2_DIR / f"{st}_test_predictions.csv")
        y = df["y_true"].values
        st_res = {"n_test": int(len(df)), "pos": int(y.sum()), "neg": int((y == 0).sum()), "models": {}}
        for col in ["prob_expB", "prob_expC"]:
            p = df[col].values
            pred = (p >= 0.5).astype(int)
            cm = confusion_matrix(y, pred, labels=[0, 1])
            tn, fp, fn, tp = [int(x) for x in cm.ravel()]
            st_res["models"][col] = {
                "accuracy": round(float(accuracy_score(y, pred)), 4),
                "balanced_accuracy": round(float(balanced_accuracy_score(y, pred)), 4),
                "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
                "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4),
                "roc_auc": round(float(roc_auc_score(y, p)), 4),
                "pr_auc": round(float(average_precision_score(y, p)), 4),
                "mcc": round(float(matthews_corrcoef(y, pred)), 4),
                "brier": round(float(brier_score_loss(y, p)), 4),
                "tp": tp, "tn": tn, "fp": fp, "fn": fn,
            }
        if st == "stage4b":
            fns = df[(df["y_true"] == 1) & (df["prob_expC"] < 0.5)]
            st_res["expC_false_negatives"] = {
                "count": int(len(fns)),
                "prob_min": round(float(fns["prob_expC"].min()), 4) if len(fns) else None,
                "prob_median": round(float(fns["prob_expC"].median()), 4) if len(fns) else None,
                "prob_max": round(float(fns["prob_expC"].max()), 4) if len(fns) else None,
                "grayscale_count": int(fns["is_grayscale"].sum()) if "is_grayscale" in fns.columns else None,
                "filenames": fns["image_filename"].tolist(),
            }
        results[st] = st_res
    return results


def audit_manifest(stage: str, manifest_path: Path) -> Dict:
    df = pd.read_csv(manifest_path)
    path_col = "image_path" if "image_path" in df.columns else "relative_path"
    lbl_col = "authenticity_label" if "authenticity_label" in df.columns else "label"
    df["y"] = (df[lbl_col].astype(str).str.upper() != "AUTHENTIC").astype(int)

    invalid_images = []
    sha_map = defaultdict(list)
    dhashes = []
    phashes = []
    rot_dhashes = []
    splits = df["split_v2"].tolist()
    groups = df["group_id_v2"].tolist() if "group_id_v2" in df.columns else list(range(len(df)))

    for idx, row in df.iterrows():
        fp = ROOT / row[path_col]
        if not fp.exists():
            invalid_images.append(str(row[path_col]))
            dhashes.append(0)
            phashes.append(0)
            rot_dhashes.append([])
            continue
        raw = fp.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        sha_map[sha].append((idx, splits[idx]))
        try:
            with Image.open(fp) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                dhashes.append(dhash(im))
                phashes.append(phash(im))
                # Check 90/180/270 rotations & horizontal flip
                rot_dhashes.append([
                    dhash(im.rotate(90, expand=True)),
                    dhash(im.rotate(180, expand=True)),
                    dhash(im.rotate(270, expand=True)),
                    dhash(ImageOps.mirror(im)),
                ])
        except Exception as e:
            invalid_images.append(f"{row[path_col]} ({e})")
            dhashes.append(0)
            phashes.append(0)
            rot_dhashes.append([])

    # Cross-split checks
    cross_sha = sum(1 for v in sha_map.values() if len({s for _, s in v}) > 1)
    cross_group = 0
    grp_splits = defaultdict(set)
    for g, s in zip(groups, splits):
        grp_splits[g].add(s)
    cross_group = sum(1 for s in grp_splits.values() if len(s) > 1)

    cross_dhash_le4 = 0
    cross_dhash_le10 = 0
    cross_phash_le4 = 0
    cross_rot_le4 = 0
    suspected_dhash_5_10 = []

    n = len(df)
    for i in range(n):
        for j in range(i + 1, n):
            if splits[i] == splits[j]:
                continue
            dh = hamming(dhashes[i], dhashes[j])
            if dh <= 4:
                cross_dhash_le4 += 1
            if dh <= 10:
                cross_dhash_le10 += 1
                if dh > 4:
                    suspected_dhash_5_10.append((int(i), int(j), int(dh)))
            if hamming(phashes[i], phashes[j]) <= 4:
                cross_phash_le4 += 1
            for rh in rot_dhashes[j]:
                if hamming(dhashes[i], rh) <= 4:
                    cross_rot_le4 += 1
                    break

    split_dist = df.groupby(["split_v2", "y"]).size().unstack(fill_value=0).to_dict()
    return {
        "stage": stage,
        "manifest": str(manifest_path.relative_to(ROOT)),
        "total_images": int(n),
        "unique_groups": int(len(grp_splits)),
        "invalid_images": invalid_images,
        "class_counts": {"AUTHENTIC_0": int((df["y"] == 0).sum()), "MANIPULATED_1": int((df["y"] == 1).sum())},
        "split_class_distribution": {str(k): {str(sk): int(sv) for sk, sv in v.items()} for k, v in split_dist.items()},
        "leakage_checks": {
            "cross_split_exact_sha256": int(cross_sha),
            "cross_split_group_id": int(cross_group),
            "cross_split_dhash_le4": int(cross_dhash_le4),
            "cross_split_dhash_le10": int(cross_dhash_le10),
            "cross_split_phash_le4": int(cross_phash_le4),
            "cross_split_rot_flip_dhash_le4": int(cross_rot_le4),
            "unresolved_suspected_dhash_5_to_10_count": int(len(suspected_dhash_5_10)),
        },
    }


def main():
    v2_ver = verify_v2_predictions()
    a4a = audit_manifest("Stage4A", V2_DIR / "stage4a_corrected_manifest_v2.csv")
    a4b = audit_manifest("Stage4B", V2_DIR / "stage4b_corrected_manifest_v2.csv")
    out = {"v2_prediction_verification": v2_ver, "data_audit": {"Stage4A": a4a, "Stage4B": a4b}}
    (V3_DIR / "01_audit_and_verification.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
