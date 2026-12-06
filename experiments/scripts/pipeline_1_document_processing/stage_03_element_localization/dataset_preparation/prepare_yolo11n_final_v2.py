"""
OFPHIL — Pipeline 1 Stage 3 YOLO11n Final V2 Dataset Export & Pre-Training Verification
Exports all 1,812 valid 3-class boxes (0: SIGNATURE, 1: SEAL_OR_STAMP, 2: LOGO) from
text_detection_annotations.csv into standard YOLO format under:
  data/processed/pipeline1_final_v2/stage3_yolo11n/
Preserves original annotations, raw images, and existing YOLO checkpoints untouched.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[5]
ANN_P = ROOT / "data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv"
REG_P = ROOT / "data/interim/document_processing/ground_truth_annotations/source_document_registry.csv"
S1_P = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50/manifest_final_v2_balanced_locked.csv"
RAW_PHYS = ROOT / "data/raw/supporting document/physical"

OUT_DIR = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11n"
YOLO_CLASSES = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
CLASS_TO_ID = {c: i for i, c in enumerate(YOLO_CLASSES)}
BOX_TYPE_MAP = {
    "SIGNATURE": "SIGNATURE",
    "SEAL": "SEAL_OR_STAMP",
    "STAMP": "SEAL_OR_STAMP",
    "STAMP_OR_SEAL": "SEAL_OR_STAMP",
    "LOGO": "LOGO",
}


def row_to_xyxy(row: pd.Series, img_w: int, img_h: int) -> Tuple[float, float, float, float, bool]:
    """Convert Rect, Rotated, 4-Pt Poly, or 6-Pt Poly to clamped axis-aligned (x1, y1, x2, y2)."""
    clamped = False
    poly_raw = row.get("polygon_points", None)
    pts = None
    if pd.notna(poly_raw) and str(poly_raw).strip() not in {"", "[]", "nan"}:
        try:
            parsed = json.loads(str(poly_raw))
            if isinstance(parsed, list) and len(parsed) >= 4:
                pts = np.asarray(parsed, dtype=np.float32).reshape(-1, 2)
        except Exception:
            pts = None

    if pts is not None:
        x1, y1 = float(pts[:, 0].min()), float(pts[:, 1].min())
        x2, y2 = float(pts[:, 0].max()), float(pts[:, 1].max())
    else:
        bx = float(row["bbox_x"])
        by = float(row["bbox_y"])
        bw = float(row["bbox_width"])
        bh = float(row["bbox_height"])
        ang = float(row.get("rotation_angle", 0.0) or 0.0)
        if abs(ang) > 0.05:
            cx, cy = bx + bw / 2.0, by + bh / 2.0
            hw, hh = bw / 2.0, bh / 2.0
            rad = math.radians(ang)
            c, s = math.cos(rad), math.sin(rad)
            corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
            rot = np.array([[c, -s], [s, c]], dtype=np.float32)
            rc = corners @ rot.T + np.array([[cx, cy]], dtype=np.float32)
            x1, y1 = float(rc[:, 0].min()), float(rc[:, 1].min())
            x2, y2 = float(rc[:, 0].max()), float(rc[:, 1].max())
        else:
            x1, y1, x2, y2 = bx, by, bx + bw, by + bh

    if x1 < 0 or y1 < 0 or x2 > img_w or y2 > img_h:
        clamped = True
    x1 = max(0.0, min(float(img_w - 1), x1))
    y1 = max(0.0, min(float(img_h - 1), y1))
    x2 = max(x1 + 1.0, min(float(img_w), x2))
    y2 = max(y1 + 1.0, min(float(img_h), y2))
    return x1, y1, x2, y2, clamped


def main() -> None:
    td = pd.read_csv(ANN_P, low_memory=False)
    reg = pd.read_csv(REG_P, low_memory=False)
    s1 = pd.read_csv(S1_P, low_memory=False)

    raw_phys_map = {p.name: p for p in RAW_PHYS.rglob("*") if p.is_file()}
    fn_to_reg = reg.set_index("filename")[["source_document_id", "SHA256", "document_category", "authenticity_label"]].to_dict("index")
    sid_to_split = dict(zip(s1["source_document_id"], s1["split"]))

    td_y = td[td["box_type"].isin(BOX_TYPE_MAP.keys())].copy()
    td_y["yolo_class"] = td_y["box_type"].map(BOX_TYPE_MAP)
    td_y["on_disk"] = td_y["file_name"].astype(str).isin(raw_phys_map.keys())
    matched = td_y[td_y["on_disk"]].copy()

    # Group boxes by image filename
    img_groups = matched.groupby("file_name")

    for sp in ["train", "val", "test"]:
        (OUT_DIR / "images" / sp).mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "labels" / sp).mkdir(parents=True, exist_ok=True)

    split_sids: Dict[str, set] = defaultdict(set)
    split_shas: Dict[str, set] = defaultdict(set)
    split_img_counts = Counter()
    split_box_counts = Counter()
    class_split_counts: Dict[str, Counter] = {c: Counter() for c in YOLO_CLASSES}
    clamped_count = 0
    invalid_boxes = 0
    manifest_rows = []

    for fname, grp in img_groups:
        fname = str(fname)
        src_p = raw_phys_map[fname]
        rmeta = fn_to_reg.get(fname, {})
        sid = str(rmeta.get("source_document_id", f"UNREG_{Path(fname).stem}"))
        sha = str(rmeta.get("SHA256", ""))
        # Assign split strictly by source_document_id (default to train if new/unassigned)
        sp = sid_to_split.get(sid, "train")

        # Load & EXIF-transpose image so exported pixels match annotation coordinates
        with Image.open(src_p) as raw_im:
            im = ImageOps.exif_transpose(raw_im).convert("RGB")
            img_w, img_h = im.size
            out_img_p = OUT_DIR / "images" / sp / f"{Path(fname).stem}.jpg"
            im.save(out_img_p, format="JPEG", quality=92)

        label_lines: List[str] = []
        for _, row in grp.iterrows():
            cname = str(row["yolo_class"])
            cid = CLASS_TO_ID[cname]
            x1, y1, x2, y2, was_clamped = row_to_xyxy(row, img_w, img_h)
            if was_clamped:
                clamped_count += 1
            bw = (x2 - x1) / float(img_w)
            bh = (y2 - y1) / float(img_h)
            cx = ((x1 + x2) / 2.0) / float(img_w)
            cy = ((y1 + y2) / 2.0) / float(img_h)
            if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
                invalid_boxes += 1
                continue
            label_lines.append(f"{cid} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
            split_box_counts[sp] += 1
            class_split_counts[cname][sp] += 1

        out_lbl_p = OUT_DIR / "labels" / sp / f"{Path(fname).stem}.txt"
        out_lbl_p.write_text("\n".join(label_lines) + ("\n" if label_lines else ""), encoding="utf-8")

        split_sids[sp].add(sid)
        if sha:
            split_shas[sp].add(sha)
        split_img_counts[sp] += 1
        manifest_rows.append({
            "file_name": fname,
            "source_document_id": sid,
            "split": sp,
            "document_category": rmeta.get("document_category", "UNKNOWN"),
            "authenticity_label": rmeta.get("authenticity_label", "UNKNOWN"),
            "num_boxes": len(label_lines),
            "image_path": str(out_img_p.relative_to(ROOT)).replace("\\", "/"),
            "label_path": str(out_lbl_p.relative_to(ROOT)).replace("\\", "/"),
        })

    # Write dataset YAML
    yaml_p = OUT_DIR / "yolo11n_final_v2.yaml"
    yaml_text = (
        f"path: {OUT_DIR.resolve().as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"test: images/test\n\n"
        f"nc: 3\n"
        f"names:\n"
        f"  0: SIGNATURE\n"
        f"  1: SEAL_OR_STAMP\n"
        f"  2: LOGO\n"
    )
    yaml_p.write_text(yaml_text, encoding="utf-8")
    pd.DataFrame(manifest_rows).to_csv(OUT_DIR / "yolo11n_final_v2_manifest.csv", index=False)

    # Leakage verification
    sid_overlap = {
        "train_val": len(split_sids["train"] & split_sids["val"]),
        "train_test": len(split_sids["train"] & split_sids["test"]),
        "val_test": len(split_sids["val"] & split_sids["test"]),
    }
    sha_overlap = {
        "train_val": len(split_shas["train"] & split_shas["val"]),
        "train_test": len(split_shas["train"] & split_shas["test"]),
        "val_test": len(split_shas["val"] & split_shas["test"]),
    }

    audit = {
        "yaml_path": str(yaml_p.relative_to(ROOT)).replace("\\", "/"),
        "total_images_exported": int(sum(split_img_counts.values())),
        "total_boxes_exported": int(sum(split_box_counts.values())),
        "split_images": dict(split_img_counts),
        "split_boxes": dict(split_box_counts),
        "class_split_boxes": {c: dict(cnt) for c, cnt in class_split_counts.items()},
        "clamped_oob_boxes": clamped_count,
        "invalid_boxes_skipped": invalid_boxes,
        "cross_split_source_overlap": sid_overlap,
        "cross_split_sha256_overlap": sha_overlap,
        "passed_all_checks": (
            invalid_boxes == 0
            and sum(sid_overlap.values()) == 0
            and sum(sha_overlap.values()) == 0
        ),
    }
    (OUT_DIR / "yolo11n_dataset_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    assert audit["passed_all_checks"], "CRITICAL: Pre-training integrity/leakage check failed!"


if __name__ == "__main__":
    main()
