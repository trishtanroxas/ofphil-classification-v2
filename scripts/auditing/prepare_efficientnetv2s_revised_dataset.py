"""Revised EfficientNetV2-S Dataset Preparation & Fresh Shortcut Re-Audit.

Strictly isolated under experiments/efficientnetv2s_revised_dataset/:
- Uses updated authentic & synthetic documents (including newly added electricity_bill,
  water_bill, and certificate_of_indigency samples; 100 auth / 100 synth GovID; 100/100 MedCert).
- Applies EXIF orientation normalization, RGB conversion, and consistent JPEG-92 encoding
  identically to BOTH classes (no selective degradation; original files untouched).
- Enforces template-cluster group-aware 70/15/15 splits with zero cross-split leakage.
- Recomputes raw-file metadata vs. processed-image 5-fold grouped CV shortcut diagnostics
  strictly on development data (zero cached features).
- Does NOT initiate training or modify production checkpoints / SOP 1.
"""
from __future__ import annotations

import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "data/raw/supporting document/physical"
OUT_DIR = ROOT / "experiments/efficientnetv2s_revised_dataset"
PROC_DIR = OUT_DIR / "processed_images"
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

NAVY = "#1B365D"
TEAL = "#2E86AB"
CORAL = "#C85A53"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dhash64(gray: np.ndarray) -> int:
    r = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    v = 0
    for b in (r[:, 1:] > r[:, :-1]).flatten():
        v = (v << 1) | int(bool(b))
    return v


def collect_category_files(dom_dir: Path, cat: str) -> List[Path]:
    cat_dir = dom_dir / cat
    if not cat_dir.exists():
        return []
    if cat == "government_id":
        # Balanced 100-image selection across the 4 official ID subtypes (exclude photocopy)
        selected: List[Path] = []
        for sub in ("license", "passport", "philid", "umid"):
            sub_dir = cat_dir / sub
            if sub_dir.exists():
                imgs = sorted([p for p in sub_dir.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS])
                selected.extend(imgs[:25])
        # If any subtype has <25 (e.g., raw fake/umid=20), top up deterministically from remaining subtypes to hit 100
        if len(selected) < 100:
            used = set(selected)
            for sub in ("license", "passport", "philid", "umid"):
                sub_dir = cat_dir / sub
                if sub_dir.exists():
                    for p in sorted([x for x in sub_dir.iterdir() if x.is_file() and x.suffix.lower() in IMG_EXTS]):
                        if p not in used and len(selected) < 100:
                            selected.append(p)
                            used.add(p)
        return selected[:100]
    return sorted([p for p in cat_dir.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS])[:100]


def main() -> None:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    cats = ["government_id", "certificate_of_indigency", "medical_certificate", "electricity_bill", "water_bill"]

    rows: List[Dict[str, Any]] = []
    for dom_folder, label, dom_name in [("authentic", 0, "authentic"), ("fake", 1, "synthetic")]:
        dom_dir = DATA_ROOT / dom_folder
        for cat in cats:
            for p in collect_category_files(dom_dir, cat):
                raw_b = p.read_bytes()
                raw_sha = sha256_bytes(raw_b)
                raw_img = cv2.imread(str(p))
                if raw_img is None:
                    continue
                rh, rw = raw_img.shape[:2]
                rgray = cv2.cvtColor(raw_img, cv2.COLOR_BGR2GRAY)
                dh = dhash64(rgray)

                # Consistent class-agnostic preprocessing: EXIF transpose -> RGB -> JPEG quality 92
                pil = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_b))).convert("RGB")
                sid = f"{dom_name[:4].upper()}_{cat[:4].upper()}_{len(rows)+1:04d}"
                proc_path = PROC_DIR / f"{sid}.jpg"
                pil.save(proc_path, format="JPEG", quality=92, optimize=True)

                proc_img = cv2.imread(str(proc_path))
                ph, pw = proc_img.shape[:2]
                pgray = cv2.cvtColor(proc_img, cv2.COLOR_BGR2GRAY)

                rows.append({
                    "sample_id": sid,
                    "domain": dom_name,
                    "label": label,
                    "category": cat,
                    "is_newly_added": "_new_" in p.name,
                    "orig_rel_path": p.relative_to(ROOT).as_posix(),
                    "proc_rel_path": proc_path.relative_to(ROOT).as_posix(),
                    "raw_sha256": raw_sha,
                    "dhash_int": dh,
                    # Raw-file metadata features
                    "raw_file_kb": round(len(raw_b) / 1024.0, 2),
                    "raw_w": rw, "raw_h": rh,
                    "raw_aspect": round(rw / max(1, rh), 3),
                    "raw_bright": round(float(np.mean(rgray)), 2),
                    "raw_blur": round(float(cv2.Laplacian(rgray, cv2.CV_64F).var()), 2),
                    # Processed-image features (recomputed from fresh JPEG-92 processed_images/)
                    "proc_file_kb": round(proc_path.stat().st_size / 1024.0, 2),
                    "proc_w": pw, "proc_h": ph,
                    "proc_aspect": round(pw / max(1, ph), 3),
                    "proc_bright": round(float(np.mean(pgray)), 2),
                    "proc_blur": round(float(cv2.Laplacian(pgray, cv2.CV_64F).var()), 2),
                })

    df = pd.DataFrame(rows)
    df["is_exact_dup"] = df.duplicated(subset=["raw_sha256"], keep="first")

    # Group template clusters per (domain, category) via dHash Hamming <= 10
    df["template_cluster_id"] = ""
    for (dom, cat), grp in df.groupby(["domain", "category"]):
        idxs = grp.index.tolist()
        hashes = grp["dhash_int"].tolist()
        parent = list(range(len(idxs)))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(len(idxs)):
            for j in range(i + 1, len(idxs)):
                if (hashes[i] ^ hashes[j]).bit_count() <= 10:
                    ri, rj = find(i), find(j)
                    if ri != rj:
                        parent[rj] = ri

        comps = defaultdict(list)
        for i in range(len(idxs)):
            comps[find(i)].append(idxs[i])
        for c_i, (_, members) in enumerate(sorted(comps.items(), key=lambda kv: -len(kv[1])), 1):
            cid = f"{dom[:4].upper()}_{cat[:4].upper()}_G{c_i:03d}"
            for r_i in members:
                df.at[r_i, "template_cluster_id"] = cid

    # Exclude exact duplicates (e.g., 3 in fake/certificate_of_indigency) from eligible pool
    excl_exact = df[df["is_exact_dup"]].copy()
    elig_df = df[~df["is_exact_dup"]].copy().reset_index(drop=True)

    # Group-aware 70/15/15 split stratified by (category + label)
    elig_df["strat_key"] = elig_df["category"] + "_" + elig_df["label"].astype(str)
    sgkf_test = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    dev_idx, test_idx = next(sgkf_test.split(elig_df, elig_df["strat_key"], elig_df["template_cluster_id"]))
    elig_df["split"] = "train"
    elig_df.loc[test_idx, "split"] = "test"

    dev_sub = elig_df.iloc[dev_idx].copy().reset_index(drop=True)
    sgkf_val = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=42)
    _, val_rel_idx = next(sgkf_val.split(dev_sub, dev_sub["strat_key"], dev_sub["template_cluster_id"]))
    val_orig_idx = dev_idx[val_rel_idx]
    elig_df.loc[val_orig_idx, "split"] = "val"

    # Leakage verification
    tr_g = set(elig_df[elig_df["split"] == "train"]["template_cluster_id"])
    va_g = set(elig_df[elig_df["split"] == "val"]["template_cluster_id"])
    te_g = set(elig_df[elig_df["split"] == "test"]["template_cluster_id"])
    group_overlap = len(tr_g & va_g) + len(tr_g & te_g) + len(va_g & te_g)

    tr_s = set(elig_df[elig_df["split"] == "train"]["raw_sha256"])
    va_s = set(elig_df[elig_df["split"] == "val"]["raw_sha256"])
    te_s = set(elig_df[elig_df["split"] == "test"]["raw_sha256"])
    sha_overlap = len(tr_s & va_s) + len(tr_s & te_s) + len(va_s & te_s)

    # Save manifest
    elig_df.drop(columns=["dhash_int", "strat_key"]).to_csv(OUT_DIR / "revised_dataset_manifest.csv", index=False)

    # Fresh 5-fold grouped CV shortcut diagnostics on DEV ONLY (train + val)
    dev_only = elig_df[elig_df["split"].isin(["train", "val"])].reset_index(drop=True)
    y_dev = dev_only["label"].values
    g_dev = dev_only["template_cluster_id"].values

    def eval_shortcut(feat_cols: List[str]) -> Dict[str, Any]:
        sgkf5 = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        aucs = []
        for tr_i, va_i in sgkf5.split(dev_only, y_dev, g_dev):
            clf = RandomForestClassifier(n_estimators=150, max_depth=6, random_state=42)
            clf.fit(dev_only.iloc[tr_i][feat_cols], y_dev[tr_i])
            probs = clf.predict_proba(dev_only.iloc[va_i][feat_cols])[:, 1]
            aucs.append(round(float(roc_auc_score(y_dev[va_i], probs)), 4))
        return {"fold_aucs": aucs, "mean_auc": round(float(np.mean(aucs)), 4), "std_auc": round(float(np.std(aucs)), 4)}

    raw_sc = eval_shortcut(["raw_file_kb", "raw_w", "raw_h", "raw_aspect", "raw_bright", "raw_blur"])
    proc_sc = eval_shortcut(["proc_file_kb", "proc_w", "proc_h", "proc_aspect", "proc_bright", "proc_blur"])
    sc_out = {
        "dev_samples": int(len(dev_only)),
        "dev_groups": int(dev_only["template_cluster_id"].nunique()),
        "newly_added_in_manifest": int(elig_df["is_newly_added"].sum()),
        "exact_dups_excluded": int(len(excl_exact)),
        "cross_split_group_overlap": group_overlap,
        "cross_split_sha256_overlap": sha_overlap,
        "raw_metadata_shortcut_cv": raw_sc,
        "processed_image_shortcut_cv": proc_sc,
    }
    (OUT_DIR / "SHORTCUT_REAUDIT_RESULTS.json").write_text(json.dumps(sc_out, indent=2), encoding="utf-8")

    # Distribution Figure (300 DPI)
    fig, ax = plt.subplots(figsize=(9.0, 4.6), dpi=300)
    x = np.arange(len(cats))
    w = 0.25
    tr_c = [len(elig_df[(elig_df["category"] == c) & (elig_df["split"] == "train")]) for c in cats]
    va_c = [len(elig_df[(elig_df["category"] == c) & (elig_df["split"] == "val")]) for c in cats]
    te_c = [len(elig_df[(elig_df["category"] == c) & (elig_df["split"] == "test")]) for c in cats]
    ax.bar(x - w, tr_c, width=w, color=NAVY, label=f"Train (n={sum(tr_c)})")
    ax.bar(x, va_c, width=w, color=TEAL, label=f"Validation (n={sum(va_c)})")
    ax.bar(x + w, te_c, width=w, color=CORAL, label=f"Test (n={sum(te_c)})")
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace("_", " ").title() for c in cats], rotation=15, ha="right")
    ax.set_ylabel("Images (n)")
    ax.set_title("Revised EfficientNetV2-S Authentic-vs-Synthetic Dataset Distribution", fontsize=11, fontweight="bold", color=NAVY)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "dataset_distribution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Readiness & Leakage Report
    (OUT_DIR / "TRAINING_READINESS_REPORT.md").write_text(
        f"# Revised EfficientNetV2-S Dataset Preparation & Readiness Report\n\n"
        f"**Experiment Scope:** Authentic-versus-Synthetic Document Classification (NOT independently validated real-world forgery detection).\n"
        f"**Training Status:** **STOPPED — Dataset prepared and verified; zero training initiated.**\n\n"
        f"## 1. Final Dataset Counts & Integrity\n"
        f"- **Total Eligible Images:** `{len(elig_df)}` (`{int((elig_df['label']==0).sum())}` Authentic, `{int((elig_df['label']==1).sum())}` Synthetic)\n"
        f"- **Newly Added Diverse Synthetic Images Included:** `{int(elig_df['is_newly_added'].sum())}`\n"
        f"- **Exact SHA-256 Duplicates Excluded:** `{len(excl_exact)}` (`certificate_of_indigency`: `{int((excl_exact['category']=='certificate_of_indigency').sum())}`)\n"
        f"- **Group-Aware Split:** Train `{sum(tr_c)}` | Val `{sum(va_c)}` | Test `{sum(te_c)}`\n"
        f"- **Cross-Split Template Group Overlap:** `{group_overlap}` | **Cross-Split SHA-256 Overlap:** `{sha_overlap}`\n\n"
        f"## 2. Fresh Shortcut Re-Audit (Dev Only, n = {len(dev_only)}, Recomputed from Scratch)\n"
        f"- **Raw-File Metadata 5-Fold Grouped CV AUC:** `{raw_sc['mean_auc']:.4f} ± {raw_sc['std_auc']:.4f}` (folds: `{raw_sc['fold_aucs']}`)\n"
        f"- **Processed-Image (EXIF + RGB + JPEG-92) 5-Fold Grouped CV AUC:** `{proc_sc['mean_auc']:.4f} ± {proc_sc['std_auc']:.4f}` (folds: `{proc_sc['fold_aucs']}`)\n\n"
        f"## 3. Readiness Recommendation\n"
        f"- Zero cross-split leakage verified. Because acquisition-level differences between camera-captured authentic scans and synthetic specimens still produce elevated metadata/image-statistics AUC (`{proc_sc['mean_auc']:.4f}`), future training should apply equivalent training-only brightness, contrast, blur, noise, and perspective augmentations and report results strictly as authentic-versus-synthetic screening.\n",
        encoding="utf-8",
    )
    print(f"READY: total={len(elig_df)} | new_added={int(elig_df['is_newly_added'].sum())} | exact_excl={len(excl_exact)} | overlap={group_overlap}/{sha_overlap} | raw_auc={raw_sc['mean_auc']} | proc_auc={proc_sc['mean_auc']}")


if __name__ == "__main__":
    main()
