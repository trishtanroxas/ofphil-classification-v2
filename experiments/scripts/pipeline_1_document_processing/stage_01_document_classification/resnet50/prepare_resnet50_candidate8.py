"""
OFPHIL — Pipeline 1 Stage 1 ResNet-50 Candidate 8 Dataset Preparation & Leakage Audit
Unifies data/raw/supporting document/physical/{authentic,fake}/ (5 categories, 1,176 imgs).
Uses EXACT backend class mapping:
  0: government_id
  1: certificate_of_indigency
  2: electricity_bill
  3: water_bill
  4: medical_certificate

Preserves all raw images, annotations, and Candidate 5/6/7 artifacts untouched.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
RAW_PHYS = ROOT / "data/raw/supporting document/physical"
C7_MANIFEST = ROOT / "experiments/reports/pipeline_1/resnet50_candidate7/group_split_manifest_resnet50_candidate7_seed707.csv"
OUT_DIR = ROOT / "data/processed/classification/resnet50_candidate8"
CROPS_DIR = OUT_DIR / "crops"
CROPS_DIR.mkdir(parents=True, exist_ok=True)

# Exact backend DOCUMENT_CATEGORIES order
BACKEND_CLASSES = [
    "government_id",
    "certificate_of_indigency",
    "electricity_bill",
    "water_bill",
    "medical_certificate",
]
CLASS_TO_IDX = {c: i for i, c in enumerate(BACKEND_CLASSES)}
VALID_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(pil_img: Image.Image) -> int:
    g = pil_img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(g, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    val = 0
    for b in diff.flatten():
        val = (val << 1) | int(b)
    return val


def compute_phash(pil_img: Image.Image) -> int:
    g = np.asarray(pil_img.convert("L").resize((32, 32), Image.Resampling.BILINEAR), dtype=np.float32)
    dct = cv2.dct(g)[:8, :8]
    med = np.median(dct[1:, 1:])
    val = 0
    for b in (dct > med).flatten():
        val = (val << 1) | int(b)
    return val


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def normalize_stem(stem: str) -> str:
    s = stem.lower().strip()
    s = re.sub(r"(_manip|_tamper|_edited|_forged|_synth|_copy|_aug|_fake|_v\d+|_\d+x\d+).*$", "", s)
    return s


def preprocess_document(pil_img: Image.Image) -> Tuple[np.ndarray, bool]:
    rgb = np.array(pil_img.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)
    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    detected = False
    cropped = bgr
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        area_ratio = cv2.contourArea(c) / float(h * w)
        if 0.35 <= area_ratio <= 0.96:
            x, y, bw, bh = cv2.boundingRect(c)
            if bw >= w * 0.45 and bh >= h * 0.45:
                cropped = bgr[y : y + bh, x : x + bw]
                detected = True

    # Aspect-ratio-preserving resize to 320px longest side
    ch, cw = cropped.shape[:2]
    scale = 320.0 / max(ch, cw)
    nw, nh = max(64, int(round(cw * scale))), max(64, int(round(ch * scale)))
    resized = cv2.resize(cropped, (nw, nh), interpolation=cv2.INTER_AREA)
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
    records = []
    corrupted = []

    for auth_dir_name, auth_label in [("authentic", "AUTHENTIC"), ("fake", "SYNTHETIC_MANIPULATED")]:
        base = RAW_PHYS / auth_dir_name
        if not base.exists():
            continue
        for cat in BACKEND_CLASSES:
            cat_dir = base / cat
            if not cat_dir.exists():
                continue
            for p in sorted(cat_dir.rglob("*")):
                if not p.is_file() or p.suffix.lower() not in VALID_EXTS:
                    continue
                try:
                    with Image.open(p) as raw_im:
                        im = ImageOps.exif_transpose(raw_im).convert("RGB")
                        w, h = im.size
                        dh0 = compute_dhash(im)
                        dh90 = compute_dhash(im.rotate(90, expand=True))
                        dh180 = compute_dhash(im.rotate(180, expand=True))
                        dh270 = compute_dhash(im.rotate(270, expand=True))
                        ph0 = compute_phash(im)
                        cropped, det = preprocess_document(im)
                except Exception as e:
                    corrupted.append({"path": str(p), "error": str(e)})
                    continue

                rel_orig = str(p.relative_to(ROOT)).replace("\\", "/")
                idx_num = len(records)
                out_name = f"{idx_num:04d}_{cat}_{p.stem}.jpg"
                out_p = CROPS_DIR / out_name
                cv2.imwrite(str(out_p), cropped, [int(cv2.IMWRITE_JPEG_QUALITY), 90])

                # Determine government_id subtype if applicable
                id_subtype = "N/A"
                capture_type = "SYNTHETIC" if auth_label == "SYNTHETIC_MANIPULATED" else "PHYSICAL_OR_SCAN"
                if cat == "government_id":
                    parent_name = p.parent.name.lower()
                    if parent_name in {"philid", "license", "umid", "passport"}:
                        id_subtype = parent_name
                    elif parent_name == "photocopy":
                        id_subtype = "UNKNOWN"
                        capture_type = "PHOTOCOPY"
                    else:
                        id_subtype = parent_name

                records.append({
                    "file_name": p.name,
                    "original_image_path": rel_orig,
                    "image_path": str(out_p.relative_to(ROOT)).replace("\\", "/"),
                    "document_category": cat,
                    "label": CLASS_TO_IDX[cat],
                    "authenticity_label": auth_label,
                    "id_subtype": id_subtype,
                    "capture_type": capture_type,
                    "orig_width": w,
                    "orig_height": h,
                    "boundary_detected": bool(det),
                    "sha256": sha256_file(p),
                    "dhash64": f"{dh0:016x}",
                    "phash64": f"{ph0:016x}",
                    "_dh0": dh0,
                    "_dh_rots": (dh90, dh180, dh270),
                    "_ph0": ph0,
                    "norm_stem": normalize_stem(p.stem),
                })

    df = pd.DataFrame(records)
    n = len(df)
    uf = UnionFind(n)

    # 1. Exact SHA-256 duplicates across entire dataset
    sha_map: Dict[str, int] = {}
    exact_dup_pairs = 0
    for i, s in enumerate(df["sha256"]):
        if s in sha_map:
            uf.union(i, sha_map[s])
            exact_dup_pairs += 1
        else:
            sha_map[s] = i

    # 2. Within-category grouping (norm_stem, dHash<=4, pHash<=4, rot dHash<=2)
    for cat, sub in df.groupby("document_category"):
        idxs = sub.index.tolist()
        stem_map: Dict[str, int] = {}
        for i in idxs:
            st = df.loc[i, "norm_stem"]
            if st in stem_map:
                uf.union(i, stem_map[st])
            else:
                stem_map[st] = i

        dh0s = df.loc[idxs, "_dh0"].tolist()
        ph0s = df.loc[idxs, "_ph0"].tolist()
        drots = df.loc[idxs, "_dh_rots"].tolist()

        for a in range(len(idxs)):
            i = idxs[a]
            dhi, phi = dh0s[a], ph0s[a]
            for b in range(a + 1, len(idxs)):
                j = idxs[b]
                if hamming(dhi, dh0s[b]) <= 4 or hamming(phi, ph0s[b]) <= 4:
                    uf.union(i, j)
                else:
                    for dr in drots[b]:
                        if hamming(dhi, dr) <= 2:
                            uf.union(i, j)
                            break

    root_to_gid: Dict[int, str] = {}
    gids = []
    for i in range(n):
        r = uf.find(i)
        if r not in root_to_gid:
            root_to_gid[r] = f"c8grp_{len(root_to_gid):04d}"
        gids.append(root_to_gid[r])
    df["group_id"] = gids

    # 3. Stratified Group Split (70% Train / 15% Val / 15% Test) per (document_category, authenticity_label)
    rng = np.random.RandomState(808)
    grp_strata: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for gid, g in df.groupby("group_id"):
        cat = str(g["document_category"].mode().iloc[0])
        auth = str(g["authenticity_label"].mode().iloc[0])
        grp_strata[(cat, auth)].append(gid)

    group_split: Dict[str, str] = {}
    for (cat, auth), glist in sorted(grp_strata.items()):
        gshuf = list(glist)
        rng.shuffle(gshuf)
        ng = len(gshuf)
        n_test = max(1, int(round(ng * 0.15)))
        n_val = max(1, int(round(ng * 0.15)))
        if n_test + n_val >= ng:
            n_test = 1
            n_val = 1 if ng >= 3 else 0
        for gid in gshuf[:n_test]:
            group_split[gid] = "test"
        for gid in gshuf[n_test : n_test + n_val]:
            group_split[gid] = "val"
        for gid in gshuf[n_test + n_val :]:
            group_split[gid] = "train"

    df["split"] = df["group_id"].map(group_split)

    # Drop internal helper columns
    df_out = df.drop(columns=["_dh0", "_dh_rots", "_ph0", "norm_stem"])
    out_csv = OUT_DIR / "manifest_candidate8_locked.csv"
    df_out.to_csv(out_csv, index=False)

    # Audit cross-split overlap & historical C7 exposure
    tr_g = set(df_out[df_out["split"] == "train"]["group_id"])
    va_g = set(df_out[df_out["split"] == "val"]["group_id"])
    te_g = set(df_out[df_out["split"] == "test"]["group_id"])
    tr_sha = set(df_out[df_out["split"] == "train"]["sha256"])
    va_sha = set(df_out[df_out["split"] == "val"]["sha256"])
    te_sha = set(df_out[df_out["split"] == "test"]["sha256"])

    c7_exposure = {}
    if C7_MANIFEST.exists():
        c7 = pd.read_csv(C7_MANIFEST)
        pcol = "image_path" if "image_path" in c7.columns else c7.columns[0]
        scol = "split" if "split" in c7.columns else "partition"
        c7_map = dict(zip(c7[pcol].astype(str).str.replace("\\", "/", regex=False), c7[scol].astype(str)))
        c8_test_orig = df_out[df_out["split"] == "test"]["original_image_path"].astype(str)
        c7_exposure = c8_test_orig.map(lambda x: c7_map.get(x, "new_not_in_c7")).value_counts().to_dict()

    summary = {
        "manifest_sha256": sha256_file(out_csv),
        "backend_class_mapping": CLASS_TO_IDX,
        "total_images": int(len(df_out)),
        "corrupted_files": len(corrupted),
        "exact_sha256_duplicate_pairs": int(exact_dup_pairs),
        "total_unique_groups": int(df_out["group_id"].nunique()),
        "max_group_size": int(df_out.groupby("group_id").size().max()),
        "cross_split_group_overlap": {
            "train_val": len(tr_g & va_g),
            "train_test": len(tr_g & te_g),
            "val_test": len(va_g & te_g),
        },
        "cross_split_sha256_overlap": {
            "train_val": len(tr_sha & va_sha),
            "train_test": len(tr_sha & te_sha),
            "val_test": len(va_sha & te_sha),
        },
        "split_counts": df_out["split"].value_counts().to_dict(),
        "per_category_split": {
            cat: {
                sp: {
                    "imgs": int(((g["split"] == sp)).sum()),
                    "grps": int(g[g["split"] == sp]["group_id"].nunique()),
                    "auth": int(((g["split"] == sp) & (g["authenticity_label"] == "AUTHENTIC")).sum()),
                    "synth": int(((g["split"] == sp) & (g["authenticity_label"] == "SYNTHETIC_MANIPULATED")).sum()),
                }
                for sp in ["train", "val", "test"]
            }
            for cat, g in df_out.groupby("document_category")
        },
        "historical_c7_exposure_of_c8_test": c7_exposure,
    }
    (OUT_DIR / "dataset_audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
