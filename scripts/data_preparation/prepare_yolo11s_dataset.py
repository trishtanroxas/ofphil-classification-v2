"""
OFPHIL — Versioned YOLO11s Dataset Preparation & Validation (stage3_yolo11s_v1)
CPU-only dataset preparation:
  - Inspects existing 689-image YOLO11n dataset (never modifies/deletes originals)
  - Verifies JPEG magic bytes, image integrity, and 3-class YOLO annotations
  - Groups physical documents (SHA-256, stem, dHash Hamming <= 6) to resolve cross-split near-duplicates
  - Preserves prior test holdout strictly (any group touching test stays in test)
  - Copies into data/processed/pipeline1_final_v2/stage3_yolo11s_v1/ with dataset.yaml & manifest CSV
  - Generates 6 representative bounding-box overlays in reports/pipeline_1/yolo11s_overlays/
"""
import csv
import hashlib
import json
import pathlib
import shutil
from collections import Counter, defaultdict

import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "data" / "processed" / "pipeline1_final_v2" / "stage3_yolo11n"
OUT_DIR = ROOT / "data" / "processed" / "pipeline1_final_v2" / "stage3_yolo11s_v1"
OVERLAY_DIR = ROOT / "reports" / "pipeline_1" / "yolo11s_overlays"
OVERLAY_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
CLASS_COLORS = {0: (0, 165, 255), 1: (0, 200, 0), 2: (255, 100, 0)}


def dhash64(p: pathlib.Path) -> int:
    with Image.open(p) as im:
        g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        px = list(g.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def main():
    items = []
    corrupt = missing_lbl = bad_bbox = 0
    for sp in ("train", "val", "test"):
        img_dir = SRC_DIR / "images" / sp
        lbl_dir = SRC_DIR / "labels" / sp
        for p in sorted(img_dir.glob("*")):
            if not p.is_file():
                continue
            lp = lbl_dir / (p.stem + ".txt")
            if not lp.exists():
                missing_lbl += 1
                continue
            try:
                raw = p.read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                is_jpeg = raw.startswith(b"\xff\xd8\xff")
                with Image.open(p) as im:
                    w, h = im.size
                dh = dhash64(p)
            except Exception:
                corrupt += 1
                continue

            boxes = []
            for line in lp.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                parts = line.strip().split()
                if len(parts) != 5:
                    bad_bbox += 1
                    continue
                cid = int(parts[0])
                cx, cy, bw, bh = map(float, parts[1:])
                if cid not in CLASS_NAMES or not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < bw <= 1 and 0 < bh <= 1):
                    bad_bbox += 1
                    continue
                boxes.append((cid, cx, cy, bw, bh))

            items.append({
                "stem": p.stem,
                "file_name": p.name,
                "src_img": p,
                "src_lbl": lp,
                "orig_split": sp,
                "width": w,
                "height": h,
                "is_jpeg": is_jpeg,
                "sha256": sha,
                "dhash64": f"{dh:016x}",
                "dhash_int": dh,
                "boxes": boxes,
            })

    all_jpeg = all(x["is_jpeg"] for x in items)
    print(f"LOADED_YOLO11N: {len(items)}, corrupt={corrupt}, missing_lbl={missing_lbl}, bad_bbox={bad_bbox}, all_jpeg={all_jpeg}")

    # Group physical documents by exact SHA-256, stem prefix, or dHash Hamming <= 6
    n = len(items)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(n):
        for j in range(i + 1, n):
            if (
                items[i]["sha256"] == items[j]["sha256"]
                or items[i]["stem"].split("_aug")[0] == items[j]["stem"].split("_aug")[0]
                or (items[i]["dhash_int"] ^ items[j]["dhash_int"]).bit_count() <= 6
            ):
                union(i, j)

    groups = defaultdict(list)
    for i, it in enumerate(items):
        gid = f"ygrp_{find(i):04d}"
        it["group_id"] = gid
        groups[gid].append(it)

    # Preserve prior test holdout strictly
    reassigned = 0
    for gid, members in groups.items():
        orig_splits = {m["orig_split"] for m in members}
        if "test" in orig_splits:
            target_sp = "test"
        elif "val" in orig_splits:
            target_sp = "val"
        else:
            target_sp = "train"
        for m in members:
            if m["orig_split"] != target_sp:
                reassigned += 1
            m["split"] = target_sp

    # Verify ZERO cross-split leakage
    cross_sha = cross_grp = cross_dh6 = 0
    for i in range(n):
        for j in range(i + 1, n):
            if items[i]["split"] != items[j]["split"]:
                if items[i]["sha256"] == items[j]["sha256"]:
                    cross_sha += 1
                if items[i]["group_id"] == items[j]["group_id"]:
                    cross_grp += 1
                if (items[i]["dhash_int"] ^ items[j]["dhash_int"]).bit_count() <= 6:
                    cross_dh6 += 1

    print(f"YOLO11S_GROUPS: {len(groups)}, reassigned_to_fix_leakage={reassigned}")
    print(f"YOLO11S_LEAKAGE: cross_sha={cross_sha}, cross_grp={cross_grp}, cross_dh6={cross_dh6}")

    # Materialize versioned dataset (copy only)
    for sp in ("train", "val", "test"):
        (OUT_DIR / "images" / sp).mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "labels" / sp).mkdir(parents=True, exist_ok=True)

    split_imgs = Counter()
    split_cls = defaultdict(Counter)
    small_objs = Counter()
    multi_elem_docs = 0
    manifest_rows = []

    for it in items:
        sp = it["split"]
        dst_img = OUT_DIR / "images" / sp / it["file_name"]
        dst_lbl = OUT_DIR / "labels" / sp / (it["stem"] + ".txt")
        if not dst_img.exists():
            shutil.copy2(it["src_img"], dst_img)
        if not dst_lbl.exists():
            shutil.copy2(it["src_lbl"], dst_lbl)
        split_imgs[sp] += 1
        if len(it["boxes"]) > 1:
            multi_elem_docs += 1
        for cid, cx, cy, bw, bh in it["boxes"]:
            split_cls[sp][CLASS_NAMES[cid]] += 1
            if bw * bh < 0.01:
                small_objs[CLASS_NAMES[cid]] += 1
        manifest_rows.append({
            "file_name": it["file_name"],
            "image_path": str(dst_img.relative_to(ROOT)).replace("\\", "/"),
            "label_path": str(dst_lbl.relative_to(ROOT)).replace("\\", "/"),
            "split": sp,
            "orig_split": it["orig_split"],
            "group_id": it["group_id"],
            "sha256": it["sha256"],
            "dhash64": it["dhash64"],
            "width": it["width"],
            "height": it["height"],
            "num_boxes": len(it["boxes"]),
        })

    with (OUT_DIR / "yolo11s_v1_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
        w.writeheader()
        w.writerows(manifest_rows)

    yaml_text = (
        f"path: {OUT_DIR.resolve().as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"test: images/test\n\n"
        f"names:\n"
        f"  0: SIGNATURE\n"
        f"  1: SEAL_OR_STAMP\n"
        f"  2: LOGO\n"
    )
    (OUT_DIR / "dataset.yaml").write_text(yaml_text, encoding="utf-8")

    # Generate 6 representative bbox overlays (2 per split)
    overlay_paths = []
    for sp in ("train", "val", "test"):
        cands = [x for x in items if x["split"] == sp and len(x["boxes"]) >= 2][:2]
        for idx, it in enumerate(cands, 1):
            img = cv2.imread(str(it["src_img"]))
            h, w = img.shape[:2]
            for cid, cx, cy, bw, bh in it["boxes"]:
                x1 = int((cx - bw / 2) * w)
                y1 = int((cy - bh / 2) * h)
                x2 = int((cx + bw / 2) * w)
                y2 = int((cy + bh / 2) * h)
                col = CLASS_COLORS[cid]
                cv2.rectangle(img, (x1, y1), (x2, y2), col, max(2, w // 300))
                cv2.putText(img, CLASS_NAMES[cid], (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, max(0.6, w / 1600), col, 2)
            op = OVERLAY_DIR / f"overlay_{sp}_{idx}_{it['stem']}.jpg"
            cv2.imwrite(str(op), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
            overlay_paths.append(str(op.relative_to(ROOT)).replace("\\", "/"))

    summary = {
        "total_images": len(items),
        "all_jpeg": all_jpeg,
        "corrupt": corrupt,
        "missing_labels": missing_lbl,
        "bad_bboxes": bad_bbox,
        "unique_physical_groups": len(groups),
        "reassigned_to_resolve_leakage": reassigned,
        "leakage": {"cross_sha256": cross_sha, "cross_group": cross_grp, "cross_dhash_le_6": cross_dh6},
        "splits": dict(split_imgs),
        "class_distribution": {sp: dict(split_cls[sp]) for sp in ("train", "val", "test")},
        "small_objects_lt_1pct_area": dict(small_objs),
        "multi_element_documents": multi_elem_docs,
        "overlays": overlay_paths,
    }
    (OUT_DIR / "yolo11s_v1_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
