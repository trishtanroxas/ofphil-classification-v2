"""
OFPHIL — Versioned Deterministic Preprocessing Pipeline (stage4_standardized_v1)
Standardizes both Authentic and Synthetic images identically (without modifying originals):
  1. EXIF-safe RGB decoding
  2. Reliable 4-point document boundary detection + perspective warp (30%-96% area guard)
     to remove surrounding table/camera backgrounds while preserving document content & markings
  3. Consistent LANCZOS resizing (max side 1024px)
  4. Matched JPEG quality=85 encoding (no EXIF) across both classes

Preserves all locked split and group_id assignments verbatim and verifies zero new cross-split SHA-256 leakage.
"""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter

import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
IN_MANIFEST = ROOT / "data" / "processed" / "authenticity" / "unified_stage4_v1" / "manifest_unified_v1_locked.csv"
OUT_DIR = ROOT / "data" / "processed" / "authenticity" / "stage4_standardized_v1"
IMG_OUT_DIR = OUT_DIR / "images"
MAX_SIDE = 1024
JPEG_QUALITY = 85


def order_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def detect_and_warp_document(rgb: np.ndarray):
    """Detects a reliable 4-corner document boundary (30%-96% of image area) and perspective-warps it."""
    h, w = rgb.shape[:2]
    scale = 1.0
    if max(h, w) > 800:
        scale = 800.0 / max(h, w)
        small = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    else:
        small = rgb

    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 140)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    edges = cv2.dilate(edges, kernel, iterations=1)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)

    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:5]
    img_area = float(small.shape[0] * small.shape[1])

    for c in cnts:
        area = cv2.contourArea(c)
        ratio = area / max(1.0, img_area)
        if ratio < 0.30 or ratio > 0.96:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            pts = (approx.reshape(4, 2).astype("float32")) / scale
            rect = order_points(pts)
            (tl, tr, br, bl) = rect
            max_w = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
            max_h = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
            if max_w < 128 or max_h < 128:
                continue
            dst = np.array([[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]], dtype="float32")
            M = cv2.getPerspectiveTransform(rect, dst)
            warped = cv2.warpPerspective(rgb, M, (max_w, max_h), flags=cv2.INTER_CUBIC)
            return warped, True

    return rgb, False


def main():
    rows = list(csv.DictReader(IN_MANIFEST.open(encoding="utf-8")))
    for sp in ("train", "val", "test"):
        (IMG_OUT_DIR / sp).mkdir(parents=True, exist_ok=True)

    out_rows = []
    warped_counts = Counter()
    for idx, r in enumerate(rows):
        src_path = Path(r["image_path"])
        if not src_path.is_absolute():
            src_path = ROOT / src_path
        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            rgb = np.array(im)

        proc_rgb, did_warp = detect_and_warp_document(rgb)
        warped_counts[(r["authenticity_label"], did_warp)] += 1

        pil_out = Image.fromarray(proc_rgb)
        w, h = pil_out.size
        if max(w, h) > MAX_SIDE:
            s = MAX_SIDE / float(max(w, h))
            pil_out = pil_out.resize((max(1, int(w * s)), max(1, int(h * s))), Image.Resampling.LANCZOS)

        out_name = f"{idx:04d}_{r['document_category']}_{Path(r['file_name']).stem}.jpg"
        out_path = IMG_OUT_DIR / r["split"] / out_name
        pil_out.save(out_path, format="JPEG", quality=JPEG_QUALITY, optimize=True)

        new_sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
        nr = dict(r)
        nr["original_image_path"] = r["image_path"]
        nr["image_path"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
        nr["standardized_sha256"] = new_sha
        nr["boundary_warped"] = str(did_warp)
        nr["std_width"], nr["std_height"] = pil_out.size
        out_rows.append(nr)

    # Verify zero new cross-split SHA-256 duplicates after standardization
    sha_splits = {}
    cross_split_dups = 0
    for r in out_rows:
        s = r["standardized_sha256"]
        if s in sha_splits and sha_splits[s] != r["split"]:
            cross_split_dups += 1
        sha_splits[s] = r["split"]

    out_manifest = OUT_DIR / "manifest_standardized_v1_locked.csv"
    fields = list(out_rows[0].keys())
    with out_manifest.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)

    summary = {
        "total_images": len(out_rows),
        "jpeg_quality": JPEG_QUALITY,
        "max_side": MAX_SIDE,
        "boundary_warped_counts": {f"{k[0]}_warped_{k[1]}": v for k, v in warped_counts.items()},
        "cross_split_standardized_sha256_leakage": cross_split_dups,
    }
    (OUT_DIR / "standardized_v1_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("STANDARDIZED_DONE:", json.dumps(summary))


if __name__ == "__main__":
    main()
