"""Convert StaVer genuine ground-truth stamp pixel masks (adambozson/StaVer Parquet)
into YOLO segmentation polygons (class 1: SEAL_OR_STAMP) and append to
data/processed/yolo11s_seg_stage3_v5_public_supp/ (preserving all 500 signature images).
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
STAVER_DIR = ROOT / "data/raw/supplementary/yolo/staver_hf"
OUT_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_public_supp"


def dhash64(img_bgr: np.ndarray) -> str:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    return "".join("1" if b else "0" for b in diff.flatten())


def extract_stamp_polys(mask_bgr: np.ndarray, w: int, h: int) -> list[list[float]]:
    # StaVer masks have non-black (or non-zero) foreground pixels for stamps
    gray = cv2.cvtColor(mask_bgr, cv2.COLOR_BGR2GRAY) if mask_bgr.ndim == 3 else mask_bgr
    # Determine foreground polarity: if majority is white (>127), invert so stamp is white (255)
    if np.mean(gray > 127) > 0.5:
        fg = (gray < 127).astype(np.uint8) * 255
    else:
        fg = (gray > 127).astype(np.uint8) * 255
    # Merge nearby stamp fragments slightly to form coherent stamp instances
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polys: list[list[float]] = []
    for cnt in cnts:
        if cv2.contourArea(cnt) < 100:
            continue
        eps = 0.004 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
        if len(approx) < 3:
            continue
        coords: list[float] = []
        for x, y in approx:
            coords.append(max(0.0, min(1.0, float(x) / w)))
            coords.append(max(0.0, min(1.0, float(y) / h)))
        polys.append(coords)
    return polys


def main() -> None:
    prov_path = OUT_DIR / "provenance_manifest.csv"
    existing_rows = []
    seen_sha = set()
    if prov_path.exists():
        with prov_path.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing_rows.append(r)
                seen_sha.add(r.get("sha256", ""))

    seen_dhash: set[str] = set()
    added_imgs = 0
    added_stamps = 0
    rejected = {"duplicate": 0, "no_stamp_mask": 0, "corrupt": 0}
    new_rows = []

    for pf in sorted(STAVER_DIR.glob("*.parquet")):
        tbl = pq.read_table(pf, columns=["image", "label"])
        for i in range(tbl.num_rows):
            img_obj = tbl["image"][i].as_py()
            lbl_obj = tbl["label"][i].as_py()
            raw_img = img_obj["bytes"] if isinstance(img_obj, dict) else img_obj
            raw_lbl = lbl_obj["bytes"] if isinstance(lbl_obj, dict) else lbl_obj
            sha = hashlib.sha256(raw_img).hexdigest()[:16]
            if sha in seen_sha:
                rejected["duplicate"] += 1
                continue
            im = cv2.imdecode(np.frombuffer(raw_img, np.uint8), cv2.IMREAD_COLOR)
            mk = cv2.imdecode(np.frombuffer(raw_lbl, np.uint8), cv2.IMREAD_COLOR)
            if im is None or mk is None:
                rejected["corrupt"] += 1
                continue
            dh = dhash64(im)
            if dh in seen_dhash:
                rejected["duplicate"] += 1
                continue
            h, w = im.shape[:2]
            if mk.shape[0] != h or mk.shape[1] != w:
                mk = cv2.resize(mk, (w, h), interpolation=cv2.INTER_NEAREST)
            polys = extract_stamp_polys(mk, w, h)
            if not polys:
                rejected["no_stamp_mask"] += 1
                continue

            seen_sha.add(sha)
            seen_dhash.add(dh)
            split = "val" if (added_imgs % 7 == 0) else "train"
            stem = f"pub_v5_staver_{added_imgs:04d}"
            cv2.imwrite(str(OUT_DIR / "images" / split / f"{stem}.jpg"), im, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
            yolo_lines = ["1 " + " ".join(f"{v:.6f}" for v in p) for p in polys]
            (OUT_DIR / "labels" / split / f"{stem}.txt").write_text("\n".join(yolo_lines) + "\n", encoding="utf-8")

            added_imgs += 1
            added_stamps += len(polys)
            new_rows.append({
                "image_file": f"images/{split}/{stem}.jpg",
                "split": split,
                "source_dataset": "staver_hf_genuine_mask",
                "original_name": f"{pf.name}#row{i}",
                "sha256": sha,
                "instances_signature": 0,
                "mobilesam_masks": 0,
                "opencv_fallback_masks": 0,
                "annotation_provenance": "genuine_staver_pixel_mask",
            })

    # Update provenance_manifest.csv
    fieldnames = list(existing_rows[0].keys()) if existing_rows else list(new_rows[0].keys())
    with prov_path.open("w", newline="", encoding="utf-8") as f:
        w_csv = csv.DictWriter(f, fieldnames=fieldnames)
        w_csv.writeheader()
        w_csv.writerows(existing_rows + new_rows)

    # Update v5_prep_summary.json
    sum_path = OUT_DIR / "v5_prep_summary.json"
    summary = json.loads(sum_path.read_text(encoding="utf-8")) if sum_path.exists() else {}
    summary["accepted_images"] = summary.get("accepted_images", 0) + added_imgs
    summary["train_images"] = summary.get("train_images", 0) + sum(1 for r in new_rows if r["split"] == "train")
    summary["val_images"] = summary.get("val_images", 0) + sum(1 for r in new_rows if r["split"] == "val")
    summary.setdefault("class_instances", {})["SEAL_OR_STAMP"] = added_stamps
    summary["genuine_staver_masks"] = added_stamps
    summary.setdefault("by_source", {})["staver_hf_genuine_mask"] = added_imgs
    summary["staver_rejected"] = rejected
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"STAVER ADDED: {added_imgs} images, {added_stamps} SEAL_OR_STAMP genuine masks, rejected={rejected}")


if __name__ == "__main__":
    main()
