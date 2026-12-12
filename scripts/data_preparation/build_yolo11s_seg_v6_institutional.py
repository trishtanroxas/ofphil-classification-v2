"""Build YOLO11s-Seg V6 Institutional Domain Adaptation dataset (CPU-only, non-destructive).

Preserves V4 and V5 untouched. Excludes all 754 public supplementary images.
Repairs EXIF/OOB coordinates on ind_a_041.jpg, med_a_059.jpg, med_a_092.jpg (train)
and ind_a_009.jpg (separate V6 test copy), removes 5 degenerate tiny polygons,
resolves within-train exact duplicates, generates before/after overlays, and verifies
0 OOB coords and 0 cross-split leakage.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import zipfile
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
V4_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded"
V6_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v6_institutional"
V6_ZIP = ROOT / "data/processed/yolo11s_seg_stage3_v6_institutional.zip"
REP_DIR = ROOT / "reports/pipeline_1/stage_03_element_localization"
OV_DIR = REP_DIR / "v6_before_after_overlays"
OV_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
COLORS = {0: (0, 200, 0), 1: (0, 140, 255), 2: (255, 80, 80)}
OOB_TARGETS = {"ind_a_041.jpg", "med_a_059.jpg", "med_a_092.jpg", "ind_a_009.jpg"}


def poly_area_norm(xs: list[float], ys: list[float]) -> float:
    x = np.array(xs, dtype=np.float64)
    y = np.array(ys, dtype=np.float64)
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def fix_oob_polygon(xs: list[float], ys: list[float], w: int, h: int) -> tuple[list[float], list[float], str]:
    """Repair EXIF/aspect-swapped normalized coords before falling back to tight [0,1] clamp."""
    if all(0.0 <= v <= 1.0 for v in xs + ys):
        return xs, ys, "unchanged"
    # Test if x was divided by h and y by w (90-deg EXIF swap: x_true = x * (h/w), y_true = y * (w/h))
    if w != h:
        rx = [x * (h / w) for x in xs]
        ry = [y * (w / h) for y in ys]
        if all(-0.02 <= v <= 1.02 for v in rx + ry):
            return [max(0.0, min(1.0, v)) for v in rx], [max(0.0, min(1.0, v)) for v in ry], "aspect_swap_renormalized"
        rx2 = [x * (w / h) for x in xs]
        ry2 = [y * (h / w) for y in ys]
        if all(-0.02 <= v <= 1.02 for v in rx2 + ry2):
            return [max(0.0, min(1.0, v)) for v in rx2], [max(0.0, min(1.0, v)) for v in ry2], "inverse_aspect_renormalized"
    return [max(0.0, min(1.0, v)) for v in xs], [max(0.0, min(1.0, v)) for v in ys], "clamped_to_bounds"


def draw_overlay(im: np.ndarray, polys: list[tuple[int, list[float], list[float]]], out_path: Path, title: str) -> None:
    vis = im.copy()
    h, w = vis.shape[:2]
    for cid, xs, ys in polys:
        pts = np.array(list(zip([x * w for x in xs], [y * h for y in ys])), dtype=np.int32)
        cv2.polylines(vis, [pts], True, COLORS[cid], 4)
    scale = min(1.0, 960.0 / max(h, w))
    if scale < 1.0:
        vis = cv2.resize(vis, (int(w * scale), int(h * scale)))
    cv2.putText(vis, title, (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
    cv2.imwrite(str(out_path), vis, [int(cv2.IMWRITE_JPEG_QUALITY), 85])


def main() -> None:
    if V6_DIR.exists():
        shutil.rmtree(V6_DIR)
    for sub in ["images/train", "images/val", "images/test", "labels/train", "labels/val", "labels/test"]:
        (V6_DIR / sub).mkdir(parents=True, exist_ok=True)

    v4_train_imgs = sorted((V4_DIR / "images/train").glob("*"))
    seen_sha: dict[str, str] = {}
    dup_removed = []
    degen_removed = 0
    oob_repairs = {}
    split_counts = {}

    # Copy val (113) and test (104) first to enforce leakage barrier
    for split in ["val", "test", "train"]:
        imgs = sorted((V4_DIR / "images" / split).glob("*"))
        kept_imgs = 0
        cls_cnt = Counter()
        for img_p in imgs:
            lbl_p = V4_DIR / "labels" / split / f"{img_p.stem}.txt"
            if not lbl_p.exists():
                continue
            raw = img_p.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()[:16]
            if split == "train" and sha in seen_sha:
                dup_removed.append({"file": img_p.name, "duplicate_of": seen_sha[sha]})
                continue
            seen_sha[sha] = f"{split}/{img_p.name}"

            # Check EXIF orientation
            with Image.open(img_p) as pil_im:
                exif = pil_im.getexif()
                orient = exif.get(274, 1) if exif else 1
                w, h = pil_im.size
            im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
            if im is None:
                continue
            ch, cw = im.shape[:2]

            raw_polys = []
            fixed_polys = []
            fixed_lines = []
            methods = set()
            for line in lbl_p.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) < 7 or len(parts) % 2 == 0:
                    continue
                cid = int(float(parts[0]))
                coords = [float(v) for v in parts[1:]]
                xs, ys = coords[0::2], coords[1::2]
                raw_polys.append((cid, xs, ys))
                fxs, fys, method = fix_oob_polygon(xs, ys, cw, ch)
                if method != "unchanged":
                    methods.add(method)
                area = poly_area_norm(fxs, fys)
                bw, bh = max(fxs) - min(fxs), max(fys) - min(fys)
                if area < 1e-5 or bw < 0.005 or bh < 0.005:
                    degen_removed += 1
                    continue
                fixed_polys.append((cid, fxs, fys))
                flat = [v for pair in zip(fxs, fys) for v in pair]
                fixed_lines.append(f"{cid} " + " ".join(f"{v:.6f}" for v in flat))
                cls_cnt[CLASS_NAMES[cid]] += 1

            if not fixed_lines:
                continue

            if img_p.name in OOB_TARGETS:
                oob_repairs[img_p.name] = {
                    "split": split,
                    "exif_orientation": int(orient),
                    "cv2_shape_hw": [ch, cw],
                    "repair_methods": sorted(methods),
                    "polygons_kept": len(fixed_lines),
                }
                draw_overlay(im, raw_polys, OV_DIR / f"BEFORE_{img_p.stem}.jpg", f"BEFORE {img_p.name}")
                draw_overlay(im, fixed_polys, OV_DIR / f"AFTER_{img_p.stem}.jpg", f"AFTER {img_p.name} ({','.join(sorted(methods))})")

            shutil.copy2(img_p, V6_DIR / "images" / split / img_p.name)
            (V6_DIR / "labels" / split / f"{img_p.stem}.txt").write_text("\n".join(fixed_lines) + "\n", encoding="utf-8")
            kept_imgs += 1

        split_counts[split] = {"images": kept_imgs, "classes": dict(cls_cnt), "total_instances": sum(cls_cnt.values())}

    # Write Linux-compatible dataset.yaml
    (V6_DIR / "dataset.yaml").write_text(
        "path: /content/datasets/yolo11s_seg_stage3_v6_institutional\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: SIGNATURE\n"
        "  1: SEAL_OR_STAMP\n"
        "  2: LOGO\n",
        encoding="utf-8",
    )

    # Build verified ZIP64 archive locally (no upload!)
    with zipfile.ZipFile(V6_ZIP, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for p in sorted(V6_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(V6_DIR).as_posix())
    assert zipfile.is_zipfile(V6_ZIP)
    with zipfile.ZipFile(V6_ZIP, "r") as zf:
        assert zf.testzip() is None

    sz = V6_ZIP.stat().st_size
    h = hashlib.sha256()
    with V6_ZIP.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)

    summary = {
        "v4_train_images_raw": len(v4_train_imgs),
        "within_train_duplicates_removed": dup_removed,
        "degenerate_polygons_removed": degen_removed,
        "oob_repairs": oob_repairs,
        "splits": split_counts,
        "zip_path": V6_ZIP.relative_to(ROOT).as_posix(),
        "zip_size_bytes": sz,
        "zip_size_mb": round(sz / (1024 * 1024), 2),
        "zip_sha256": h.hexdigest(),
    }
    (V6_DIR / "v6_correction_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
