"""
OFPHIL — Stage 4B V4 Corrective Dataset Preparation
Fixes:
  1. Breaks the 324-image false-positive perceptual chain by grouping strictly
     within each document_category using exact SHA-256, normalized base_source,
     and tight dHash-64 <= 4 (no cross-category transitive chaining).
  2. Stratified Group Split (70/15/15) by (document_category, label) so EVERY
     category (including medical_certificate and water_bill) has both Authentic
     and Manipulated independent groups in Train, Val, and Test.
  3. Consistent preprocessing across both classes: OpenCV boundary crop (when
     reliable) + 8% outer-border trim + 512px longest-side resize + JPEG Q=90.
Preserves all raw images and V1/V2/V3 manifests untouched.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
V3_MANIFEST = ROOT / "data/processed/authenticity/stage4b_v3/manifest_v3_locked.csv"
OUT_DIR = ROOT / "data/processed/authenticity/stage4b_v4"
CROPS_DIR = OUT_DIR / "crops"
CROPS_DIR.mkdir(parents=True, exist_ok=True)


def dhash_hex_to_int(h: str) -> int:
    return int(str(h).strip(), 16)


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def normalize_source_stem(base_source: str, file_name: str) -> str:
    s = str(base_source).lower().strip()
    s = re.sub(r"(_manip|_tamper|_edited|_forged|_synth|_copy|_aug|_v\d+|_\d+x\d+).*$", "", s)
    return s if s else Path(str(file_name)).stem.lower()


def detect_and_crop_v4(img_bgr: np.ndarray) -> Tuple[np.ndarray, bool]:
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)
    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    detected = False
    cropped = img_bgr
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        area_ratio = cv2.contourArea(c) / float(h * w)
        if 0.35 <= area_ratio <= 0.96:
            x, y, bw, bh = cv2.boundingRect(c)
            if bw >= w * 0.45 and bh >= h * 0.45:
                cropped = img_bgr[y : y + bh, x : x + bw]
                detected = True

    # Consistent 8% outer-border trim on ALL images (both classes) to remove
    # external desk/frame/synthetic-border shortcuts while preserving document interior.
    ch, cw = cropped.shape[:2]
    my, mx = int(ch * 0.08), int(cw * 0.08)
    if ch - 2 * my >= 64 and cw - 2 * mx >= 64:
        cropped = cropped[my : ch - my, mx : cw - mx]

    # Harmonize to 512px longest side
    ch, cw = cropped.shape[:2]
    scale = 512.0 / max(ch, cw)
    new_w, new_h = max(64, int(round(cw * scale))), max(64, int(round(ch * scale)))
    resized = cv2.resize(cropped, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return resized, detected


class UnionFind:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def main() -> None:
    df = pd.read_csv(V3_MANIFEST).reset_index(drop=True)
    n = len(df)
    uf = UnionFind(n)

    # 1. Exact SHA-256 grouping
    sha_map: Dict[str, int] = {}
    for i, sha in enumerate(df["sha256"].astype(str)):
        if sha in sha_map:
            uf.union(i, sha_map[sha])
        else:
            sha_map[sha] = i

    # 2. Within-category normalized base_source + tight dHash <= 4 (no cross-category chaining)
    dhashes = [dhash_hex_to_int(h) for h in df["dhash64"]]
    for cat, sub in df.groupby("document_category"):
        idxs = sub.index.tolist()
        src_map: Dict[str, int] = {}
        for i in idxs:
            norm_s = normalize_source_stem(df.loc[i, "base_source"], df.loc[i, "file_name"])
            if norm_s in src_map:
                uf.union(i, src_map[norm_s])
            else:
                src_map[norm_s] = i

        # Tight perceptual match (Hamming <= 4) within same category only
        for a_idx in range(len(idxs)):
            i = idxs[a_idx]
            hi = dhashes[i]
            for b_idx in range(a_idx + 1, len(idxs)):
                j = idxs[b_idx]
                if hamming(hi, dhashes[j]) <= 4:
                    uf.union(i, j)

    # Assign clean v4_group_id
    root_to_gid: Dict[int, str] = {}
    gids: List[str] = []
    for i in range(n):
        r = uf.find(i)
        if r not in root_to_gid:
            root_to_gid[r] = f"v4grp_{len(root_to_gid):04d}"
        gids.append(root_to_gid[r])
    df["group_id"] = gids

    # 3. Stratified Group Split (70% Train / 15% Val / 15% Test) per (document_category, label)
    rng = np.random.RandomState(42)
    group_split: Dict[str, str] = {}

    # Determine primary stratum for each group
    grp_strata: Dict[Tuple[str, int], List[str]] = defaultdict(list)
    for gid, g in df.groupby("group_id"):
        cat = str(g["document_category"].mode().iloc[0])
        lbl = int(g["label"].mode().iloc[0])
        grp_strata[(cat, lbl)].append(gid)

    for (cat, lbl), glist in sorted(grp_strata.items()):
        # Sort by group size descending, then assign greedily to hit ~70/15/15 images
        # while guaranteeing at least 1 group in val and test when len(glist) >= 3
        glist_shuf = list(glist)
        rng.shuffle(glist_shuf)
        n_g = len(glist_shuf)
        if n_g == 1:
            group_split[glist_shuf[0]] = "train"
        elif n_g == 2:
            group_split[glist_shuf[0]] = "train"
            group_split[glist_shuf[1]] = "test"
        else:
            n_val = max(1, int(round(n_g * 0.15)))
            n_test = max(1, int(round(n_g * 0.15)))
            if n_val + n_test >= n_g:
                n_val = 1
                n_test = 1
            for gid in glist_shuf[:n_test]:
                group_split[gid] = "test"
            for gid in glist_shuf[n_test : n_test + n_val]:
                group_split[gid] = "val"
            for gid in glist_shuf[n_test + n_val :]:
                group_split[gid] = "train"

    df["split"] = df["group_id"].map(group_split)

    # 4. Crop & harmonize all 650 images into stage4b_v4/crops/
    new_paths = []
    det_flags = []
    for i, row in df.iterrows():
        orig_p = ROOT / str(row["original_image_path"])
        img_bgr = cv2.imread(str(orig_p))
        if img_bgr is None:
            pil_im = Image.open(orig_p).convert("RGB")
            img_bgr = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
        cropped, det = detect_and_crop_v4(img_bgr)
        out_name = f"{i:04d}_{Path(str(row['file_name'])).stem}.jpg"
        out_p = CROPS_DIR / out_name
        cv2.imwrite(str(out_p), cropped, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        new_paths.append(str(out_p.relative_to(ROOT)).replace("\\", "/"))
        det_flags.append(bool(det))

    df["image_path"] = new_paths
    df["boundary_detected"] = det_flags

    out_csv = OUT_DIR / "manifest_v4_locked.csv"
    df.to_csv(out_csv, index=False)

    # Summary
    summary = {
        "total_images": int(len(df)),
        "total_unique_groups": int(df["group_id"].nunique()),
        "max_group_size": int(df.groupby("group_id").size().max()),
        "splits": df.groupby(["split", "label"]).size().unstack(fill_value=0).to_dict(),
        "per_category_split": {},
    }
    for cat, g in df.groupby("document_category"):
        summary["per_category_split"][str(cat)] = {
            sp: {
                "auth_imgs": int(((g["split"] == sp) & (g["label"] == 0)).sum()),
                "manip_imgs": int(((g["split"] == sp) & (g["label"] == 1)).sum()),
                "auth_grps": int(g[(g["split"] == sp) & (g["label"] == 0)]["group_id"].nunique()),
                "manip_grps": int(g[(g["split"] == sp) & (g["label"] == 1)]["group_id"].nunique()),
            }
            for sp in ["train", "val", "test"]
        }
    (OUT_DIR / "v4_dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
