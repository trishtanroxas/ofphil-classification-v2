"""
OFPHIL — Pipeline 1 Stage 3 YOLO11n Final V4 Dataset Export & Leakage Audit

Rebuilds the 3-class element localization dataset (0: SIGNATURE, 1: SEAL_OR_STAMP, 2: LOGO)
from the current text_detection_annotations.csv on `master`.

Split policy (grouped by source_document_id):
  * test  — LOCKED: source documents in the Stage-1 test split
            (models/pipeline_1/stage_01_document_classification/resnet50/final_v3/test_predictions.csv).
            With the annotations of commit ca9b019 this reproduces the V2/V3 test split exactly
            (104 images, 276 boxes: 117 SIGNATURE / 62 SEAL_OR_STAMP / 97 LOGO).
  * val   — ~15% of the remaining source documents, chosen deterministically (seed 2027),
            stratified on whether a document contains a SEAL_OR_STAMP box.
  * train — everything else.
Leakage checks: 0 cross-split source_document_id, 0 cross-split file SHA-256, and 0 cross-split
near-duplicate document groups (yolo11n_v4_duplicate_groups.json: the same paper document captured
under different source_document_ids, found by ground-truth transcription overlap + visual check).
Train/val members of a group that contains a test image are dropped (test stays locked);
train+val groups are kept entirely in train.

Also exports `test_hist/` — the 104 historical test images with the ca9b019 labels — so V4 can be
compared with the reported V2/V3 numbers on identical ground truth.

Train-set oversampling: train images containing SEAL_OR_STAMP are repeated (hard-linked copies
with a `__rep1` suffix) to raise the number of seal/stamp instances seen per epoch.

Raw images, annotations, and existing checkpoints are not modified.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import random
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[5]
ANN_REL = "data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv"
REG_P = ROOT / "data/interim/document_processing/ground_truth_annotations/source_document_registry.csv"
TEST_SIDS_P = ROOT / "models/pipeline_1/stage_01_document_classification/resnet50/final_v3/test_predictions.csv"
RAW_PHYS = ROOT / "data/raw/supporting document/physical"
HIST_COMMIT = "ca9b019"  # annotations used for the V2/V3 dataset export

OUT_DIR = ROOT / "data/processed/pipeline1_final_v4/stage3_yolo11n"
YOLO_CLASSES = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
CLASS_TO_ID = {c: i for i, c in enumerate(YOLO_CLASSES)}
BOX_TYPE_MAP = {
    "SIGNATURE": "SIGNATURE",
    "SEAL": "SEAL_OR_STAMP",
    "STAMP": "SEAL_OR_STAMP",
    "STAMP_OR_SEAL": "SEAL_OR_STAMP",
    "LOGO": "LOGO",
}
VAL_FRACTION = 0.15
SEED = 2027
DUP_GROUPS_P = Path(__file__).with_name("yolo11n_v4_duplicate_groups.json")
SEAL_REPEAT = 1  # extra copies of each seal/stamp-containing train image


def row_to_xyxy(row: pd.Series, img_w: int, img_h: int) -> Tuple[float, float, float, float, bool]:
    """Rect, rotated rect or polygon -> clamped axis-aligned (x1, y1, x2, y2). Same as the V2 export."""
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
        bx, by = float(row["bbox_x"]), float(row["bbox_y"])
        bw, bh = float(row["bbox_width"]), float(row["bbox_height"])
        ang = float(row.get("rotation_angle", 0.0) or 0.0)
        if abs(ang) > 0.05:
            cx, cy = bx + bw / 2.0, by + bh / 2.0
            hw, hh = bw / 2.0, bh / 2.0
            rad = math.radians(ang)
            c, s = math.cos(rad), math.sin(rad)
            corners = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float32)
            rot = np.array([[c, -s], [s, c]], dtype=np.float32)
            rc = corners @ rot.T + np.array([[cx, cy]], dtype=np.float32)
            x1, y1, x2, y2 = float(rc[:, 0].min()), float(rc[:, 1].min()), float(rc[:, 0].max()), float(rc[:, 1].max())
        else:
            x1, y1, x2, y2 = bx, by, bx + bw, by + bh
    if x1 < 0 or y1 < 0 or x2 > img_w or y2 > img_h:
        clamped = True
    x1 = max(0.0, min(float(img_w - 1), x1))
    y1 = max(0.0, min(float(img_h - 1), y1))
    x2 = max(x1 + 1.0, min(float(img_w), x2))
    y2 = max(y1 + 1.0, min(float(img_h), y2))
    return x1, y1, x2, y2, clamped


def load_annotations(commit: str | None) -> pd.DataFrame:
    if commit is None:
        return pd.read_csv(ROOT / ANN_REL, low_memory=False)
    raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{ANN_REL}"], capture_output=True, check=True).stdout
    return pd.read_csv(io.BytesIO(raw), low_memory=False)


def element_boxes(td: pd.DataFrame, on_disk: Dict[str, Path]) -> pd.DataFrame:
    t = td[td["box_type"].isin(BOX_TYPE_MAP.keys())].copy()
    t["yolo_class"] = t["box_type"].map(BOX_TYPE_MAP)
    return t[t["file_name"].astype(str).isin(on_disk.keys())]


def write_labels(grp: pd.DataFrame, img_w: int, img_h: int, stats: Counter) -> List[str]:
    lines = []
    for _, row in grp.iterrows():
        cname = str(row["yolo_class"])
        x1, y1, x2, y2, was_clamped = row_to_xyxy(row, img_w, img_h)
        stats["clamped_oob_boxes"] += int(was_clamped)
        bw, bh = (x2 - x1) / img_w, (y2 - y1) / img_h
        cx, cy = ((x1 + x2) / 2.0) / img_w, ((y1 + y2) / 2.0) / img_h
        if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
            stats["invalid_boxes_skipped"] += 1
            continue
        lines.append(f"{CLASS_TO_ID[cname]} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DIR))
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} already exists and is not empty; refusing to overwrite.")

    on_disk = {p.name: p for p in RAW_PHYS.rglob("*") if p.is_file()}
    reg = pd.read_csv(REG_P, low_memory=False)
    fn_to_sid = dict(zip(reg["filename"].astype(str), reg["source_document_id"].astype(str)))
    test_sids = set(pd.read_csv(TEST_SIDS_P)["source_document_id"].astype(str))

    cur = element_boxes(load_annotations(None), on_disk)
    hist = element_boxes(load_annotations(HIST_COMMIT), on_disk)
    sid_of = lambda f: fn_to_sid.get(str(f), f"UNREG_{Path(str(f)).stem}")

    # ---- load every image once: EXIF-transposed pixels, file SHA-256, dHash
    files = sorted(set(cur["file_name"].astype(str)) | set(hist["file_name"].astype(str)))
    meta: Dict[str, dict] = {}
    for f in files:
        p = on_disk[f]
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        with Image.open(p) as raw:
            im = ImageOps.exif_transpose(raw).convert("RGB")
        meta[f] = {"sid": sid_of(f), "sha": sha, "size": im.size, "path": p}

    # ---- split assignment (grouped by source document)
    cur_files = sorted(set(cur["file_name"].astype(str)))
    sid_files: Dict[str, List[str]] = defaultdict(list)
    for f in cur_files:
        sid_files[meta[f]["sid"]].append(f)
    has_seal = {s: any((cur[cur["file_name"] == f]["yolo_class"] == "SEAL_OR_STAMP").any() for f in fs) for s, fs in sid_files.items()}
    split_of_sid: Dict[str, str] = {}
    pool = {True: [], False: []}
    for s in sorted(sid_files):
        if s in test_sids:
            split_of_sid[s] = "test"
        else:
            pool[has_seal[s]].append(s)
    rng = random.Random(SEED)
    for flag, sids in pool.items():
        sids = sorted(sids)
        rng.shuffle(sids)
        n_val = round(len(sids) * VAL_FRACTION)
        for i, s in enumerate(sids):
            split_of_sid[s] = "val" if i < n_val else "train"
    split_of = {f: split_of_sid[meta[f]["sid"]] for f in cur_files}

    # ---- duplicate groups: identical files (SHA-256) + verified near-duplicate documents
    #      (DUP_GROUPS_P; same paper document re-captured under a different source_document_id,
    #      or synthetic variants of one base). A group may live in one split only.
    parent = {f: f for f in cur_files}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        parent[find(a)] = find(b)
    by_sha: Dict[str, List[str]] = defaultdict(list)
    for f in cur_files:
        by_sha[meta[f]["sha"]].append(f)
    for fs in by_sha.values():
        for a, b in zip(fs, fs[1:]):
            union(a, b)
    dup_groups = json.loads(DUP_GROUPS_P.read_text(encoding="utf-8"))["groups"]
    for g in dup_groups:
        g = [f for f in g if f in parent]
        for a, b in zip(g, g[1:]):
            union(a, b)
    comp: Dict[str, List[str]] = defaultdict(list)
    for f in cur_files:
        comp[find(f)].append(f)

    audit_dupes = {"dropped_dup_of_test": [], "val_moved_to_train": []}
    dropped: set = set()
    for members in comp.values():
        sps = {split_of[f] for f in members}
        if len(sps) == 1:
            continue
        if "test" in sps:  # test is locked: drop the train/val copies
            for f in members:
                if split_of[f] != "test":
                    dropped.add(f)
                    audit_dupes["dropped_dup_of_test"].append({"file": f, "split": split_of[f], "group": sorted(members)})
        else:  # train + val: keep the whole group in train
            for f in members:
                if split_of[f] == "val":
                    split_of[f] = "train"
                    audit_dupes["val_moved_to_train"].append({"file": f, "group": sorted(members)})
    # moving a val image may split its source_document_id; pull its siblings along
    for f in cur_files:
        if split_of[f] == "train" and f not in dropped:
            for g in sid_files[meta[f]["sid"]]:
                if split_of[g] == "val":
                    split_of[g] = "train"
                    audit_dupes["val_moved_to_train"].append({"file": g, "group": ["same source_document_id as " + f]})

    # ---- export
    stats = Counter()
    split_imgs, split_boxes = Counter(), Counter()
    class_split = {c: Counter() for c in YOLO_CLASSES}
    split_sids, split_shas = defaultdict(set), defaultdict(set)
    manifest = []
    for sp in ["train", "val", "test", "test_hist"]:
        (out / "images" / sp).mkdir(parents=True, exist_ok=True)
        (out / "labels" / sp).mkdir(parents=True, exist_ok=True)

    def export(f: str, sp: str, grp: pd.DataFrame, record: bool = True) -> Tuple[Path, Path, List[str]]:
        m = meta[f]
        w, h = m["size"]
        img_p = out / "images" / sp / f"{Path(f).stem}.jpg"
        lbl_p = out / "labels" / sp / f"{Path(f).stem}.txt"
        with Image.open(m["path"]) as raw:
            ImageOps.exif_transpose(raw).convert("RGB").save(img_p, format="JPEG", quality=92)
        lines = write_labels(grp, w, h, stats)
        lbl_p.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        if record:
            split_imgs[sp] += 1
            split_boxes[sp] += len(lines)
            for ln in lines:
                class_split[YOLO_CLASSES[int(ln.split()[0])]][sp] += 1
            split_sids[sp].add(m["sid"])
            split_shas[sp].add(m["sha"])
        manifest.append({
            "file_name": f, "source_document_id": m["sid"], "sha256": m["sha"], "split": sp,
            "num_boxes": len(lines),
            "image_path": img_p.relative_to(ROOT).as_posix(), "label_path": lbl_p.relative_to(ROOT).as_posix(),
        })
        return img_p, lbl_p, lines

    cur_groups = {f: g for f, g in cur.groupby(cur["file_name"].astype(str))}
    seal_repeats = 0
    for f in cur_files:
        if f in dropped:
            continue
        sp = split_of[f]
        img_p, lbl_p, lines = export(f, sp, cur_groups[f])
        if sp == "train" and any(ln.startswith("1 ") for ln in lines):
            for k in range(1, SEAL_REPEAT + 1):
                rp_img = img_p.with_name(f"{img_p.stem}__rep{k}.jpg")
                rp_lbl = lbl_p.with_name(f"{lbl_p.stem}__rep{k}.txt")
                os.link(img_p, rp_img)
                os.link(lbl_p, rp_lbl)
                seal_repeats += 1
                for ln in lines:
                    class_split[YOLO_CLASSES[int(ln.split()[0])]]["train_oversampled_extra"] += 1

    hist_groups = {f: g for f, g in hist.groupby(hist["file_name"].astype(str))}
    hist_counts, hist_cls = Counter(), Counter()
    for f in sorted(hist_groups):
        if meta[f]["sid"] in test_sids:
            _, _, lines = export(f, "test_hist", hist_groups[f], record=False)
            hist_counts["images"] += 1
            hist_counts["boxes"] += len(lines)
            for ln in lines:
                hist_cls[YOLO_CLASSES[int(ln.split()[0])]] += 1

    for name, test_dir in [("yolo11n_final_v4.yaml", "images/test"), ("yolo11n_final_v4_test_hist.yaml", "images/test_hist")]:
        (out / name).write_text(
            f"path: {out.resolve().as_posix()}\ntrain: images/train\nval: images/val\ntest: {test_dir}\n\n"
            "nc: 3\nnames:\n  0: SIGNATURE\n  1: SEAL_OR_STAMP\n  2: LOGO\n",
            encoding="utf-8",
        )
    pd.DataFrame(manifest).to_csv(out / "yolo11n_final_v4_manifest.csv", index=False)

    pairs = [("train", "val"), ("train", "test"), ("val", "test")]
    sid_overlap = {f"{a}_{b}": len(split_sids[a] & split_sids[b]) for a, b in pairs}
    sha_overlap = {f"{a}_{b}": len(split_shas[a] & split_shas[b]) for a, b in pairs}
    # duplicate-group re-check on the final splits
    final_split = {r["file_name"]: r["split"] for r in manifest if r["split"] in ("train", "val", "test")}
    grp_splits = defaultdict(set)
    for f, sp_ in final_split.items():
        grp_splits[find(f)].add(sp_)
    near = {f"{a}_{b}": sum(1 for v in grp_splits.values() if {a, b} <= v) for a, b in pairs}
    audit = {
        "annotations": f"{ANN_REL} @ working tree (branch master)",
        "historical_annotations_commit": HIST_COMMIT,
        "locked_test_source": TEST_SIDS_P.relative_to(ROOT).as_posix(),
        "split_images": dict(split_imgs),
        "split_boxes": dict(split_boxes),
        "class_split_boxes": {c: dict(v) for c, v in class_split.items()},
        "train_seal_oversampled_images": seal_repeats,
        "test_hist": {"images": hist_counts["images"], "boxes": hist_counts["boxes"], "class_boxes": dict(hist_cls)},
        "clamped_oob_boxes": stats["clamped_oob_boxes"],
        "invalid_boxes_skipped": stats["invalid_boxes_skipped"],
        "dropped_images": sorted(dropped),
        "duplicate_handling": audit_dupes,
        "cross_split_source_overlap": sid_overlap,
        "cross_split_sha256_overlap": sha_overlap,
        "cross_split_duplicate_groups": near,
        "duplicate_groups_file": DUP_GROUPS_P.relative_to(ROOT).as_posix(),
        "excluded_thumbmark_boxes": int((load_annotations(None)["box_type"] == "THUMBMARK").sum()),
    }
    audit["passed_all_checks"] = (
        stats["invalid_boxes_skipped"] == 0
        and sum(sid_overlap.values()) == 0
        and sum(sha_overlap.values()) == 0
        and sum(near.values()) == 0
    )
    (out / "yolo11n_dataset_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in audit.items() if k != "duplicate_handling"}, indent=2))
    print("duplicate handling:", {k: len(v) for k, v in audit_dupes.items()})
    assert audit["passed_all_checks"], "CRITICAL: leakage/integrity check failed"


if __name__ == "__main__":
    main()
