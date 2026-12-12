"""Fix StaVer disconnected-ink contour fragmentation and build the local combined V5 dataset
(data/processed/yolo11s_seg_stage3_v5_combined/) preserving all institutional val (113) & test (104) splits.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
V4_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded"
PUB_SIG_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_public_supp"
STAVER_RAW = ROOT / "data/raw/supplementary/yolo/staver_hf"
OUT_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_combined"


def extract_coherent_stamps(mask_bgr: np.ndarray, w: int, h: int) -> list[list[float]]:
    gray = cv2.cvtColor(mask_bgr, cv2.COLOR_BGR2GRAY) if mask_bgr.ndim == 3 else mask_bgr
    fg = (gray < 127).astype(np.uint8) * 255 if np.mean(gray > 127) > 0.5 else (gray > 127).astype(np.uint8) * 255
    # Dilate/close with larger kernel (~2.5% of image width, min 35px) so disconnected ink inside one stamp merges
    k = max(35, int(min(w, h) * 0.025) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polys: list[list[float]] = []
    for cnt in cnts:
        if cv2.contourArea(cnt) < 400:
            continue
        eps = 0.005 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
        if len(approx) < 3:
            continue
        coords: list[float] = []
        for x, y in approx:
            coords.append(max(0.0, min(1.0, float(x) / w)))
            coords.append(max(0.0, min(1.0, float(y) / h)))
        polys.append(coords)
    return polys


def count_classes(lbl_dir: Path) -> dict[str, int]:
    c = {"SIGNATURE": 0, "SEAL_OR_STAMP": 0, "LOGO": 0}
    names = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
    for lp in lbl_dir.glob("*.txt"):
        for line in lp.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if parts and parts[0].isdigit():
                idx = int(parts[0])
                if 0 <= idx < 3:
                    c[names[idx]] += 1
    return c


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    for sub in ["images/train", "images/val", "images/test", "labels/train", "labels/val", "labels/test"]:
        (OUT_DIR / sub).mkdir(parents=True, exist_ok=True)

    seen_sha: set[str] = set()
    prov_rows = []

    # 1. Copy preserved institutional val (113) and locked test (104) first (leakage barrier)
    for split in ["val", "test"]:
        for img_p in sorted((V4_DIR / "images" / split).glob("*")):
            lbl_p = V4_DIR / "labels" / split / f"{img_p.stem}.txt"
            if not lbl_p.exists():
                continue
            sha = hashlib.sha256(img_p.read_bytes()).hexdigest()[:16]
            seen_sha.add(sha)
            shutil.copy2(img_p, OUT_DIR / "images" / split / img_p.name)
            shutil.copy2(lbl_p, OUT_DIR / "labels" / split / lbl_p.name)
            prov_rows.append({"split": split, "file": img_p.name, "source": "ofphil_institutional_v4", "sha256": sha})

    # 2. Copy primary OFPHIL train (744)
    for img_p in sorted((V4_DIR / "images/train").glob("*")):
        lbl_p = V4_DIR / "labels/train" / f"{img_p.stem}.txt"
        if not lbl_p.exists():
            continue
        sha = hashlib.sha256(img_p.read_bytes()).hexdigest()[:16]
        if sha in seen_sha:
            continue
        seen_sha.add(sha)
        shutil.copy2(img_p, OUT_DIR / "images/train" / img_p.name)
        shutil.copy2(lbl_p, OUT_DIR / "labels/train" / lbl_p.name)
        prov_rows.append({"split": "train", "file": img_p.name, "source": "ofphil_institutional_v4", "sha256": sha})

    # 3. Copy public Signature supplementary images (all 500 -> train only, keeping val/test 100% institutional)
    for sub in ["train", "val"]:
        for img_p in sorted((PUB_SIG_DIR / "images" / sub).glob("pub_v5_*")):
            if "staver" in img_p.name:
                continue
            lbl_p = PUB_SIG_DIR / "labels" / sub / f"{img_p.stem}.txt"
            if not lbl_p.exists():
                continue
            sha = hashlib.sha256(img_p.read_bytes()).hexdigest()[:16]
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            shutil.copy2(img_p, OUT_DIR / "images/train" / img_p.name)
            shutil.copy2(lbl_p, OUT_DIR / "labels/train" / lbl_p.name)
            prov_rows.append({"split": "train", "file": img_p.name, "source": "public_signature_supp", "sha256": sha})

    # 4. Re-extract StaVer with coherent stamp merging -> train only
    staver_imgs = 0
    staver_stamps = 0
    for pf in sorted(STAVER_RAW.glob("*.parquet")):
        tbl = pq.read_table(pf, columns=["image", "label"])
        for i in range(tbl.num_rows):
            img_obj = tbl["image"][i].as_py()
            lbl_obj = tbl["label"][i].as_py()
            raw_img = img_obj["bytes"] if isinstance(img_obj, dict) else img_obj
            raw_lbl = lbl_obj["bytes"] if isinstance(lbl_obj, dict) else lbl_obj
            sha = hashlib.sha256(raw_img).hexdigest()[:16]
            if sha in seen_sha:
                continue
            im = cv2.imdecode(np.frombuffer(raw_img, np.uint8), cv2.IMREAD_COLOR)
            mk = cv2.imdecode(np.frombuffer(raw_lbl, np.uint8), cv2.IMREAD_COLOR)
            if im is None or mk is None:
                continue
            h, w = im.shape[:2]
            if mk.shape[0] != h or mk.shape[1] != w:
                mk = cv2.resize(mk, (w, h), interpolation=cv2.INTER_NEAREST)
            polys = extract_coherent_stamps(mk, w, h)
            if not polys:
                continue
            seen_sha.add(sha)
            stem = f"pub_v5_staver_coherent_{staver_imgs:04d}"
            cv2.imwrite(str(OUT_DIR / "images/train" / f"{stem}.jpg"), im, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
            (OUT_DIR / "labels/train" / f"{stem}.txt").write_text("\n".join("1 " + " ".join(f"{v:.6f}" for v in p) for p in polys) + "\n", encoding="utf-8")
            staver_imgs += 1
            staver_stamps += len(polys)
            prov_rows.append({"split": "train", "file": f"{stem}.jpg", "source": "staver_coherent_mask", "sha256": sha})

    # Write Linux-compatible dataset.yaml
    (OUT_DIR / "dataset.yaml").write_text(
        "path: /content/datasets/yolo11s_seg_v5_combined\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: SIGNATURE\n"
        "  1: SEAL_OR_STAMP\n"
        "  2: LOGO\n",
        encoding="utf-8",
    )
    with (OUT_DIR / "provenance_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w_csv = csv.DictWriter(f, fieldnames=["split", "file", "source", "sha256"])
        w_csv.writeheader()
        w_csv.writerows(prov_rows)

    summary = {
        "staver_coherent_images": staver_imgs,
        "staver_coherent_stamps": staver_stamps,
        "avg_stamps_per_staver_doc": round(staver_stamps / max(1, staver_imgs), 2),
        "splits": {
            s: {
                "images": len(list((OUT_DIR / "images" / s).glob("*"))),
                "classes": count_classes(OUT_DIR / "labels" / s),
            }
            for s in ["train", "val", "test"]
        },
    }
    (OUT_DIR / "v5_combined_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
