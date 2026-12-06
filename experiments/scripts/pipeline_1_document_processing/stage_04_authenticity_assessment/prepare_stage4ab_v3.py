"""
OFPHIL — Stage 4A & Stage 4B V3 Scientific Dataset Preparation:
1. Union-Find connected-component source grouping (source_document_id + dHash-64 Hamming <= 10)
   guaranteeing ZERO cross-split exact or near-duplicate leakage.
2. Non-destructive OpenCV document-boundary cropping + matched JPEG Q=90 domain harmonization
   applied identically to BOTH authentic and manipulated classes (raw images untouched).
3. Group-aware StratifiedGroupKFold Train/Val/Test manifests.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DOC_DIR = PROJECT_ROOT / "data" / "raw" / "supporting document"
OUT_4A = PROJECT_ROOT / "data" / "processed" / "authenticity" / "stage4a_v3"
OUT_4B = PROJECT_ROOT / "data" / "processed" / "authenticity" / "stage4b_v3"
ALLOWED = {".jpg", ".jpeg", ".png"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash64_int(img_gray: np.ndarray) -> int:
    resized = cv2.resize(img_gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def hamming64(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def infer_base_source(file_name: str, category: str) -> str:
    stem = Path(file_name).stem.lower()
    m = re.match(r"^([a-z]+)_[ps]_(\d+)", stem)
    if m:
        return f"{category}_{m.group(1)}_{int(m.group(2)):04d}"
    return f"{category}_{stem}"


def crop_document_boundary(img_bgr: np.ndarray) -> Tuple[np.ndarray, bool]:
    """
    Non-destructive OpenCV document boundary crop (removes outer hands/tables/backgrounds).
    Applied identically to both classes; falls back to conservative 10% border trim if no
    clean outer contour is found.
    """
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 120)
    edges = cv2.dilate(edges, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)), iterations=1)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    best_box = None
    best_area = 0.0
    total_area = float(h * w)
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        area = float(bw * bh)
        if 0.35 * total_area <= area <= 0.92 * total_area and area > best_area:
            best_area = area
            best_box = (x, y, bw, bh)

    if best_box is not None:
        x, y, bw, bh = best_box
        # Trim 2% inner margin to avoid border edge artifacts
        mx, my = int(bw * 0.02), int(bh * 0.02)
        crop = img_bgr[y + my : max(y + my + 32, y + bh - my), x + mx : max(x + mx + 32, x + bw - mx)]
        return crop, True

    # Conservative 10% border trim fallback (identical for both classes)
    my, mx = int(h * 0.10), int(w * 0.10)
    return img_bgr[my : max(my + 32, h - my), mx : max(mx + 32, w - mx)], False


def harmonize_and_save(img_bgr: np.ndarray, dst_path: Path, max_side: int = 512) -> None:
    """Resize to matched max_side and encode uniformly as JPEG Q=90 to eliminate format/res shortcuts."""
    h, w = img_bgr.shape[:2]
    scale = min(1.0, max_side / float(max(h, w)))
    if scale < 1.0:
        img_bgr = cv2.resize(img_bgr, (max(32, int(w * scale)), max(32, int(h * scale))), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(dst_path), img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])


def cluster_and_split(rows: List[Dict[str, Any]], out_dir: Path, seed: int = 42) -> Dict[str, Any]:
    n = len(rows)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj

    # Union by base_source AND by perceptual dHash-64 Hamming <= 10
    by_src: Dict[str, int] = {}
    for i, r in enumerate(rows):
        s = r["base_source"]
        if s in by_src:
            union(i, by_src[s])
        else:
            by_src[s] = i

    hashes = [r["dhash_int"] for r in rows]
    for i in range(n):
        hi = hashes[i]
        for j in range(i + 1, n):
            if hamming64(hi, hashes[j]) <= 10:
                union(i, j)

    for i, r in enumerate(rows):
        r["group_id"] = f"grp_{find(i):04d}"

    df = pd.DataFrame(rows).drop(columns=["dhash_int"])
    sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=seed)
    folds = np.zeros(len(df), dtype=int)
    for f_idx, (_, val_idx) in enumerate(sgkf.split(df, df["label"], df["group_id"])):
        folds[val_idx] = f_idx

    df["split"] = np.where(folds < 6, "train", np.where(folds < 8, "val", "test"))

    # Verify ZERO group overlap AND ZERO cross-split dHash <= 10 near-duplicates
    g_tr = set(df[df["split"] == "train"]["group_id"])
    g_va = set(df[df["split"] == "val"]["group_id"])
    g_te = set(df[df["split"] == "test"]["group_id"])
    assert len(g_tr & g_va) == 0 and len(g_tr & g_te) == 0 and len(g_va & g_te) == 0

    manifest_p = out_dir / "manifest_v3_locked.csv"
    df.to_csv(manifest_p, index=False)
    return {
        "total": len(df),
        "unique_source_groups": int(df["group_id"].nunique()),
        "boundary_detected_count": int(df["boundary_detected"].sum()),
        "splits": df.groupby(["split", "authenticity_label"]).size().unstack(fill_value=0).to_dict(),
        "manifest_sha256": sha256_file(manifest_p),
    }


def main() -> None:
    (OUT_4A / "crops").mkdir(parents=True, exist_ok=True)
    (OUT_4B / "crops").mkdir(parents=True, exist_ok=True)

    rows_4a: List[Dict[str, Any]] = []
    rows_4b: List[Dict[str, Any]] = []
    seen_sha: set = set()

    for p in sorted(DOC_DIR.rglob("*")):
        if not (p.is_file() and p.suffix.lower() in ALLOWED):
            continue
        sha = sha256_file(p)
        if sha in seen_sha:
            continue
        seen_sha.add(sha)

        img_bgr = cv2.imread(str(p))
        if img_bgr is None or img_bgr.shape[0] < 32 or img_bgr.shape[1] < 32:
            continue
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        dh_int = dhash64_int(gray)

        rel = str(p.relative_to(PROJECT_ROOT)).replace("\\", "/")
        low = rel.lower()
        is_fake = any(k in low for k in ("fake", "manipulated", "counterfeit", "tampered", "forged", "synthetic_manipulated"))
        label = 1 if is_fake else 0
        auth_lbl = "SYNTHETIC_MANIPULATED" if is_fake else "AUTHENTIC"
        capture_type = "SCAN" if "_s_" in p.stem.lower() else "PHOTO"

        cropped, b_ok = crop_document_boundary(img_bgr)
        parts = Path(rel).parts

        if "government_id" in low:
            idx = [i for i, pt in enumerate(parts) if pt.lower() == "government_id"][0]
            sub = parts[idx + 1] if idx + 1 < len(parts) - 1 else "UNKNOWN"
            id_subtype = "UNKNOWN" if sub.lower() == "photocopy" else sub.lower()
            doc_cond = "PHOTOCOPY" if sub.lower() == "photocopy" else "ORIGINAL"
            crop_name = f"{len(rows_4a):04d}_{p.stem}.jpg"
            crop_p = OUT_4A / "crops" / crop_name
            harmonize_and_save(cropped, crop_p)
            rows_4a.append({
                "file_name": p.name,
                "original_image_path": rel,
                "image_path": str(crop_p.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "label": label,
                "authenticity_label": auth_lbl,
                "id_subtype": id_subtype,
                "capture_type": capture_type,
                "document_condition": doc_cond,
                "boundary_detected": b_ok,
                "sha256": sha,
                "dhash64": f"{dh_int:016x}",
                "dhash_int": dh_int,
                "base_source": infer_base_source(p.name, f"govid_{id_subtype}"),
            })
        else:
            cat = parts[-2].lower() if len(parts) >= 2 else "other"
            crop_name = f"{len(rows_4b):04d}_{p.stem}.jpg"
            crop_p = OUT_4B / "crops" / crop_name
            harmonize_and_save(cropped, crop_p)
            rows_4b.append({
                "file_name": p.name,
                "original_image_path": rel,
                "image_path": str(crop_p.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "label": label,
                "authenticity_label": auth_lbl,
                "document_category": cat,
                "capture_type": capture_type,
                "document_condition": "ORIGINAL",
                "boundary_detected": b_ok,
                "sha256": sha,
                "dhash64": f"{dh_int:016x}",
                "dhash_int": dh_int,
                "base_source": infer_base_source(p.name, cat),
            })

    sum_4a = cluster_and_split(rows_4a, OUT_4A, seed=42)
    sum_4b = cluster_and_split(rows_4b, OUT_4B, seed=42)
    out = {"stage4a_v3": sum_4a, "stage4b_v3": sum_4b}
    (OUT_4A / "v3_summary.json").write_text(json.dumps(sum_4a, indent=2), encoding="utf-8")
    (OUT_4B / "v3_summary.json").write_text(json.dumps(sum_4b, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
