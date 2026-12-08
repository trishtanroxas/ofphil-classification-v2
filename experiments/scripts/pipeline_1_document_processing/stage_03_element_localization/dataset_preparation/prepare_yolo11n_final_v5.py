"""
OFPHIL — Pipeline 1 Stage 3 YOLO11n Final V5 dataset: V4 split + train-only zoomed seal crops.

Source: data/processed/pipeline1_final_v4/stage3_yolo11n (built by prepare_yolo11n_final_v4.py) — read only.
Output: data/processed/pipeline1_final_v5/stage3_yolo11n

  * val / test / test_hist — hard links of the V4 files (byte-identical, verified by SHA-256).
  * train — the V4 train images (without the V4 `__rep1` seal duplicates), plus zoomed crops
            cut ONLY from train images that contain SEAL_OR_STAMP boxes:
              - scale 0.55 of the page (same field of view as one 2x2 tile at 20% overlap), one per seal box;
              - scale 0.33 of the page, one per seal box covering < 1% of the page (tiny seals).
            The crop window is placed at a seeded random position that fully contains the seal.
            Every box (all classes) with >= 50% of its area inside the crop is kept, clipped to the crop.

Leakage: crops inherit their parent's source document, so train/val/test overlap stays zero; the
audit re-checks source_document_id, SHA-256 and the V4 duplicate groups.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
SRC = ROOT / "data/processed/pipeline1_final_v4/stage3_yolo11n"
OUT = ROOT / "data/processed/pipeline1_final_v5/stage3_yolo11n"
DUP_GROUPS_P = Path(__file__).with_name("yolo11n_v4_duplicate_groups.json")
CLASSES = ["SIGNATURE", "SEAL_OR_STAMP", "LOGO"]
SEAL = 1
CROP_SCALES = [(0.55, 1.01), (0.33, 0.01)]  # (crop side as fraction of page, apply to seals with area < this)
MIN_VISIBLE = 0.5
SEED = 2027


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_labels(p: Path) -> np.ndarray:
    return np.loadtxt(p, ndmin=2) if p.stat().st_size else np.zeros((0, 5))


def crop_labels(lab: np.ndarray, W: int, H: int, win) -> list[str]:
    x0, y0, x1, y1 = win
    cw, ch = x1 - x0, y1 - y0
    lines = []
    for c, cx, cy, bw, bh in lab:
        bx1, by1, bx2, by2 = (cx - bw / 2) * W, (cy - bh / 2) * H, (cx + bw / 2) * W, (cy + bh / 2) * H
        ix1, iy1, ix2, iy2 = max(bx1, x0), max(by1, y0), min(bx2, x1), min(by2, y1)
        if ix2 <= ix1 or iy2 <= iy1:
            continue
        if (ix2 - ix1) * (iy2 - iy1) / ((bx2 - bx1) * (by2 - by1)) < MIN_VISIBLE:
            continue
        lines.append(f"{int(c)} {((ix1 + ix2) / 2 - x0) / cw:.6f} {((iy1 + iy2) / 2 - y0) / ch:.6f} "
                     f"{(ix2 - ix1) / cw:.6f} {(iy2 - iy1) / ch:.6f}")
    return lines


def main() -> None:
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit(f"{OUT} already exists and is not empty; refusing to overwrite.")
    man = pd.read_csv(SRC / "yolo11n_final_v4_manifest.csv")
    rng = random.Random(SEED)
    for sp in ["train", "val", "test", "test_hist"]:
        (OUT / "images" / sp).mkdir(parents=True, exist_ok=True)
        (OUT / "labels" / sp).mkdir(parents=True, exist_ok=True)

    # val / test / test_hist: byte-identical hard links
    linked = Counter()
    for sp in ["val", "test", "test_hist"]:
        for img in sorted((SRC / "images" / sp).glob("*.jpg")):
            os.link(img, OUT / "images" / sp / img.name)
            os.link(SRC / "labels" / sp / f"{img.stem}.txt", OUT / "labels" / sp / f"{img.stem}.txt")
            linked[sp] += 1

    rows, stats = [], Counter()
    cls_counts = {c: Counter() for c in CLASSES}
    for img in sorted((SRC / "images" / "train").glob("*.jpg")):
        if "__rep" in img.stem:
            continue
        lbl = SRC / "labels" / "train" / f"{img.stem}.txt"
        os.link(img, OUT / "images" / "train" / img.name)
        os.link(lbl, OUT / "labels" / "train" / lbl.name)
        lab = read_labels(lbl)
        stats["train_full_images"] += 1
        for r in lab:
            cls_counts[CLASSES[int(r[0])]]["train_full"] += 1
        seals = lab[lab[:, 0] == SEAL]
        if not len(seals):
            continue
        with Image.open(img) as im:
            im = im.convert("RGB")
            W, H = im.size
            for j, (_, cx, cy, bw, bh) in enumerate(seals):
                for scale, max_area in CROP_SCALES:
                    if bw * bh >= max_area or bw > scale * 0.95 or bh > scale * 0.95:
                        continue
                    cw, ch = int(round(scale * W)), int(round(scale * H))
                    sx1, sy1 = (cx - bw / 2) * W, (cy - bh / 2) * H
                    sx2, sy2 = (cx + bw / 2) * W, (cy + bh / 2) * H
                    x0 = rng.uniform(max(0, sx2 - cw), min(sx1, W - cw))
                    y0 = rng.uniform(max(0, sy2 - ch), min(sy1, H - ch))
                    win = (int(x0), int(y0), int(x0) + cw, int(y0) + ch)
                    lines = crop_labels(lab, W, H, win)
                    if not any(l.startswith("1 ") for l in lines):
                        continue
                    name = f"{img.stem}__sealcrop{j}_s{int(scale * 100)}"
                    im.crop(win).save(OUT / "images" / "train" / f"{name}.jpg", format="JPEG", quality=95)
                    (OUT / "labels" / "train" / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
                    stats[f"crops_s{int(scale * 100)}"] += 1
                    for l in lines:
                        cls_counts[CLASSES[int(l.split()[0])]][f"crops_s{int(scale * 100)}"] += 1
                    rows.append({"crop": f"{name}.jpg", "parent": img.name, "scale": scale, "window": win})

    pd.DataFrame(rows).to_csv(OUT / "yolo11n_final_v5_train_crops.csv", index=False)
    for name, test_dir in [("yolo11n_final_v5.yaml", "images/test"), ("yolo11n_final_v5_test_hist.yaml", "images/test_hist")]:
        (OUT / name).write_text(
            f"path: {OUT.resolve().as_posix()}\ntrain: images/train\nval: images/val\ntest: {test_dir}\n\n"
            "nc: 3\nnames:\n  0: SIGNATURE\n  1: SEAL_OR_STAMP\n  2: LOGO\n", encoding="utf-8")

    # ---- audit: same split as V4, zero cross-split overlap
    stem_of = lambda n: n.split("__")[0]
    v4 = man.drop_duplicates("file_name").assign(stem=lambda d: d["file_name"].map(lambda f: Path(f).stem))
    v4 = v4[v4["split"].isin(["train", "val", "test"])]
    sid_of, sha_of = dict(zip(v4["stem"], v4["source_document_id"])), dict(zip(v4["stem"], v4["sha256"]))
    split_parent = {sp: {stem_of(p.stem) for p in (OUT / "images" / sp).glob("*.jpg")} for sp in ["train", "val", "test"]}
    same_split = all(split_parent[sp] == set(v4[v4["split"] == sp]["stem"]) for sp in split_parent)
    identical = all(sha256(OUT / "images" / sp / p.name) == sha256(p)
                    for sp in ["val", "test"] for p in (SRC / "images" / sp).glob("*.jpg"))
    groups = json.loads(DUP_GROUPS_P.read_text(encoding="utf-8"))["groups"]
    grp_of = {Path(f).stem: i for i, g in enumerate(groups) for f in g}
    pairs = [("train", "val"), ("train", "test"), ("val", "test")]
    sids = {sp: {sid_of[s] for s in v} for sp, v in split_parent.items()}
    shas = {sp: {sha_of[s] for s in v} for sp, v in split_parent.items()}
    grps = {sp: {grp_of[s] for s in v if s in grp_of} for sp, v in split_parent.items()}
    crop_shas = {sha256(p) for p in (OUT / "images" / "train").glob("*__sealcrop*.jpg")}
    eval_shas = {sha256(p) for sp in ["val", "test"] for p in (OUT / "images" / sp).glob("*.jpg")}
    audit = {
        "source_dataset": SRC.relative_to(ROOT).as_posix(),
        "linked_from_v4": dict(linked), **dict(stats),
        "train_images_total": stats["train_full_images"] + sum(v for k, v in stats.items() if k.startswith("crops_")),
        "class_boxes": {c: dict(v) for c, v in cls_counts.items()},
        "split_parents_identical_to_v4": same_split,
        "val_test_files_byte_identical_to_v4": identical,
        "cross_split_source_overlap": {f"{a}_{b}": len(sids[a] & sids[b]) for a, b in pairs},
        "cross_split_sha256_overlap": {f"{a}_{b}": len(shas[a] & shas[b]) for a, b in pairs},
        "cross_split_duplicate_groups": {f"{a}_{b}": len(grps[a] & grps[b]) for a, b in pairs},
        "crop_sha_in_val_or_test": len(crop_shas & eval_shas),
    }
    audit["passed_all_checks"] = (same_split and identical and audit["crop_sha_in_val_or_test"] == 0
                                  and sum(audit["cross_split_source_overlap"].values()) == 0
                                  and sum(audit["cross_split_sha256_overlap"].values()) == 0
                                  and sum(audit["cross_split_duplicate_groups"].values()) == 0)
    (OUT / "yolo11n_final_v5_dataset_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    assert audit["passed_all_checks"], "CRITICAL: leakage/integrity check failed"


if __name__ == "__main__":
    main()
