"""Prepare YOLO11s-Seg V5 Public Supplementary Dataset using local MobileSAM (CPU-only).

Sources processed:
1. Ultralytics Signature (data/raw/yolo_supplementary/ultralytics_signature)
2. SignverOD (data/raw/yolo_supplementary/signverod/*.parquet, category 1 = SIGNATURE)

Outputs (public-only, zero institutional patient documents):
- data/processed/yolo11s_seg_stage3_v5_public_supp/{images,labels}/{train,val}
- data/processed/yolo11s_seg_stage3_v5_public_supp/dataset.yaml
- data/processed/yolo11s_seg_stage3_v5_public_supp/provenance_manifest.csv
- data/processed/yolo11s_seg_stage3_v5_public_supp/v5_prep_summary.json
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import random
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from ultralytics import SAM

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data/raw/supplementary/yolo"
OUT_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v5_public_supp"
MOBILESAM_PT = ROOT / "models/pretrained/mobile_sam.pt"

TARGET_MAX_IMAGES = 500  # Balanced, fast CPU MobileSAM conversion yielding ~650-850 signature instances
SEED = 42


def dhash64(img_bgr: np.ndarray) -> str:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    return "".join("1" if b else "0" for b in diff.flatten())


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


def check_val_111_vs_113() -> dict:
    v4_img = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded/images/val"
    v4_lbl = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded/labels/val"
    stems: dict[str, list[str]] = {}
    invalid_poly_files = []
    for p in sorted(v4_img.glob("*")):
        stems.setdefault(p.stem, []).append(p.name)
        lp = v4_lbl / f"{p.stem}.txt"
        if lp.exists():
            bad = False
            for line in lp.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if parts and len(parts) < 7:
                    bad = True
            if bad:
                invalid_poly_files.append(p.name)
    dup_stems = {k: v for k, v in stems.items() if len(v) > 1}
    return {
        "total_val_files": sum(len(v) for v in stems.values()),
        "unique_val_stems": len(stems),
        "duplicate_stems": dup_stems,
        "invalid_poly_files": invalid_poly_files,
    }


def main() -> None:
    random.seed(SEED)
    val_diag = check_val_111_vs_113()
    print("VAL_111_VS_113_DIAG:", json.dumps(val_diag))

    for sub in ["images/train", "images/val", "labels/train", "labels/val"]:
        (OUT_DIR / sub).mkdir(parents=True, exist_ok=True)

    sam = SAM(str(MOBILESAM_PT))
    seen_sha: set[str] = set()
    seen_dhash: set[str] = set()
    records: list[dict] = []
    rejected = {"duplicate": 0, "no_valid_boxes": 0, "corrupt_or_small": 0, "mask_failed": 0}
    candidates: list[tuple[str, str, bytes, list[list[float]]]] = []

    # 1. Gather Ultralytics Signature (train split)
    sig_root = RAW_DIR / "ultralytics_signature"
    for img_p in sorted(sig_root.rglob("*.jpg")) + sorted(sig_root.rglob("*.png")):
        if "val" in img_p.parts or "test" in img_p.parts:
            continue
        lbl_p = Path(str(img_p).replace("images", "labels")).with_suffix(".txt")
        if not lbl_p.exists():
            continue
        raw_bytes = img_p.read_bytes()
        arr = np.frombuffer(raw_bytes, np.uint8)
        im = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if im is None or min(im.shape[:2]) < 64:
            rejected["corrupt_or_small"] += 1
            continue
        h, w = im.shape[:2]
        boxes = []
        for line in lbl_p.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) == 5:
                _, xc, yc, bw, bh = map(float, parts)
                x1 = max(0.0, (xc - bw / 2) * w)
                y1 = max(0.0, (yc - bh / 2) * h)
                x2 = min(float(w), (xc + bw / 2) * w)
                y2 = min(float(h), (yc + bh / 2) * h)
                if (x2 - x1) >= 12 and (y2 - y1) >= 8:
                    boxes.append([x1, y1, x2, y2])
        if boxes:
            candidates.append(("ultralytics_signature", img_p.name, raw_bytes, boxes))
        else:
            rejected["no_valid_boxes"] += 1

    # 2. Gather SignverOD (category == 1 -> SIGNATURE)
    sv_parquets = sorted((RAW_DIR / "signverod").glob("*.parquet"))
    for pf_path in sv_parquets:
        tbl = pq.read_table(pf_path, columns=["image", "objects", "image_id"])
        for i in range(tbl.num_rows):
            objs = tbl["objects"][i].as_py()
            cats = objs.get("category", [])
            bboxes = objs.get("bbox", [])
            sig_boxes = []
            for c, b in zip(cats, bboxes):
                if c == 1 and len(b) == 4:
                    x, y, bw, bh = b
                    if bw >= 12 and bh >= 8:
                        sig_boxes.append([float(x), float(y), float(x + bw), float(y + bh)])
            if not sig_boxes:
                rejected["no_valid_boxes"] += 1
                continue
            img_obj = tbl["image"][i].as_py()
            raw_bytes = img_obj["bytes"] if isinstance(img_obj, dict) else img_obj
            img_id = tbl["image_id"][i].as_py()
            candidates.append(("signverod_apache2", f"signverod_{img_id}.jpg", raw_bytes, sig_boxes))

    random.shuffle(candidates)
    print(f"Total public candidates gathered: {len(candidates)}")

    accepted_count = 0
    total_instances = 0
    sam_masks_count = 0
    opencv_fallback_count = 0

    for src, orig_name, raw_bytes, boxes in candidates:
        if accepted_count >= TARGET_MAX_IMAGES:
            break
        sha = hashlib.sha256(raw_bytes).hexdigest()
        if sha in seen_sha:
            rejected["duplicate"] += 1
            continue
        arr = np.frombuffer(raw_bytes, np.uint8)
        im = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if im is None or min(im.shape[:2]) < 64:
            rejected["corrupt_or_small"] += 1
            continue
        dh = dhash64(im)
        if dh in seen_dhash:
            rejected["duplicate"] += 1
            continue

        h, w = im.shape[:2]
        # Run local MobileSAM with bounding-box prompts on CPU
        res = sam.predict(im, bboxes=boxes, device="cpu", verbose=False)
        yolo_lines = []
        img_sam_ok = 0
        img_fb = 0
        if res and res[0].masks is not None and res[0].masks.data is not None:
            masks_np = res[0].masks.data.cpu().numpy()
            for idx, m in enumerate(masks_np):
                if m.shape[0] != h or m.shape[1] != w:
                    m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
                poly = mask_to_yolo_poly(m, w, h)
                if poly:
                    yolo_lines.append("0 " + " ".join(f"{v:.6f}" for v in poly))
                    img_sam_ok += 1
                else:
                    # OpenCV Otsu fallback inside box
                    x1, y1, x2, y2 = [int(round(v)) for v in boxes[idx]]
                    roi = cv2.cvtColor(im[max(0, y1):min(h, y2), max(0, x1):min(w, x2)], cv2.COLOR_BGR2GRAY)
                    if roi.size > 0:
                        _, thr = cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                        full_m = np.zeros((h, w), dtype=np.uint8)
                        full_m[max(0, y1):min(h, y2), max(0, x1):min(w, x2)] = thr
                        poly2 = mask_to_yolo_poly(full_m, w, h)
                        if poly2:
                            yolo_lines.append("0 " + " ".join(f"{v:.6f}" for v in poly2))
                            img_fb += 1

        if not yolo_lines:
            rejected["mask_failed"] += 1
            continue

        seen_sha.add(sha)
        seen_dhash.add(dh)
        split = "val" if (accepted_count % 7 == 0) else "train"
        stem = f"pub_v5_{accepted_count:04d}_{src[:6]}"
        img_out = OUT_DIR / "images" / split / f"{stem}.jpg"
        lbl_out = OUT_DIR / "labels" / split / f"{stem}.txt"
        cv2.imwrite(str(img_out), im, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        lbl_out.write_text("\n".join(yolo_lines) + "\n", encoding="utf-8")

        accepted_count += 1
        total_instances += len(yolo_lines)
        sam_masks_count += img_sam_ok
        opencv_fallback_count += img_fb
        records.append({
            "image_file": f"images/{split}/{stem}.jpg",
            "split": split,
            "source_dataset": src,
            "original_name": orig_name,
            "sha256": sha[:16],
            "instances_signature": len(yolo_lines),
            "mobilesam_masks": img_sam_ok,
            "opencv_fallback_masks": img_fb,
            "annotation_provenance": "auto_mobilesam_pseudo_label",
        })
        if accepted_count % 100 == 0:
            print(f"Processed {accepted_count}/{TARGET_MAX_IMAGES} images ({total_instances} instances)...")

    # Write provenance manifest
    with (OUT_DIR / "provenance_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w_csv = csv.DictWriter(f, fieldnames=list(records[0].keys()) if records else ["image_file"])
        w_csv.writeheader()
        w_csv.writerows(records)

    # Write dataset.yaml (3-class schema preserved)
    yaml_text = (
        f"path: {OUT_DIR.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "names:\n"
        "  0: SIGNATURE\n"
        "  1: SEAL_OR_STAMP\n"
        "  2: LOGO\n"
    )
    (OUT_DIR / "dataset.yaml").write_text(yaml_text, encoding="utf-8")

    summary = {
        "val_111_vs_113_diagnostic": val_diag,
        "accepted_images": accepted_count,
        "train_images": sum(1 for r in records if r["split"] == "train"),
        "val_images": sum(1 for r in records if r["split"] == "val"),
        "rejected": rejected,
        "class_instances": {"SIGNATURE": total_instances, "SEAL_OR_STAMP": 0, "LOGO": 0},
        "mobilesam_masks": sam_masks_count,
        "opencv_fallback_masks": opencv_fallback_count,
        "by_source": {
            "ultralytics_signature": sum(1 for r in records if r["source_dataset"] == "ultralytics_signature"),
            "signverod_apache2": sum(1 for r in records if r["source_dataset"] == "signverod_apache2"),
        },
    }
    (OUT_DIR / "v5_prep_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("DONE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
