"""
Stage 4A & Stage 4B — Comprehensive Data Leakage, Modality-Bias Audit & Corrected Group-Aware Splits.
Runs on CPU (0 GPU VRAM used; does not disturb running Mask R-CNN).
Preserves all original datasets and historical manifests untouched.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from PIL import Image, ExifTags, ImageOps
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[4]
M4A = ROOT / "data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4a_id_forgery.csv"
M4B = ROOT / "data/interim/document_processing/ground_truth_annotations/group_split_manifest_stage4b_corrected.csv"

OUT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/stage4_v2_optimization"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def dhash64(im: Image.Image) -> int:
    g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = np.asarray(g, dtype=np.int16)
    diff = px[:, :-1] > px[:, 1:]
    return int(sum(1 << i for i, v in enumerate(diff.flatten()) if v))


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def inspect_image_props(path: Path) -> Dict:
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    im = ImageOps.exif_transpose(Image.open(path))
    rgb = im.convert("RGB")
    arr = np.asarray(rgb.resize((128, 128)), dtype=np.float32)
    chroma = float(np.mean(np.abs(arr[:, :, 0] - arr[:, :, 1]) + np.abs(arr[:, :, 1] - arr[:, :, 2])))
    is_grayscale = chroma < 4.0
    exif = im.getexif()
    model = str(exif.get(272, "")).strip("\x00 ").strip()
    dt = str(exif.get(306, "")).strip("\x00 ").strip()
    return {
        "sha256_actual": sha,
        "dhash": dhash64(rgb),
        "img_w": im.width,
        "img_h": im.height,
        "ext": path.suffix.lower(),
        "chroma": round(chroma, 2),
        "is_grayscale": is_grayscale,
        "has_exif": bool(model or dt),
        "exif_model": model,
        "exif_dt": dt,
    }


class UnionFind:
    def __init__(self, n: int):
        self.p = list(range(n))
    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x
    def union(self, a: int, b: int):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def audit_and_resplit(manifest_path: Path, stage_name: str, out_csv_name: str) -> Dict:
    df = pd.read_csv(manifest_path).copy()
    path_col = "image_path" if "image_path" in df.columns else "relative_path"
    lbl_col = "authenticity_label" if "authenticity_label" in df.columns else "label"

    # Keep only existing image files
    props = []
    valid_mask = []
    for _, r in df.iterrows():
        p = ROOT / str(r[path_col])
        if p.exists():
            props.append(inspect_image_props(p))
            valid_mask.append(True)
        else:
            valid_mask.append(False)
    df = df[valid_mask].reset_index(drop=True)
    pdf = pd.DataFrame(props)
    df = pd.concat([df, pdf], axis=1)

    n = len(df)
    # Historical cross-split leakage audit
    exact_cross = 0
    near_cross = 0
    dhashes = df["dhash"].tolist()
    shas = df["sha256_actual"].tolist()
    splits = df["split"].tolist() if "split" in df.columns else ["unknown"] * n

    uf = UnionFind(n)
    sha_map: Dict[str, int] = {}
    for i, s in enumerate(shas):
        if s in sha_map:
            uf.union(i, sha_map[s])
            if splits[i] != splits[sha_map[s]]:
                exact_cross += 1
        else:
            sha_map[s] = i

    near_pairs_total = 0
    for i in range(n):
        for j in range(i + 1, n):
            if hamming(dhashes[i], dhashes[j]) <= 10:
                uf.union(i, j)
                near_pairs_total += 1
                if splits[i] != splits[j]:
                    near_cross += 1

    # Also group same physical card front/back or same-session captures (EXIF model + same minute/hour for Stage 4A)
    session_cross = 0
    if stage_name == "Stage4A":
        # Known same-card pairs from our earlier visual audit:
        # lic_p_001 & lic_p_002, phil_p_001 & phil_p_002, phil_p_003 & phil_p_004, pass_p_001 & pass_p_002
        fn_to_idx = {str(fn): i for i, fn in enumerate(df["image_filename"])}
        for a, b in [
            ("lic_p_001.jpg", "lic_p_002.jpg"),
            ("phil_p_001.jpg", "phil_p_002.jpg"),
            ("phil_p_003.jpg", "phil_p_004.jpg"),
            ("pass_p_001.jpg", "pass_p_002.jpg"),
        ]:
            if a in fn_to_idx and b in fn_to_idx:
                ia, ib = fn_to_idx[a], fn_to_idx[b]
                uf.union(ia, ib)
                if splits[ia] != splits[ib]:
                    session_cross += 1

    # Assign corrected group_id
    comp_ids = [uf.find(i) for i in range(n)]
    uniq_comps = {c: f"{stage_name.upper()}_V2_GRP_{k+1:04d}" for k, c in enumerate(sorted(set(comp_ids)))}
    df["group_id_v2"] = [uniq_comps[c] for c in comp_ids]

    # Modality & shortcut correlation audit per class
    modality_stats = {}
    for cls, grp in df.groupby(lbl_col):
        modality_stats[str(cls)] = {
            "count": int(len(grp)),
            "grayscale_pct": round(float(grp["is_grayscale"].mean() * 100), 2),
            "png_pct": round(float((grp["ext"] == ".png").mean() * 100), 2),
            "jpg_jpeg_pct": round(float(grp["ext"].isin([".jpg", ".jpeg"]).mean() * 100), 2),
            "has_exif_pct": round(float(grp["has_exif"].mean() * 100), 2),
            "median_width": int(grp["img_w"].median()),
            "median_height": int(grp["img_h"].median()),
        }

    # Build corrected group-aware 70/15/15 split using StratifiedGroupKFold (6 folds -> 4 train, 1 val, 1 test)
    y = (df[lbl_col].astype(str).str.upper() != "AUTHENTIC").astype(int).values
    groups = df["group_id_v2"].values
    sgkf = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=42)
    folds = list(sgkf.split(np.zeros(n), y, groups))
    # Fold 0 -> test (~16.7%), Fold 1 -> val (~16.7%), Folds 2..5 -> train (~66.7%)
    new_split = np.array(["train"] * n, dtype=object)
    new_split[folds[0][1]] = "test"
    new_split[folds[1][1]] = "val"
    df["split_v2"] = new_split

    # Verify zero cross-split leakage in v2
    v2_grp_splits = df.groupby("group_id_v2")["split_v2"].nunique()
    v2_group_leak = int((v2_grp_splits > 1).sum())
    v2_sha_splits = df.groupby("sha256_actual")["split_v2"].nunique()
    v2_sha_leak = int((v2_sha_splits > 1).sum())

    out_csv = OUT_DIR / out_csv_name
    df.to_csv(out_csv, index=False)

    split_dist = pd.crosstab(df["split_v2"], df[lbl_col]).to_dict()
    return {
        "stage": stage_name,
        "original_manifest": str(manifest_path.relative_to(ROOT)),
        "corrected_manifest": str(out_csv.relative_to(ROOT)),
        "total_images": n,
        "unique_groups_v2": int(df["group_id_v2"].nunique()),
        "historical_leakage": {
            "cross_split_exact_sha256": exact_cross,
            "cross_split_near_dhash_le10": near_cross,
            "cross_split_same_card_session": session_cross,
            "total_near_dup_pairs_dhash_le10": near_pairs_total,
        },
        "v2_leakage_verification": {
            "cross_split_group_leakage": v2_group_leak,
            "cross_split_sha256_leakage": v2_sha_leak,
            "verified_zero_leakage": (v2_group_leak == 0 and v2_sha_leak == 0),
        },
        "modality_and_shortcut_audit": modality_stats,
        "v2_split_class_distribution": split_dist,
    }


def main():
    r4a = audit_and_resplit(M4A, "Stage4A", "stage4a_corrected_manifest_v2.csv")
    r4b = audit_and_resplit(M4B, "Stage4B", "stage4b_corrected_manifest_v2.csv")
    summary = {"Stage4A": r4a, "Stage4B": r4b}
    (OUT_DIR / "stage4_leakage_and_modality_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
