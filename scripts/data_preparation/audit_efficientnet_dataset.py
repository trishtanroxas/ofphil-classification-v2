"""
Read-only audit of data/raw/supporting document/physical/ for EfficientNetV2-S dataset preparation.
Computes inventory, SHA-256 exact duplicates, dHash/pHash near-duplicates, image quality metrics,
document-region / background ratio, format/dimension shortcuts, and locked-test overlap.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = PROJECT_ROOT / "data" / "raw" / "supporting document" / "physical"
OUT_DIR = PROJECT_ROOT / "data" / "prepared" / "efficientnet_document_dataset" / "reports"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(gray: np.ndarray, hash_size: int = 8) -> int:
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def compute_phash(gray: np.ndarray, hash_size: int = 8) -> int:
    img_size = hash_size * 4
    resized = cv2.resize(gray, (img_size, img_size), interpolation=cv2.INTER_AREA).astype(np.float32)
    dct = cv2.dct(resized)
    dct_low = dct[:hash_size, :hash_size]
    med = np.median(dct_low[1:, 1:])
    diff = dct_low > med
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def estimate_doc_bbox(img_bgr: np.ndarray):
    """
    Estimate the primary document bounding box (x, y, w, h) and count of large card-like regions.
    Returns (bbox_or_None, area_ratio, num_doc_regions).
    """
    h, w = img_bgr.shape[:2]
    scale = 600.0 / max(h, w) if max(h, w) > 600 else 1.0
    small = cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    img_area = sh * sw

    # Border background color estimation from 4 corners / edges
    border_pixels = np.concatenate([
        small[0:5, :, :].reshape(-1, 3),
        small[-5:, :, :].reshape(-1, 3),
        small[:, 0:5, :].reshape(-1, 3),
        small[:, -5:, :].reshape(-1, 3),
    ], axis=0)
    bg_med = np.median(border_pixels, axis=0)
    diff = np.linalg.norm(small.astype(np.float32) - bg_med.astype(np.float32), axis=2)

    # Adaptive threshold on color distance from border + Canny edges
    thr = max(18.0, float(np.percentile(diff, 35)))
    mask_color = (diff > thr).astype(np.uint8) * 255

    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 120)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    edges_closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)

    combined = cv2.bitwise_or(mask_color, edges_closed)
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))
    combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)))

    contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, 1.0, 0

    # Filter contours with area >= 5% of image
    sig_contours = [c for c in contours if cv2.contourArea(c) >= 0.05 * img_area]
    if not sig_contours:
        return None, 1.0, 0

    # Union bounding box of significant contours
    xs, ys, x2s, y2s = [], [], [], []
    for c in sig_contours:
        cx, cy, cw, ch = cv2.boundingRect(c)
        xs.append(cx)
        ys.append(cy)
        x2s.append(cx + cw)
        y2s.append(cy + ch)
    ux, uy, ux2, uy2 = min(xs), min(ys), max(x2s), max(y2s)
    uw, uh = ux2 - ux, uy2 - uy
    area_ratio = (uw * uh) / float(img_area)

    # Scale back to original coordinates
    ox = int(round(ux / scale))
    oy = int(round(uy / scale))
    ow = int(round(uw / scale))
    oh = int(round(uh / scale))
    return (ox, oy, ow, oh), float(area_ratio), len(sig_contours)


def load_locked_test_hashes() -> tuple[set[str], set[str]]:
    locked_paths = set()
    locked_sha = set()
    v8_manifest = PROJECT_ROOT / "data/processed/stage4_v8_clean_imagenet/manifest_v8_clean.csv"
    if v8_manifest.exists():
        df = pd.read_csv(v8_manifest)
        lt = df[df["split"] == "locked_test"]
        for _, r in lt.iterrows():
            locked_paths.add(str(r["image_path"]).replace("\\", "/"))
            if "sha256" in r and pd.notna(r["sha256"]):
                locked_sha.add(str(r["sha256"]))
    return locked_paths, locked_sha


def main():
    locked_paths, locked_sha = load_locked_test_hashes()
    records = []
    for raw_class in ["authentic", "fake"]:
        class_dir = RAW_ROOT / raw_class
        if not class_dir.exists():
            continue
        for path in sorted(class_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(RAW_ROOT)
            parts = rel.parts
            # parts: (raw_class, category, [subcategory,] filename)
            category = parts[1] if len(parts) >= 3 else "unknown"
            subcategory = parts[2] if len(parts) >= 4 else category
            rel_repo = path.relative_to(PROJECT_ROOT).as_posix()

            rec = {
                "raw_class": raw_class,
                "mapped_class": "authentic" if raw_class == "authentic" else "synthetic",
                "category": category,
                "subcategory": subcategory,
                "filename": path.name,
                "orig_ext": path.suffix.lower(),
                "file_size_bytes": path.stat().st_size,
                "original_path": rel_repo,
                "sha256": sha256_file(path),
                "readable": True,
                "error": "",
                "width": 0,
                "height": 0,
                "mode": "",
                "has_exif": False,
                "blur_var": 0.0,
                "mean_brightness": 0.0,
                "doc_area_ratio": 1.0,
                "num_doc_regions": 1,
                "bbox": "",
                "dhash": 0,
                "phash": 0,
                "in_v8_locked_test": False,
            }
            rec["in_v8_locked_test"] = (rel_repo in locked_paths) or (rec["sha256"] in locked_sha)

            try:
                with Image.open(path) as im:
                    rec["has_exif"] = bool(im.getexif())
                    im = ImageOps.exif_transpose(im)
                    rec["mode"] = im.mode
                    rgb = im.convert("RGB")
                    rec["width"], rec["height"] = rgb.size
                    # Downsample for fast quality/hash/bbox analysis (max 800px)
                    if max(rgb.size) > 800:
                        rgb_small = rgb.copy()
                        rgb_small.thumbnail((800, 800), Image.Resampling.BILINEAR)
                    else:
                        rgb_small = rgb
                    arr = np.array(rgb_small)
                    bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
                    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

                    rec["blur_var"] = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
                    rec["mean_brightness"] = round(float(gray.mean()), 2)
                    rec["dhash"] = compute_dhash(gray)
                    rec["phash"] = compute_phash(gray)

                    bbox_small, area_ratio, n_reg = estimate_doc_bbox(bgr)
                    rec["doc_area_ratio"] = round(area_ratio, 4)
                    rec["num_doc_regions"] = int(n_reg)
                    if bbox_small is not None:
                        sx = rec["width"] / float(rgb_small.size[0])
                        sy = rec["height"] / float(rgb_small.size[1])
                        ox = int(round(bbox_small[0] * sx))
                        oy = int(round(bbox_small[1] * sy))
                        ow = int(round(bbox_small[2] * sx))
                        oh = int(round(bbox_small[3] * sy))
                        rec["bbox"] = f"{ox},{oy},{ow},{oh}"
            except Exception as e:
                rec["readable"] = False
                rec["error"] = str(e)

            records.append(rec)

    df = pd.DataFrame(records)
    # Exact duplicates by sha256
    sha_counts = df["sha256"].value_counts()
    df["exact_dup_count"] = df["sha256"].map(sha_counts)

    # Near-duplicates via dHash/pHash (Hamming <= 6) using Union-Find
    n = len(df)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    dhashes = df["dhash"].tolist()
    phashes = df["phash"].tolist()
    shas = df["sha256"].tolist()
    readables = df["readable"].tolist()
    exact_pairs = []
    near_pairs = []
    for i in range(n):
        if not readables[i]:
            continue
        for j in range(i + 1, n):
            if not readables[j]:
                continue
            if shas[i] == shas[j]:
                union(i, j)
                exact_pairs.append((i, j))
            else:
                dh = hamming(dhashes[i], dhashes[j])
                ph = hamming(phashes[i], phashes[j])
                if dh <= 6 and ph <= 6:
                    union(i, j)
                    near_pairs.append((i, j, dh, ph))

    df["cluster_id"] = [find(i) for i in range(n)]
    cluster_sizes = df["cluster_id"].value_counts()
    df["cluster_size"] = df["cluster_id"].map(cluster_sizes)

    # Save raw audit CSV
    audit_csv = OUT_DIR / "raw_dataset_audit.csv"
    df_save = df.copy()
    df_save["dhash"] = df_save["dhash"].apply(lambda x: f"{x:016x}")
    df_save["phash"] = df_save["phash"].apply(lambda x: f"{x:016x}")
    df_save.to_csv(audit_csv, index=False)

    # Print concise summary
    print(f"Total files scanned: {len(df)}")
    print(f"Unreadable/corrupted: {(~df['readable']).sum()}")
    print(f"Exact duplicate pairs (SHA-256): {len(exact_pairs)}")
    print(f"Near-duplicate pairs (dHash<=6 & pHash<=6): {len(near_pairs)}")
    print(f"Unique clusters: {df['cluster_id'].nunique()}")
    print(f"In V8 locked_test: {df['in_v8_locked_test'].sum()}")
    print("\n--- Inventory by Class & Category ---")
    print(df.groupby(["mapped_class", "category"]).size().unstack(fill_value=0))
    print("\n--- Government ID Subcategories ---")
    gov = df[df["category"] == "government_id"]
    print(gov.groupby(["mapped_class", "subcategory"]).size().unstack(fill_value=0))
    print("\n--- File Format Shortcut Audit ---")
    print(df.groupby(["mapped_class", "orig_ext"]).size().unstack(fill_value=0))
    print("\n--- Excess Background Candidates (doc_area_ratio < 0.70) ---")
    print(df[df["doc_area_ratio"] < 0.70].groupby(["mapped_class", "category"]).size().unstack(fill_value=0))
    print("\n--- Multi-region Candidates (num_doc_regions >= 2) ---")
    print(df[df["num_doc_regions"] >= 2].groupby(["mapped_class", "category"]).size().unstack(fill_value=0))
    print("\n--- Low Resolution (<300px min side) or Very Blurry (blur_var < 20) ---")
    low_res = df[(df[["width", "height"]].min(axis=1) < 300) & df["readable"]]
    blurry = df[(df["blur_var"] < 20.0) & df["readable"]]
    print(f"Low res (<300px): {len(low_res)}, Very blurry (var<20): {len(blurry)}")


if __name__ == "__main__":
    main()
