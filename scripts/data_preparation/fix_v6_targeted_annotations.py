"""Targeted CPU-only MobileSAM annotation correction for YOLO11s-Seg V6 Institutional.

1. Replaces degenerate edge lines in elec_a_025.jpg (MERALCO logo) & med_a_085.jpg (physician signature).
2. Recovers missing visible objects in ind_a_041.jpg (top-left logo, bottom-right sig/stamp) & ind_a_009.jpg (specimen sig, top-left logo).
3. Refines suspected boxy signature masks (fill_ratio > 0.96) in V6 train via MobileSAM inside their existing boxes.
4. Generates visual verification overlays & checks cross-split dHash Hamming distance (<= 4 bits).
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from ultralytics import SAM

ROOT = Path(__file__).resolve().parents[2]
V6 = ROOT / "data/processed/yolo11s_seg_stage3_v6_institutional"
OV = ROOT / "reports/pipeline_1/stage_03_element_localization/v6_before_after_overlays"
OV.mkdir(parents=True, exist_ok=True)
SAM_PT = ROOT / "models/pretrained/mobile_sam.pt"

NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
COLORS = {0: (0, 200, 0), 1: (0, 140, 255), 2: (255, 80, 80)}


def mask_to_poly(mask: np.ndarray, w: int, h: int) -> list[float] | None:
    cnts, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    cnt = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(cnt) < 25:
        return None
    eps = 0.004 * cv2.arcLength(cnt, True)
    approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
    if len(approx) < 3:
        return None
    out: list[float] = []
    for x, y in approx:
        out.append(max(0.0, min(1.0, float(x) / w)))
        out.append(max(0.0, min(1.0, float(y) / h)))
    return out


def segment_boxes(sam: SAM, im: np.ndarray, norm_boxes: list[tuple[int, list[float]]]) -> list[str]:
    h, w = im.shape[:2]
    px_boxes = [[b[0] * w, b[1] * h, b[2] * w, b[3] * h] for _, b in norm_boxes]
    res = sam.predict(im, bboxes=px_boxes, device="cpu", verbose=False)
    lines = []
    if res and res[0].masks is not None and res[0].masks.data is not None:
        masks = res[0].masks.data.cpu().numpy()
        for (cid, _), m in zip(norm_boxes, masks):
            if m.shape[0] != h or m.shape[1] != w:
                m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
            poly = mask_to_poly(m, w, h)
            if poly:
                lines.append(f"{cid} " + " ".join(f"{v:.6f}" for v in poly))
    return lines


def save_overlay(im: np.ndarray, lbl_path: Path, out_path: Path) -> None:
    vis = im.copy()
    h, w = vis.shape[:2]
    for line in lbl_path.read_text(encoding="utf-8").splitlines():
        p = line.strip().split()
        if len(p) < 7:
            continue
        cid = int(float(p[0]))
        c = [float(v) for v in p[1:]]
        pts = np.array(list(zip([x * w for x in c[0::2]], [y * h for y in c[1::2]])), dtype=np.int32)
        cv2.polylines(vis, [pts], True, COLORS[cid], 4)
    sc = min(1.0, 960.0 / max(h, w))
    if sc < 1.0:
        vis = cv2.resize(vis, (int(w * sc), int(h * sc)))
    cv2.imwrite(str(out_path), vis, [int(cv2.IMWRITE_JPEG_QUALITY), 88])


def poly_fill_ratio(coords: list[float]) -> tuple[float, list[float]]:
    xs, ys = coords[0::2], coords[1::2]
    x, y = np.array(xs), np.array(ys)
    area = float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
    bbox = [min(xs), min(ys), max(xs), max(ys)]
    barea = max(1e-9, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))
    return area / barea, bbox


def dhash_int(im: np.ndarray) -> int:
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    r = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (r[:, 1:] > r[:, :-1]).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return val


def main() -> None:
    sam = SAM(str(SAM_PT))

    # 1. Replace degenerate edge lines in elec_a_025.jpg (val) & med_a_085.jpg (val)
    targets_replace = {
        ("val", "elec_a_025.jpg"): [(2, [0.74, 0.11, 0.86, 0.17])],
        ("val", "med_a_085.jpg"): [(0, [0.56, 0.59, 0.63, 0.64])],
    }
    for (split, fn), boxes in targets_replace.items():
        im = cv2.imread(str(V6 / "images" / split / fn))
        lp = V6 / "labels" / split / (Path(fn).stem + ".txt")
        new_lines = segment_boxes(sam, im, boxes)
        if new_lines:
            lp.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
            save_overlay(im, lp, OV / f"FIXED_{Path(fn).stem}.jpg")
            print(f"FIXED {split}/{fn}: {len(new_lines)} MobileSAM polygons")

    # 2. Recover missing visible objects in ind_a_041.jpg (train) & ind_a_009.jpg (test)
    targets_append = {
        ("train", "ind_a_041.jpg"): [(2, [0.09, 0.11, 0.29, 0.21]), (0, [0.53, 0.54, 0.73, 0.59]), (1, [0.54, 0.52, 0.78, 0.65])],
        ("test", "ind_a_009.jpg"): [(0, [0.27, 0.43, 0.44, 0.48]), (2, [0.07, 0.18, 0.29, 0.23])],
    }
    for (split, fn), boxes in targets_append.items():
        im = cv2.imread(str(V6 / "images" / split / fn))
        lp = V6 / "labels" / split / (Path(fn).stem + ".txt")
        existing = [l.strip() for l in lp.read_text(encoding="utf-8").splitlines() if l.strip()]
        added = segment_boxes(sam, im, boxes)
        lp.write_text("\n".join(existing + added) + "\n", encoding="utf-8")
        save_overlay(im, lp, OV / f"FIXED_{Path(fn).stem}.jpg")
        print(f"RECOVERED {split}/{fn}: {len(existing)} existing + {len(added)} new = {len(existing)+len(added)}")

    # 3. Refine suspected boxy signature masks (fill_ratio > 0.96) in V6 train
    boxy_refined = 0
    for lp in sorted((V6 / "labels/train").glob("*.txt")):
        lines = [l.strip() for l in lp.read_text(encoding="utf-8").splitlines() if l.strip()]
        changed = False
        new_lines = []
        im = None
        for l in lines:
            p = l.split()
            cid = int(float(p[0]))
            coords = [float(v) for v in p[1:]]
            fr, bbox = poly_fill_ratio(coords)
            if cid == 0 and fr > 0.96:
                if im is None:
                    matches = list((V6 / "images/train").glob(f"{lp.stem}.*"))
                    im = cv2.imread(str(matches[0])) if matches else None
                if im is not None:
                    seg = segment_boxes(sam, im, [(0, bbox)])
                    if seg:
                        new_lines.append(seg[0])
                        boxy_refined += 1
                        changed = True
                        continue
            new_lines.append(l)
        if changed:
            lp.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"BOXY_SIGNATURE_MASKS_REFINED: {boxy_refined}")

    # 4. Near-duplicate dHash Hamming distance (<= 4 bits) across splits + final counts
    hashes: dict[str, list[tuple[str, int]]] = {"train": [], "val": [], "test": []}
    final_counts = {}
    for s in ["train", "val", "test"]:
        cnt = Counter()
        for img_p in sorted((V6 / "images" / s).glob("*")):
            im = cv2.imread(str(img_p))
            if im is not None:
                hashes[s].append((img_p.name, dhash_int(im)))
        for lp in (V6 / "labels" / s).glob("*.txt"):
            for l in lp.read_text(encoding="utf-8").splitlines():
                p = l.strip().split()
                if p:
                    cnt[NAMES[int(float(p[0]))]] += 1
        final_counts[s] = {"images": len(hashes[s]), "classes": dict(cnt), "total": sum(cnt.values())}

    near_dups = {}
    for a, b in [("train", "val"), ("train", "test"), ("val", "test")]:
        pairs = []
        for na, ha in hashes[a]:
            for nb, hb in hashes[b]:
                if (ha ^ hb).bit_count() <= 4:
                    pairs.append((na, nb, (ha ^ hb).bit_count()))
        near_dups[f"{a}_{b}"] = len(pairs)

    print("FINAL_V6_COUNTS:", json.dumps(final_counts, indent=2))
    print("NEAR_DUP_HAMMING_LE4:", json.dumps(near_dups))


if __name__ == "__main__":
    main()
