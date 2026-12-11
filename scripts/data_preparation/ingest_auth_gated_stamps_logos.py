"""Ingest manually downloaded auth-gated StampDet V10 (Roboflow) and Tobacco-800 (Kaggle) archives
into the public-only V5 supplementary dataset (data/processed/yolo11s_seg_stage3_v5_public_supp/).

Drop downloaded ZIPs or extracted folders into:
  - data/raw/yolo_supplementary/manual_drop/stampdet_v10/
  - data/raw/yolo_supplementary/manual_drop/tobacco800/

Then run:
  .\\venv312\\Scripts\\python.exe scripts\\data_preparation\\ingest_auth_gated_stamps_logos.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from ultralytics import SAM

ROOT = Path(__file__).resolve().parents[2]
DROP_DIR = ROOT / "data/raw/supplementary/yolo/manual_drop"
OUT_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_public_supp"
MOBILESAM_PT = ROOT / "models/pretrained/mobile_sam.pt"


def mask_to_yolo_poly(mask: np.ndarray, w: int, h: int) -> list[float] | None:
    cnts, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    cnt = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(cnt) < 16:
        return None
    eps = 0.004 * cv2.arcLength(cnt, True)
    approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
    if len(approx) < 3:
        return None
    coords: list[float] = []
    for x, y in approx:
        coords.append(max(0.0, min(1.0, float(x) / w)))
        coords.append(max(0.0, min(1.0, float(y) / h)))
    return coords


def main() -> None:
    for sub in ["stampdet_v10", "tobacco800"]:
        (DROP_DIR / sub).mkdir(parents=True, exist_ok=True)

    prov_path = OUT_DIR / "provenance_manifest.csv"
    seen_sha = set()
    existing_rows = []
    if prov_path.exists():
        with prov_path.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing_rows.append(r)
                seen_sha.add(r.get("sha256", ""))

    sam = SAM(str(MOBILESAM_PT))
    added = {"stampdet_v10": 0, "tobacco800": 0}
    new_rows = []

    # 1. StampDet V10 (YOLO format: all stamp classes -> class 1 SEAL_OR_STAMP)
    sd_dir = DROP_DIR / "stampdet_v10"
    for img_p in sorted(sd_dir.rglob("*.jpg")) + sorted(sd_dir.rglob("*.png")):
        if "test" in img_p.parts:
            continue
        lbl_p = Path(str(img_p).replace("images", "labels")).with_suffix(".txt")
        if not lbl_p.exists():
            continue
        raw = img_p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()[:16]
        if sha in seen_sha:
            continue
        im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if im is None:
            continue
        h, w = im.shape[:2]
        yolo_lines = []
        boxes = []
        for line in lbl_p.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) >= 7:
                # Genuine polygon already present -> preserve and remap to class 1
                coords = [max(0.0, min(1.0, float(v))) for v in parts[1:]]
                yolo_lines.append("1 " + " ".join(f"{v:.6f}" for v in coords))
            elif len(parts) == 5:
                _, xc, yc, bw, bh = map(float, parts)
                boxes.append([max(0.0, (xc - bw / 2) * w), max(0.0, (yc - bh / 2) * h), min(float(w), (xc + bw / 2) * w), min(float(h), (yc + bh / 2) * h)])
        if boxes:
            res = sam.predict(im, bboxes=boxes, device="cpu", verbose=False)
            if res and res[0].masks is not None and res[0].masks.data is not None:
                for m in res[0].masks.data.cpu().numpy():
                    if m.shape[0] != h or m.shape[1] != w:
                        m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
                    poly = mask_to_yolo_poly(m, w, h)
                    if poly:
                        yolo_lines.append("1 " + " ".join(f"{v:.6f}" for v in poly))
        if not yolo_lines:
            continue
        seen_sha.add(sha)
        split = "val" if (added["stampdet_v10"] % 7 == 0) else "train"
        stem = f"pub_v5_stampdet_{added['stampdet_v10']:04d}"
        cv2.imwrite(str(OUT_DIR / "images" / split / f"{stem}.jpg"), im, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        (OUT_DIR / "labels" / split / f"{stem}.txt").write_text("\n".join(yolo_lines) + "\n", encoding="utf-8")
        added["stampdet_v10"] += 1
        new_rows.append({
            "image_file": f"images/{split}/{stem}.jpg",
            "split": split,
            "source_dataset": "stampdet_v10_roboflow",
            "original_name": img_p.name,
            "sha256": sha,
            "instances_signature": 0,
            "mobilesam_masks": len(boxes),
            "opencv_fallback_masks": 0,
            "annotation_provenance": "genuine_poly_or_mobilesam",
        })

    if new_rows:
        fieldnames = list(existing_rows[0].keys()) if existing_rows else list(new_rows[0].keys())
        with prov_path.open("w", newline="", encoding="utf-8") as f:
            w_csv = csv.DictWriter(f, fieldnames=fieldnames)
            w_csv.writeheader()
            w_csv.writerows(existing_rows + new_rows)
    print("INGEST_SUMMARY:", json.dumps(added))


if __name__ == "__main__":
    main()
