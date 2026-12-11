"""Build versioned YOLO11s-Seg v4 dataset using local YOLO11s + MobileSAM polygon generation.

- Preserves all original images, annotations, and checkpoints.
- Locks existing val (113) and test (104) splits from yolo11s_seg_stage3_v2_final (no borrowing).
- Reuses existing bounding boxes from stage3_yolo11s_v1 as SAM prompts for existing train/val/test.
- Runs local YOLO11s detector + MobileSAM on deduplicated unannotated raw images (train only).
- Enforces exact SHA-256, perceptual dHash (Hamming <= 6), and normalized source-stem leakage prevention.
- Generates annotation_provenance.csv, human_review_queue.csv, dataset_summary.json, and visual previews.
- NEVER runs training or updates any model weights.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from PIL import Image
from ultralytics import SAM, YOLO

ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / "data/raw/supporting document/physical"
EXISTING_BBOX_DIR = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
EXISTING_SEG_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v2_final"
YOLO_WEIGHTS = ROOT / "models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt"
OUT_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded"

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
CLASS_COLORS = {0: (255, 80, 80), 1: (40, 200, 80), 2: (60, 140, 255)}  # BGR
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(path: Path, hash_size: int = 8) -> int:
    with Image.open(path) as im:
        g = im.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        arr = np.asarray(g, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def normalized_base_stem(stem: str) -> str:
    # Normalize e.g. lic_a_001 / lic_f_001 / med_p_021 -> lic_001 / med_021
    return re.sub(r"_(a|f|p|s)_", "_", stem.lower())


def read_yolo_bboxes(label_path: Path, w: int, h: int) -> list[tuple[int, list[float]]]:
    boxes = []
    if not label_path.exists():
        return boxes
    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        cls_id = int(float(parts[0]))
        cx, cy, bw, bh = map(float, parts[1:5])
        x1 = max(0.0, (cx - bw / 2.0) * w)
        y1 = max(0.0, (cy - bh / 2.0) * h)
        x2 = min(float(w - 1), (cx + bw / 2.0) * w)
        y2 = min(float(h - 1), (cy + bh / 2.0) * h)
        if x2 > x1 + 2 and y2 > y1 + 2:
            boxes.append((cls_id, [x1, y1, x2, y2]))
    return boxes


def mask_to_yolo_polygon(mask_bin: np.ndarray, w: int, h: int, fallback_box: list[float]) -> tuple[list[float], bool]:
    """Convert binary mask to normalized YOLO-Seg polygon; returns (coords, used_fallback)."""
    if mask_bin is None or mask_bin.sum() < 16:
        x1, y1, x2, y2 = fallback_box
        return [x1 / w, y1 / h, x2 / w, y1 / h, x2 / w, y2 / h, x1 / w, y2 / h], True

    # Light morphological closing to connect thin/disconnected signature strokes
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    closed = cv2.morphologyEx(mask_bin.astype(np.uint8), cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        x1, y1, x2, y2 = fallback_box
        return [x1 / w, y1 / h, x2 / w, y1 / h, x2 / w, y2 / h, x1 / w, y2 / h], True

    # Pick largest contour (or convex hull of significant contours if fragmented)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    main = contours[0]
    if len(contours) > 1 and cv2.contourArea(contours[1]) > 0.15 * cv2.contourArea(main):
        pts = np.vstack([c for c in contours[:5] if cv2.contourArea(c) > 0.05 * cv2.contourArea(main)])
        main = cv2.convexHull(pts)

    peri = cv2.arcLength(main, True)
    approx = cv2.approxPolyDP(main, 0.004 * peri, True)
    if len(approx) < 3:
        approx = main
    if len(approx) < 3:
        x1, y1, x2, y2 = fallback_box
        return [x1 / w, y1 / h, x2 / w, y1 / h, x2 / w, y2 / h, x1 / w, y2 / h], True

    coords = []
    for pt in approx.reshape(-1, 2):
        coords.append(round(float(np.clip(pt[0] / w, 0.0, 1.0)), 6))
        coords.append(round(float(np.clip(pt[1] / h, 0.0, 1.0)), 6))
    return coords, False


def render_preview(img_bgr: np.ndarray, polys: list[tuple[int, list[float]]], out_path: Path) -> None:
    vis = img_bgr.copy()
    overlay = img_bgr.copy()
    h, w = vis.shape[:2]
    for cls_id, coords in polys:
        pts = np.array(coords, dtype=np.float32).reshape(-1, 2)
        pts[:, 0] *= w
        pts[:, 1] *= h
        pts_i = pts.astype(np.int32)
        color = CLASS_COLORS.get(cls_id, (0, 255, 255))
        cv2.fillPoly(overlay, [pts_i], color)
        cv2.polylines(vis, [pts_i], True, color, 2)
        cv2.putText(vis, CLASS_NAMES.get(cls_id, str(cls_id)), tuple(pts_i[0]), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    blended = cv2.addWeighted(overlay, 0.30, vis, 0.70, 0)
    # Resize preview to max 1024px wide to keep disk usage small
    if w > 1024:
        scale = 1024.0 / w
        blended = cv2.resize(blended, (1024, int(h * scale)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), blended)


def main() -> None:
    t0 = time.time()
    device = 0 if torch.cuda.is_available() else "cpu"
    print(f"Device: {device} | Loading YOLO11s and MobileSAM locally...")
    yolo_det = YOLO(str(YOLO_WEIGHTS))
    sam_model = SAM("mobile_sam.pt")

    for sp in ["train", "val", "test"]:
        (OUT_DIR / "images" / sp).mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "labels" / sp).mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "previews").mkdir(parents=True, exist_ok=True)

    # Index all raw images by stem
    raw_by_stem: dict[str, Path] = {}
    for p in sorted(RAW_ROOT.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            raw_by_stem[p.stem] = p

    # Step 1: Lock existing val (113), test (104), and train (472) from stage3_yolo11s_v1 / yolo11s_seg_stage3_v2_final
    locked_val_test_shas: set[str] = set()
    locked_val_test_dhashes: list[int] = []
    locked_val_test_bases: set[str] = set()
    seen_shas: set[str] = set()
    seen_dhashes: list[int] = []
    existing_stems: set[str] = set()

    provenance_rows = []
    review_rows = []
    class_counts = {sp: Counter() for sp in ["train", "val", "test"]}
    split_img_counts = Counter()
    preview_count = 0

    def process_image(img_path: Path, split: str, boxes_with_conf: list[tuple[int, list[float], float]], source_tag: str, is_existing: bool):
        nonlocal preview_count
        img_bgr = cv2.imread(str(img_path))
        if img_bgr is None:
            return
        h, w = img_bgr.shape[:2]
        polys_out = []
        label_lines = []
        used_fallback_any = False

        if boxes_with_conf:
            bboxes_only = [b[1] for b in boxes_with_conf]
            sam_res = sam_model.predict(img_bgr, bboxes=bboxes_only, device=device, verbose=False)
            masks = sam_res[0].masks.data.cpu().numpy() if (sam_res and sam_res[0].masks is not None) else None
            for idx_b, (cls_id, box, conf) in enumerate(boxes_with_conf):
                mask_bin = None
                if masks is not None and idx_b < len(masks):
                    m = masks[idx_b]
                    if m.shape != (h, w):
                        m = cv2.resize(m.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
                    mask_bin = (m > 0.5).astype(np.uint8)
                coords, used_fb = mask_to_yolo_polygon(mask_bin, w, h, box)
                if used_fb:
                    used_fallback_any = True
                polys_out.append((cls_id, coords))
                label_lines.append(f"{cls_id} " + " ".join(f"{c:.6f}" for c in coords))
                class_counts[split][CLASS_NAMES[cls_id]] += 1

                # Minimal human-review queue: flag low-conf auto detections, minority SEAL_OR_STAMP auto detections, or fallback masks
                if (not is_existing) and (conf < 0.45 or cls_id == 1 or used_fb):
                    review_rows.append({
                        "image_stem": img_path.stem,
                        "split": split,
                        "class_name": CLASS_NAMES[cls_id],
                        "yolo_conf": round(conf, 4),
                        "used_bbox_fallback": used_fb,
                        "reason": "minority_seal_or_stamp" if cls_id == 1 else ("low_conf" if conf < 0.45 else "mask_fallback"),
                        "annotation_source": source_tag,
                    })

        # Copy clean original image (no rendered boxes) and write YOLO-Seg label
        dst_img = OUT_DIR / "images" / split / img_path.name
        dst_lbl = OUT_DIR / "labels" / split / f"{img_path.stem}.txt"
        shutil.copy2(img_path, dst_img)
        dst_lbl.write_text("\n".join(label_lines) + ("\n" if label_lines else ""), encoding="utf-8")
        split_img_counts[split] += 1

        # Save up to 40 visual previews (prioritizing newly SAM-segmented & seal/stamp images)
        if preview_count < 40 and polys_out and ((not is_existing) or preview_count < 10):
            render_preview(img_bgr, polys_out, OUT_DIR / "previews" / f"{split}_{img_path.stem}_preview.jpg")
            preview_count += 1

        provenance_rows.append({
            "image_stem": img_path.stem,
            "filename": img_path.name,
            "split": split,
            "original_path": str(img_path.relative_to(ROOT)),
            "annotation_source": source_tag,
            "is_human_verified": False,  # Never label automatic/SAM-refined polygons as human-verified
            "num_instances": len(polys_out),
            "used_bbox_fallback": used_fallback_any,
        })

    # Process locked val and test FIRST to register their hashes & source stems
    for sp in ["val", "test", "train"]:
        lbl_dir = EXISTING_BBOX_DIR / "labels" / sp
        img_dir = EXISTING_BBOX_DIR / "images" / sp
        img_files = sorted([p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        print(f"[EXISTING {sp.upper()}] Processing {len(img_files)} images with existing bboxes -> SAM...")
        for img_p in img_files:
            existing_stems.add(img_p.stem)
            sha = sha256_file(img_p)
            dh = compute_dhash(img_p)
            base = normalized_base_stem(img_p.stem)
            seen_shas.add(sha)
            seen_dhashes.append(dh)
            if sp in ("val", "test"):
                locked_val_test_shas.add(sha)
                locked_val_test_dhashes.append(dh)
                locked_val_test_bases.add(base)

            # Use clean raw image if available, else existing clean image
            clean_p = raw_by_stem.get(img_p.stem, img_p)
            with Image.open(clean_p) as im:
                w, h = im.size
            raw_boxes = read_yolo_bboxes(lbl_dir / f"{img_p.stem}.txt", w, h)
            boxes_with_conf = [(c, b, 1.0) for c, b in raw_boxes]
            process_image(clean_p, sp, boxes_with_conf, "EXISTING_BBOX_SAM_REFINED", is_existing=True)

    # Step 2: Process unannotated raw images -> deduplicate & leak-check -> YOLO11s -> MobileSAM -> train ONLY
    unannotated = [p for stem, p in sorted(raw_by_stem.items()) if stem not in existing_stems]
    print(f"\n[UNANNOTATED] Evaluating {len(unannotated)} candidate raw images...")
    skipped_exact_dup = 0
    skipped_near_dup = 0
    skipped_val_test_leak = 0
    skipped_no_det = 0
    added_unannotated = 0

    for idx_u, img_p in enumerate(unannotated, 1):
        base = normalized_base_stem(img_p.stem)
        if base in locked_val_test_bases:
            skipped_val_test_leak += 1
            continue
        sha = sha256_file(img_p)
        if sha in seen_shas:
            skipped_exact_dup += 1
            continue
        dh = compute_dhash(img_p)
        # Check near-duplicate against val/test AND already-added images (Hamming <= 6)
        if any((dh ^ vdh).bit_count() <= 6 for vdh in locked_val_test_dhashes):
            skipped_val_test_leak += 1
            continue
        if any((dh ^ sdh).bit_count() <= 6 for sdh in seen_dhashes):
            skipped_near_dup += 1
            continue

        # Run YOLO11s detector (lower threshold 0.20 for minority SEAL_OR_STAMP, 0.25 for SIGNATURE/LOGO)
        det_res = yolo_det.predict(str(img_p), imgsz=960, conf=0.20, device=device, verbose=False)
        boxes_with_conf = []
        if det_res and det_res[0].boxes is not None and len(det_res[0].boxes) > 0:
            xyxy = det_res[0].boxes.xyxy.cpu().numpy()
            confs = det_res[0].boxes.conf.cpu().numpy()
            clss = det_res[0].boxes.cls.cpu().numpy().astype(int)
            for box, conf, cls_id in zip(xyxy, confs, clss):
                min_c = 0.20 if cls_id == 1 else 0.25
                if conf >= min_c:
                    boxes_with_conf.append((int(cls_id), [float(x) for x in box], float(conf)))

        if not boxes_with_conf:
            skipped_no_det += 1
            continue

        seen_shas.add(sha)
        seen_dhashes.append(dh)
        process_image(img_p, "train", boxes_with_conf, "YOLO11S_AUTO_SAM_POLYGON", is_existing=False)
        added_unannotated += 1
        if idx_u % 100 == 0:
            print(f"  Processed {idx_u}/{len(unannotated)} unannotated candidates (added {added_unannotated})...")

    # Write dataset.yaml, provenance, review queue, and summary
    yaml_text = (
        f"path: {OUT_DIR.resolve().as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"test: images/test\n"
        f"names:\n"
        f"  0: SIGNATURE\n"
        f"  1: SEAL_OR_STAMP\n"
        f"  2: LOGO\n"
    )
    (OUT_DIR / "dataset.yaml").write_text(yaml_text, encoding="utf-8")
    pd.DataFrame(provenance_rows).to_csv(OUT_DIR / "annotation_provenance.csv", index=False)
    pd.DataFrame(review_rows).to_csv(OUT_DIR / "human_review_queue.csv", index=False)

    summary = {
        "dataset_dir": str(OUT_DIR.relative_to(ROOT)),
        "elapsed_sec": round(time.time() - t0, 1),
        "split_image_counts": dict(split_img_counts),
        "total_images": int(sum(split_img_counts.values())),
        "added_from_unannotated": added_unannotated,
        "skipped_exact_dup": skipped_exact_dup,
        "skipped_near_dup_dhash6": skipped_near_dup,
        "skipped_val_test_source_or_near_leak": skipped_val_test_leak,
        "skipped_no_yolo_detection": skipped_no_det,
        "class_instance_counts": {sp: dict(c) for sp, c in class_counts.items()},
        "human_review_queue_count": len(review_rows),
        "visual_previews_generated": preview_count,
    }
    (OUT_DIR / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== FINAL SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
