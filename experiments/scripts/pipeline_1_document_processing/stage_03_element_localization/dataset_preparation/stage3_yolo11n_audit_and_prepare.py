"""
Stage 3 — YOLO11n Mandatory Pre-Training Data Leakage Audit & Dataset Preparation.

Checks:
1. Exact image duplicates (SHA-256)
2. Near-duplicate images (64-bit dHash & 64-bit DCT pHash)
3. Cross-split leakage against existing Mask R-CNN manifest
4. Shared original/parent documents, _p_/_s_ physical-scan counterparts, augmentation lineage
5. Missing, corrupted, or unreadable images
6. Invalid, duplicated, or out-of-bounds bounding boxes
7. Class mapping verification: 0=SIGNATURE, 1=SEAL_OR_STAMP (SEAL+STAMP), 2=LOGO

Outputs (all inside experiments/runs/stage3_yolo11n/ without modifying original data):
- audit/leakage_audit_summary.json
- audit/leakage_audit_report.md
- audit/near_duplicate_candidates.csv
- audit/bbox_validation_issues.csv
- manifests/yolo11n_group_split_manifest.csv
- dataset/images/{train,val,test}/...
- dataset/labels/{train,val,test}/...
- dataset/dataset.yaml
- audit/sample_bbox_verification.png
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[4]
GT_CSV = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "text_detection_annotations.csv"
EXISTING_MANIFEST = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "group_split_manifest_maskrcnn_corrected.csv"

EXP_DIR = PROJECT_ROOT / "experiments" / "runs" / "stage3_yolo11n"
AUDIT_DIR = EXP_DIR / "audit"
MANIFEST_DIR = EXP_DIR / "manifests"
DATASET_DIR = EXP_DIR / "dataset"

for d in [AUDIT_DIR, MANIFEST_DIR, DATASET_DIR]:
    d.mkdir(parents=True, exist_ok=True)

CLASS_MAP = {
    "SIGNATURE": 0,
    "SEAL": 1,
    "STAMP": 1,
    "SEAL_OR_STAMP": 1,
    "STAMP_OR_SEAL": 1,
    "LOGO": 2,
}
CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}

SEED = 42
DHASH_CONFIRMED_THRESH = 2      # Hamming <= 2 -> confirmed near-duplicate (merged into same group)
PHASH_CONFIRMED_THRESH = 4      # Hamming <= 4 -> confirmed near-duplicate (merged into same group)
DHASH_CANDIDATE_THRESH = 6      # Hamming <= 6 -> logged as near-duplicate candidate
PHASH_CANDIDATE_THRESH = 8      # Hamming <= 8 -> logged as near-duplicate candidate


# ---------------------------------------------------------------------------
# Hashing & Grouping Helpers
# ---------------------------------------------------------------------------
def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(gray: np.ndarray, hash_size: int = 8) -> int:
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def compute_phash(gray: np.ndarray, hash_size: int = 8, highfreq_factor: int = 4) -> int:
    img_size = hash_size * highfreq_factor
    resized = cv2.resize(gray, (img_size, img_size), interpolation=cv2.INTER_AREA).astype(np.float32)
    dct = cv2.dct(resized)
    dct_low = dct[:hash_size, :hash_size]
    med = np.median(dct_low[1:, :]) if dct_low.shape[0] > 1 else np.median(dct_low)
    diff = dct_low > med
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming_dist(h1: int, h2: int) -> int:
    return (h1 ^ h2).bit_count()


def extract_base_doc_identity(file_name: str, doc_cat: str) -> str:
    """
    Normalize filename to detect physical/scan counterparts (_p_ vs _s_),
    fake/authentic variants if same stem, and augmentation/crop suffixes.
    Example: med_p_005.jpg and med_s_005.jpg -> med_005
    """
    stem = Path(file_name).stem.lower()
    # Remove common augmentation / copy / page / crop suffixes
    stem = re.sub(r"(_aug\d*|_rot\d*|_crop\d*|_copy\d*|_flip\w*|_blur\w*|_v\d+|\(\d+\))$", "", stem)
    # Unify physical (_p_) and scanned (_s_) counterparts
    stem_unified = re.sub(r"_(p|s)_", "_", stem)
    return f"{str(doc_cat).lower()}::{stem_unified}"


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def build_raw_image_index() -> Dict[str, Path]:
    idx: Dict[str, Path] = {}
    raw_dir = PROJECT_ROOT / "data" / "raw"
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"):
        for f in raw_dir.rglob(ext):
            idx[f.name.lower()] = f
    return idx


RAW_IMAGE_INDEX: Dict[str, Path] = {}


def resolve_image_path(rel_path: str) -> Path:
    p = PROJECT_ROOT / rel_path
    if p.exists():
        return p
    norm = rel_path.replace("\\", "/")
    p2 = PROJECT_ROOT / norm
    if p2.exists():
        return p2
    if "supporting_docu/" in norm:
        p3 = PROJECT_ROOT / norm.replace("supporting_docu/", "physical/")
        if p3.exists():
            return p3
    fn = Path(norm).name.lower()
    if fn in RAW_IMAGE_INDEX:
        return RAW_IMAGE_INDEX[fn]
    return p2


# ---------------------------------------------------------------------------
# Main Audit & Preparation
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("STAGE 3 YOLO11n — MANDATORY DATA LEAKAGE AUDIT & DATASET PREPARATION")
    print("=" * 72)

    global RAW_IMAGE_INDEX
    RAW_IMAGE_INDEX = build_raw_image_index()
    print(f"[INFO] Indexed {len(RAW_IMAGE_INDEX):,} raw images under data/raw/")

    if not GT_CSV.exists():
        raise FileNotFoundError(f"Ground truth CSV not found: {GT_CSV}")

    df = pd.read_csv(GT_CSV, low_memory=False)
    print(f"[INFO] Loaded {len(df):,} total annotation rows from {GT_CSV.name}")

    # Filter target classes
    df["mapped_class"] = df["box_type"].map(CLASS_MAP)
    target_df = df[df["mapped_class"].notna()].copy()
    target_df["mapped_class"] = target_df["mapped_class"].astype(int)
    print(f"[INFO] Target-class rows (SIGNATURE, SEAL/STAMP, LOGO): {len(target_df):,}")
    print(target_df["box_type"].value_counts().to_string())

    # Group by relative_path
    unique_paths = sorted(target_df["relative_path"].dropna().unique().tolist())
    print(f"[INFO] Unique annotated images: {len(unique_paths)}")

    # 1. Image Integrity, EXIF-aware Dimensions, SHA-256, dHash, pHash
    records: List[Dict[str, Any]] = []
    missing_images: List[str] = []
    corrupted_images: List[str] = []
    bbox_issues: List[Dict[str, Any]] = []

    for rel_path in unique_paths:
        abs_path = resolve_image_path(rel_path)
        if not abs_path.exists():
            missing_images.append(rel_path)
            continue

        try:
            with Image.open(abs_path) as raw_img:
                pil_img = ImageOps.exif_transpose(raw_img).convert("RGB")
                w, h = pil_img.size
                gray = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2GRAY)
        except Exception as exc:
            corrupted_images.append(f"{rel_path} ({exc})")
            continue

        sha256 = compute_sha256(abs_path)
        dhash = compute_dhash(gray)
        phash = compute_phash(gray)

        img_rows = target_df[target_df["relative_path"] == rel_path]
        file_name = str(img_rows["file_name"].iloc[0])
        doc_cat = str(img_rows["document_category"].iloc[0])
        base_id = extract_base_doc_identity(file_name, doc_cat)

        # Validate bounding boxes
        valid_boxes: List[Dict[str, Any]] = []
        seen_boxes = set()
        for _, r in img_rows.iterrows():
            cls_id = int(r["mapped_class"])
            bx = float(r["bbox_x"])
            by = float(r["bbox_y"])
            bw = float(r["bbox_width"])
            bh = float(r["bbox_height"])

            if bw <= 0 or bh <= 0 or np.isnan(bx) or np.isnan(by) or np.isnan(bw) or np.isnan(bh):
                bbox_issues.append({"relative_path": rel_path, "issue": "non_positive_or_nan", "cls": CLASS_NAMES[cls_id], "box": f"{bx},{by},{bw},{bh}"})
                continue

            x1, y1 = bx, by
            x2, y2 = bx + bw, by + bh

            # Check out-of-bounds
            oob = (x1 < -1.0) or (y1 < -1.0) or (x2 > w + 1.0) or (y2 > h + 1.0)
            if oob:
                bbox_issues.append({"relative_path": rel_path, "issue": "out_of_bounds_clipped", "cls": CLASS_NAMES[cls_id], "box": f"{x1:.1f},{y1:.1f},{x2:.1f},{y2:.1f} vs {w}x{h}"})
            x1 = max(0.0, min(float(w), x1))
            y1 = max(0.0, min(float(h), y1))
            x2 = max(0.0, min(float(w), x2))
            y2 = max(0.0, min(float(h), y2))

            if (x2 - x1) < 2.0 or (y2 - y1) < 2.0:
                bbox_issues.append({"relative_path": rel_path, "issue": "degenerate_after_clip", "cls": CLASS_NAMES[cls_id], "box": f"{x1:.1f},{y1:.1f},{x2:.1f},{y2:.1f}"})
                continue

            # Deduplicate identical boxes on same image & class
            box_key = (cls_id, round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1))
            if box_key in seen_boxes:
                bbox_issues.append({"relative_path": rel_path, "issue": "duplicate_box_removed", "cls": CLASS_NAMES[cls_id], "box": str(box_key)})
                continue
            seen_boxes.add(box_key)

            valid_boxes.append({
                "class_id": cls_id,
                "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                "cx": ((x1 + x2) / 2.0) / w,
                "cy": ((y1 + y2) / 2.0) / h,
                "nw": (x2 - x1) / w,
                "nh": (y2 - y1) / h,
            })

        if not valid_boxes:
            bbox_issues.append({"relative_path": rel_path, "issue": "no_valid_boxes_image_excluded", "cls": "ALL", "box": ""})
            continue

        records.append({
            "idx": len(records),
            "relative_path": rel_path,
            "abs_path": str(abs_path),
            "file_name": file_name,
            "document_category": doc_cat,
            "base_doc_id": base_id,
            "width": w,
            "height": h,
            "sha256": sha256,
            "dhash": dhash,
            "phash": phash,
            "boxes": valid_boxes,
            "n_sig": sum(1 for b in valid_boxes if b["class_id"] == 0),
            "n_seal": sum(1 for b in valid_boxes if b["class_id"] == 1),
            "n_logo": sum(1 for b in valid_boxes if b["class_id"] == 2),
        })

    n = len(records)
    print(f"[INFO] Valid images with >=1 valid box: {n}")
    print(f"[INFO] Missing images: {len(missing_images)}, Corrupted: {len(corrupted_images)}, BBox issues logged: {len(bbox_issues)}")

    # 2. Pairwise Leakage Detection (Exact SHA-256, Base Identity, dHash, pHash)
    uf = UnionFind(n)
    exact_dup_pairs = []
    counterpart_pairs = []
    confirmed_neardup_pairs = []
    candidate_neardup_pairs = []

    # Group by SHA-256
    sha_map = defaultdict(list)
    base_map = defaultdict(list)
    for i, r in enumerate(records):
        sha_map[r["sha256"]].append(i)
        base_map[r["base_doc_id"]].append(i)

    for sha, idxs in sha_map.items():
        if len(idxs) > 1:
            for k in range(1, len(idxs)):
                uf.union(idxs[0], idxs[k])
                exact_dup_pairs.append((records[idxs[0]]["relative_path"], records[idxs[k]]["relative_path"], sha))

    for bid, idxs in base_map.items():
        if len(idxs) > 1:
            for k in range(1, len(idxs)):
                uf.union(idxs[0], idxs[k])
                counterpart_pairs.append((records[idxs[0]]["relative_path"], records[idxs[k]]["relative_path"], bid))

    # Pairwise dHash & pHash
    for i in range(n):
        dh_i, ph_i = records[i]["dhash"], records[i]["phash"]
        for j in range(i + 1, n):
            dd = hamming_dist(dh_i, records[j]["dhash"])
            pd_ = hamming_dist(ph_i, records[j]["phash"])
            if dd <= DHASH_CONFIRMED_THRESH or pd_ <= PHASH_CONFIRMED_THRESH:
                uf.union(i, j)
                confirmed_neardup_pairs.append({
                    "img_a": records[i]["file_name"],
                    "img_b": records[j]["file_name"],
                    "dhash_dist": dd,
                    "phash_dist": pd_,
                    "status": "CONFIRMED_MERGED_IN_GROUP",
                })
            elif dd <= DHASH_CANDIDATE_THRESH or pd_ <= PHASH_CANDIDATE_THRESH:
                candidate_neardup_pairs.append({
                    "img_a": records[i]["file_name"],
                    "img_b": records[j]["file_name"],
                    "dhash_dist": dd,
                    "phash_dist": pd_,
                    "status": "CANDIDATE_REVIEW",
                })

    # Assign group IDs
    root_to_gid = {}
    for i, r in enumerate(records):
        root = uf.find(i)
        if root not in root_to_gid:
            root_to_gid[root] = f"YOLO_GRP_{len(root_to_gid) + 1:04d}"
        r["group_id"] = root_to_gid[root]

    n_groups = len(root_to_gid)
    print(f"[AUDIT] Exact SHA-256 duplicate pairs: {len(exact_dup_pairs)}")
    print(f"[AUDIT] Base-identity / counterpart (_p_/_s_) pairs: {len(counterpart_pairs)}")
    print(f"[AUDIT] Confirmed near-duplicate pairs (dHash<={DHASH_CONFIRMED_THRESH} or pHash<={PHASH_CONFIRMED_THRESH}): {len(confirmed_neardup_pairs)}")
    print(f"[AUDIT] Unresolved near-duplicate candidates (dHash<={DHASH_CANDIDATE_THRESH} or pHash<={PHASH_CANDIDATE_THRESH}): {len(candidate_neardup_pairs)}")
    print(f"[AUDIT] Total unified leak-free groups: {n_groups} (from {n} images)")

    # 3. Check Existing Mask R-CNN Manifest for Coverage & Cross-Split Leakage
    existing_cross_split_leaks = 0
    existing_coverage = 0
    if EXISTING_MANIFEST.exists():
        ex_df = pd.read_csv(EXISTING_MANIFEST)
        ex_map_rel = dict(zip(ex_df["relative_path"], ex_df["split"]))
        ex_map_fn = dict(zip(ex_df["file_name"].str.lower(), ex_df["split"]))
        grp_splits = defaultdict(set)
        for r in records:
            sp = ex_map_rel.get(r["relative_path"]) or ex_map_fn.get(r["file_name"].lower())
            if sp is not None:
                existing_coverage += 1
                grp_splits[r["group_id"]].add(sp)
        for gid, sps in grp_splits.items():
            if len(sps) > 1:
                existing_cross_split_leaks += 1
        print(f"[AUDIT] Existing Mask R-CNN manifest coverage: {existing_coverage}/{n} images; cross-split group leaks: {existing_cross_split_leaks}")

    # 4. Create Corrected Stratified Group-Aware Split (70% train / 15% val / 15% test)
    # Using greedy class-balanced group assignment with fixed seed=42
    rng = np.random.RandomState(SEED)
    group_to_indices = defaultdict(list)
    for i, r in enumerate(records):
        group_to_indices[r["group_id"]].append(i)

    group_list = []
    for gid, idxs in group_to_indices.items():
        c0 = sum(records[i]["n_sig"] for i in idxs)
        c1 = sum(records[i]["n_seal"] for i in idxs)
        c2 = sum(records[i]["n_logo"] for i in idxs)
        group_list.append((gid, idxs, len(idxs), c0, c1, c2))

    # Shuffle deterministically then sort by total boxes descending for balanced packing
    rng.shuffle(group_list)
    group_list.sort(key=lambda x: (x[2], x[3] + x[4] + x[5]), reverse=True)

    target_ratios = {"train": 0.70, "val": 0.15, "test": 0.15}
    total_imgs = n
    total_c = np.array([sum(r["n_sig"] for r in records), sum(r["n_seal"] for r in records), sum(r["n_logo"] for r in records)], dtype=float)

    split_imgs = {"train": 0, "val": 0, "test": 0}
    split_c = {"train": np.zeros(3), "val": np.zeros(3), "test": np.zeros(3)}

    for gid, idxs, cnt, c0, c1, c2 in group_list:
        vec = np.array([c0, c1, c2], dtype=float)
        best_split = None
        best_score = float("inf")
        for sp in ["train", "val", "test"]:
            # Deficit score: how much adding this group improves ratio alignment
            new_img_ratio = (split_imgs[sp] + cnt) / total_imgs
            new_c_ratio = (split_c[sp] + vec) / np.maximum(total_c, 1.0)
            score = (new_img_ratio - target_ratios[sp]) ** 2 + np.mean((new_c_ratio - target_ratios[sp]) ** 2)
            # Penalize exceeding target heavily for val/test
            if split_imgs[sp] / total_imgs >= target_ratios[sp] and sp != "train":
                score += 10.0
            if score < best_score:
                best_score = score
                best_split = sp
        split_imgs[best_split] += cnt
        split_c[best_split] += vec
        for i in idxs:
            records[i]["split"] = best_split

    # Verify ZERO group overlap across splits
    check_grp = defaultdict(set)
    check_sha = defaultdict(set)
    for r in records:
        check_grp[r["group_id"]].add(r["split"])
        check_sha[r["sha256"]].add(r["split"])
    assert all(len(s) == 1 for s in check_grp.values()), "CRITICAL: Group overlap detected!"
    assert all(len(s) == 1 for s in check_sha.values()), "CRITICAL: SHA-256 overlap detected!"
    print("[VERIFIED] Zero group overlap and zero SHA-256 overlap across train/val/test!")

    # 5. Export Manifests & Audit Reports
    manifest_rows = []
    for r in records:
        manifest_rows.append({
            "group_id": r["group_id"],
            "split": r["split"],
            "file_name": r["file_name"],
            "relative_path": r["relative_path"],
            "document_category": r["document_category"],
            "base_doc_id": r["base_doc_id"],
            "sha256": r["sha256"],
            "dhash": f"{r['dhash']:016x}",
            "phash": f"{r['phash']:016x}",
            "width": r["width"],
            "height": r["height"],
            "n_signature": r["n_sig"],
            "n_seal_or_stamp": r["n_seal"],
            "n_logo": r["n_logo"],
            "n_total_boxes": len(r["boxes"]),
        })
    manifest_df = pd.DataFrame(manifest_rows)
    manifest_csv = MANIFEST_DIR / "yolo11n_group_split_manifest.csv"
    manifest_df.to_csv(manifest_csv, index=False)

    # Save candidate near-duplicates and bbox issues
    pd.DataFrame(confirmed_neardup_pairs + candidate_neardup_pairs).to_csv(AUDIT_DIR / "near_duplicate_candidates.csv", index=False)
    pd.DataFrame(bbox_issues).to_csv(AUDIT_DIR / "bbox_validation_issues.csv", index=False)

    # 6. Build YOLO Dataset Directory (EXIF-transposed images saved cleanly so YOLO reads exact orientation)
    for sp in ["train", "val", "test"]:
        (DATASET_DIR / "images" / sp).mkdir(parents=True, exist_ok=True)
        (DATASET_DIR / "labels" / sp).mkdir(parents=True, exist_ok=True)

    # Clear any stale files
    for sp in ["train", "val", "test"]:
        for p in (DATASET_DIR / "images" / sp).glob("*"):
            p.unlink()
        for p in (DATASET_DIR / "labels" / sp).glob("*"):
            p.unlink()

    for i, r in enumerate(records):
        sp = r["split"]
        stem = f"{i:04d}_{Path(r['file_name']).stem}"
        img_out = DATASET_DIR / "images" / sp / f"{stem}.jpg"
        lbl_out = DATASET_DIR / "labels" / sp / f"{stem}.txt"

        with Image.open(r["abs_path"]) as raw_img:
            pil_img = ImageOps.exif_transpose(raw_img).convert("RGB")
            pil_img.save(img_out, format="JPEG", quality=95)

        lines = [
            f"{b['class_id']} {b['cx']:.6f} {b['cy']:.6f} {b['nw']:.6f} {b['nh']:.6f}"
            for b in r["boxes"]
        ]
        lbl_out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Write dataset.yaml
    yaml_path = DATASET_DIR / "dataset.yaml"
    yaml_content = (
        f"path: {DATASET_DIR.as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"test: images/test\n"
        f"nc: 3\n"
        f"names:\n"
        f"  0: SIGNATURE\n"
        f"  1: SEAL_OR_STAMP\n"
        f"  2: LOGO\n"
    )
    yaml_path.write_text(yaml_content, encoding="utf-8")
    print(f"[INFO] Wrote YOLO dataset YAML: {yaml_path}")

    # 7. Generate Sample Bounding-Box Verification Image (3x2 grid from train/val)
    fig, axes = plt.subplots(2, 3, figsize=(15, 10), dpi=200)
    colors = {0: "#e63946", 1: "#2a9d8f", 2: "#1d3557"}
    sample_recs = [r for r in records if len(r["boxes"]) >= 2][:6]
    for ax, r in zip(axes.flatten(), sample_recs):
        with Image.open(r["abs_path"]) as raw_img:
            pil_img = ImageOps.exif_transpose(raw_img).convert("RGB")
        ax.imshow(pil_img)
        for b in r["boxes"]:
            rect = patches.Rectangle(
                (b["x1"], b["y1"]), b["x2"] - b["x1"], b["y2"] - b["y1"],
                linewidth=2, edgecolor=colors[b["class_id"]], facecolor="none"
            )
            ax.add_patch(rect)
            ax.text(
                b["x1"], max(0, b["y1"] - 8), CLASS_NAMES[b["class_id"]],
                color="white", fontsize=8, fontweight="bold",
                bbox=dict(facecolor=colors[b["class_id"]], alpha=0.8, pad=1)
            )
        ax.set_title(f"{r['split'].upper()} | {r['document_category']} ({len(r['boxes'])} boxes)", fontsize=9)
        ax.axis("off")
    plt.suptitle("YOLO11n Stage 3 — Converted Bounding-Box Verification (EXIF-Corrected)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(AUDIT_DIR / "sample_bbox_verification.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # 8. Summarize Distributions & Save Audit JSON + Markdown Report
    dist = {}
    for sp in ["train", "val", "test"]:
        sub = manifest_df[manifest_df["split"] == sp]
        dist[sp] = {
            "images": int(len(sub)),
            "groups": int(sub["group_id"].nunique()),
            "SIGNATURE": int(sub["n_signature"].sum()),
            "SEAL_OR_STAMP": int(sub["n_seal_or_stamp"].sum()),
            "LOGO": int(sub["n_logo"].sum()),
            "total_boxes": int(sub["n_total_boxes"].sum()),
        }

    audit_summary = {
        "total_valid_images": n,
        "total_unified_groups": n_groups,
        "missing_images": len(missing_images),
        "corrupted_images": len(corrupted_images),
        "bbox_validation_issues": len(bbox_issues),
        "exact_sha256_duplicate_pairs": len(exact_dup_pairs),
        "counterpart_or_base_id_pairs": len(counterpart_pairs),
        "confirmed_near_duplicate_pairs": len(confirmed_neardup_pairs),
        "unresolved_near_duplicate_candidates": len(candidate_neardup_pairs),
        "existing_manifest_coverage": existing_coverage,
        "existing_manifest_cross_split_leaks": existing_cross_split_leaks,
        "corrected_split_cross_group_leaks": 0,
        "corrected_split_cross_sha256_leaks": 0,
        "split_distribution": dist,
    }
    (AUDIT_DIR / "leakage_audit_summary.json").write_text(json.dumps(audit_summary, indent=2), encoding="utf-8")

    md = f"""# Stage 3 YOLO11n — Pre-Training Data Leakage Audit Report

## 1. Summary
- **Total Valid Annotated Images:** {n}
- **Total Unified Leak-Free Groups:** {n_groups}
- **Missing Images:** {len(missing_images)}
- **Corrupted Images:** {len(corrupted_images)}
- **Bounding-Box Validation Issues Logged/Cleaned:** {len(bbox_issues)}
- **Exact SHA-256 Duplicate Pairs:** {len(exact_dup_pairs)} (merged into same group)
- **Physical/Scan Counterpart (`_p_`/`_s_`) & Base-ID Pairs:** {len(counterpart_pairs)} (merged into same group)
- **Confirmed Near-Duplicate Pairs (`dHash <= {DHASH_CONFIRMED_THRESH}` or `pHash <= {PHASH_CONFIRMED_THRESH}`):** {len(confirmed_neardup_pairs)} (merged into same group)
- **Unresolved Near-Duplicate Candidates (`dHash <= {DHASH_CANDIDATE_THRESH}` or `pHash <= {PHASH_CANDIDATE_THRESH}`):** {len(candidate_neardup_pairs)} (logged in `near_duplicate_candidates.csv`)
- **Existing Mask R-CNN Manifest Coverage:** {existing_coverage}/{n} images ({existing_cross_split_leaks} cross-split group leaks detected -> **new corrected group-aware split created**)
- **Corrected Split Cross-Group Leakage:** **0** (Verified)
- **Corrected Split Cross-SHA-256 Leakage:** **0** (Verified)

## 2. Corrected Split Distribution (Group-Aware, Seed=42)

| Split | Images | Groups | SIGNATURE | SEAL_OR_STAMP | LOGO | Total Boxes |
|---|---:|---:|---:|---:|---:|---:|
| Train | {dist['train']['images']} | {dist['train']['groups']} | {dist['train']['SIGNATURE']} | {dist['train']['SEAL_OR_STAMP']} | {dist['train']['LOGO']} | {dist['train']['total_boxes']} |
| Val | {dist['val']['images']} | {dist['val']['groups']} | {dist['val']['SIGNATURE']} | {dist['val']['SEAL_OR_STAMP']} | {dist['val']['LOGO']} | {dist['val']['total_boxes']} |
| Test | {dist['test']['images']} | {dist['test']['groups']} | {dist['test']['SIGNATURE']} | {dist['test']['SEAL_OR_STAMP']} | {dist['test']['LOGO']} | {dist['test']['total_boxes']} |
| **Total** | **{n}** | **{n_groups}** | **{dist['train']['SIGNATURE']+dist['val']['SIGNATURE']+dist['test']['SIGNATURE']}** | **{dist['train']['SEAL_OR_STAMP']+dist['val']['SEAL_OR_STAMP']+dist['test']['SEAL_OR_STAMP']}** | **{dist['train']['LOGO']+dist['val']['LOGO']+dist['test']['LOGO']}** | **{dist['train']['total_boxes']+dist['val']['total_boxes']+dist['test']['total_boxes']}** |

> **Comparison Disclosure:** Because the existing Mask R-CNN manifest covered {existing_coverage}/{n} images and contained {existing_cross_split_leaks} cross-split group leaks under unified `_p_`/`_s_` + perceptual-hash grouping, YOLO11n uses this corrected leak-free split (`yolo11n_group_split_manifest.csv`). Historical Mask R-CNN metrics are reported as reference benchmarks rather than a strictly split-identical controlled comparison.
"""
    (AUDIT_DIR / "leakage_audit_report.md").write_text(md, encoding="utf-8")
    print("\n" + "=" * 72)
    print("SPLIT DISTRIBUTION:")
    for sp, d in dist.items():
        print(f"  {sp.upper():5s}: {d['images']:3d} imgs | {d['groups']:3d} grps | SIG={d['SIGNATURE']:3d} SEAL={d['SEAL_OR_STAMP']:3d} LOGO={d['LOGO']:3d} | Total={d['total_boxes']:4d}")
    print("=" * 72)
    print("[SUCCESS] Audit & YOLO dataset preparation complete!")


if __name__ == "__main__":
    main()
