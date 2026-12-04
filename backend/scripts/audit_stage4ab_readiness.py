"""
Read-only Dataset Readiness & Leakage Audit for Stage 4A (ID Forgery — EfficientNetV2-S)
and Stage 4B (Document Manipulation — EfficientNetV2-S).
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
META_CSV = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations" / "image_quality_authenticity_annotations.csv"
ALLOWED = {".jpg", ".jpeg", ".png"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash64(img_gray: np.ndarray) -> int:
    resized = cv2.resize(img_gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def main() -> None:
    meta_df = pd.read_csv(META_CSV) if META_CSV.exists() else pd.DataFrame()
    meta_by_name = {}
    if not meta_df.empty and "image_filename" in meta_df.columns:
        for _, r in meta_df.iterrows():
            meta_by_name[str(r["image_filename"])] = str(r.get("authenticity_label", "") or "")

    stage4a = defaultdict(list)  # (cls, subtype) -> list of paths
    stage4b = defaultdict(list)  # (cls, category) -> list of paths

    corrupted = 0
    sha_map: Dict[str, List[str]] = defaultdict(list)
    dhash_map: Dict[int, List[str]] = defaultdict(list)
    blur_low = 0
    total_imgs = 0

    for p in sorted(DOC_DIR.rglob("*")):
        if not (p.is_file() and p.suffix.lower() in ALLOWED):
            continue
        total_imgs += 1
        rel = str(p.relative_to(DOC_DIR)).replace("\\", "/")
        low = rel.lower()

        is_fake = any(k in low for k in ("fake", "manipulated", "counterfeit", "tampered", "forged", "synthetic_manipulated"))
        cls = "MANIPULATED" if is_fake else "AUTHENTIC"

        parts = Path(rel).parts
        if "government_id" in low:
            # Find subtype under government_id if any
            idx = [i for i, pt in enumerate(parts) if pt.lower() == "government_id"][0]
            subtype = parts[idx + 1] if idx + 1 < len(parts) - 1 else "unspecified"
            stage4a[(cls, subtype)].append(p)
        else:
            cat = parts[-2] if len(parts) >= 2 else "other"
            stage4b[(cls, cat)].append(p)

        # Quality + hash checks
        sha_map[sha256_file(p)].append(rel)
        img = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        if img is None or img.shape[0] < 32 or img.shape[1] < 32:
            corrupted += 1
            continue
        dhash_map[dhash64(img)].append(rel)
        if cv2.Laplacian(img, cv2.CV_64F).var() < 15.0:
            blur_low += 1

    exact_dups = sum(len(v) - 1 for v in sha_map.values() if len(v) > 1)
    near_dups = sum(len(v) - 1 for v in dhash_map.values() if len(v) > 1)

    print(f"=== TOTAL IMAGES SCANNED: {total_imgs} ===")
    print(f"Corrupted/unreadable: {corrupted} | Low-sharpness (<15 LapVar): {blur_low}")
    print(f"Exact SHA-256 duplicates: {exact_dups} | Exact dHash-64 collisions: {near_dups}")

    print("\n=== STAGE 4A: ID FORGERY DETECTION (government_id) ===")
    s4a_totals = Counter()
    for (cls, sub), plist in sorted(stage4a.items()):
        s4a_totals[cls] += len(plist)
        labeled = sum(1 for p in plist if meta_by_name.get(p.name, ""))
        print(f"  {cls:11s} | {sub:20s}: {len(plist):4d} imgs (labeled in metadata CSV: {labeled})")
    print(f"  TOTAL 4A -> AUTHENTIC={s4a_totals['AUTHENTIC']}, MANIPULATED={s4a_totals['MANIPULATED']}")

    print("\n=== STAGE 4B: DOCUMENT MANIPULATION DETECTION (supporting documents) ===")
    s4b_totals = Counter()
    for (cls, cat), plist in sorted(stage4b.items()):
        s4b_totals[cls] += len(plist)
        labeled = sum(1 for p in plist if meta_by_name.get(p.name, ""))
        print(f"  {cls:11s} | {cat:26s}: {len(plist):4d} imgs (labeled in metadata CSV: {labeled})")
    print(f"  TOTAL 4B -> AUTHENTIC={s4b_totals['AUTHENTIC']}, MANIPULATED={s4b_totals['MANIPULATED']}")


if __name__ == "__main__":
    main()
