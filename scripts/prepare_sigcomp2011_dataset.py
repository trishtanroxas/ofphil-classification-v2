"""Prepare ICDAR SigComp 2011 offline genuine & skilled-forgery dataset for Stage 4B Inception V3.

Scientific reference:
  Kao, H. H., & Wen, C. Y. (2020). An offline signature verification and forgery
  detection method based on a single known sample and an explainable deep learning
  approach. Applied Sciences, 10(11), 3716. https://doi.org/10.3390/app10113716

Notes:
  - Prepares offline genuine vs. skilled-forgery images for binary forgery screening
    (inspired by Kao & Wen 2020; distinct from single-reference signature verification).
  - Enforces writer-disjoint train / val / test splits and SHA-256 deduplication.
  - Does NOT touch OFPHIL's 1,041 unverified signatures or any existing checkpoints.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

DISCLAIMER_PASSWORD = b"I hereby accept the SigComp 2011 disclaimer."
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_archives(raw_dir: Path, extract_dir: Path, accept_disclaimer: bool) -> None:
    zips = sorted(raw_dir.glob("*.zip"))
    if not zips:
        return
    if not accept_disclaimer:
        raise RuntimeError(
            "Official SigComp 2011 archives require accepting the IAPR TC11 research-use "
            "disclaimer. Re-run with --accept-disclaimer after reviewing the disclaimer."
        )
    extract_dir.mkdir(parents=True, exist_ok=True)
    for zp in zips:
        target = extract_dir / zp.stem
        if target.exists() and any(target.rglob("*")):
            print(f"[SKIP] Already extracted: {target}")
            continue
        print(f"[EXTRACT] {zp.name} -> {target}")
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(path=target, pwd=DISCLAIMER_PASSWORD)


def parse_sigcomp_sample(path: Path, root: Path) -> dict | None:
    rel = path.relative_to(root)
    rel_lower = str(rel).replace("\\", "/").lower()

    # Keep offline images only (exclude online/hwr directories if any)
    if "online" in rel_lower:
        return None
    if path.suffix.lower() not in IMAGE_EXTS:
        return None

    # Determine official partition
    if "test" in rel_lower:
        official_partition = "test"
    elif "train" in rel_lower:
        official_partition = "train"
    else:
        official_partition = "unknown"

    # Determine language subset
    if "dutch" in rel_lower or "/nl/" in rel_lower or "nl_" in rel_lower:
        language = "dutch"
    elif "chinese" in rel_lower or "/cn/" in rel_lower or "cn_" in rel_lower:
        language = "chinese"
    else:
        language = "unknown"

    # Determine class label (0 = genuine, 1 = forged) and writer_id
    stem = path.stem
    parts = [p.lower() for p in rel.parts]

    is_forg = any("forg" in p for p in parts) or ("_forg" in stem.lower())
    is_gen = any("gen" in p or "ref" in p for p in parts)

    # SigComp 2011 naming conventions:
    #   Genuine:  001_01.PNG  or  001_01.png (writer=001)
    #   Forged:   0119001_01.PNG (forger=0119, target_writer=001) or 001_forg_01.png
    digits_prefix = re.match(r"^(\d+)[_-](\d+)", stem)
    writer_id = None
    if digits_prefix:
        first_num = digits_prefix.group(1)
        if is_forg and len(first_num) >= 6:
            # Last 3 digits denote the target genuine writer in SigComp 2011
            writer_id = f"{language}_{first_num[-3:]}"
        else:
            writer_id = f"{language}_{first_num.zfill(3)}"
    else:
        # Fallback: use parent directory name if numeric
        for p in reversed(rel.parts[:-1]):
            if re.fullmatch(r"\d+", p):
                writer_id = f"{language}_{p.zfill(3)}"
                break
        if writer_id is None:
            writer_id = f"{language}_{stem.split('_')[0]}"

    if is_forg and not is_gen:
        label = 1
        label_name = "forged"
    elif is_gen and not is_forg:
        label = 0
        label_name = "genuine"
    elif is_forg:
        label = 1
        label_name = "forged"
    else:
        # Unlabeled questioned test items without ground-truth folder/name
        return None

    return {
        "image_path": str(path.resolve()),
        "rel_path": str(rel).replace("\\", "/"),
        "language": language,
        "official_partition": official_partition,
        "writer_id": writer_id,
        "label": label,
        "label_name": label_name,
        "source_provenance": "ICDAR_SigComp2011_Offline",
        "sha256": sha256_file(path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare ICDAR SigComp 2011 offline dataset.")
    parser.add_argument("--base-dir", type=Path, default=Path("data/external/sigcomp2011"))
    parser.add_argument("--accept-disclaimer", action="store_true", help="Confirm acceptance of IAPR TC11 SigComp 2011 disclaimer.")
    parser.add_argument("--val-ratio", type=float, default=0.20, help="Fraction of official train writers assigned to validation.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    raw_dir = args.base_dir / "raw"
    extract_dir = args.base_dir / "extracted"
    manifest_dir = args.base_dir / "manifests"
    raw_dir.mkdir(parents=True, exist_ok=True)
    extract_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    extract_archives(raw_dir, extract_dir, args.accept_disclaimer)

    records = []
    for p in sorted(extract_dir.rglob("*")):
        if p.is_file():
            rec = parse_sigcomp_sample(p, extract_dir)
            if rec is not None:
                records.append(rec)

    if not records:
        raise SystemExit(
            f"No offline SigComp 2011 signature images found under {extract_dir}. "
            f"Place official trainingSet.zip and testSet.zip in {raw_dir} and re-run with --accept-disclaimer."
        )

    df = pd.DataFrame(records)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["sha256"], keep="first").reset_index(drop=True)
    exact_dups_removed = before_dedup - len(df)

    # Writer-disjoint splitting:
    # Official test partition -> test split.
    # Official train partition -> writer-disjoint train / val split.
    df["split"] = "unassigned"
    test_mask = df["official_partition"] == "test"
    train_pool_mask = ~test_mask

    df.loc[test_mask, "split"] = "test"

    train_pool = df[train_pool_mask].copy()
    if len(train_pool) == 0:
        raise SystemExit("No training-partition images found.")

    # Ensure zero writer overlap between official test and train pool
    test_writers = set(df.loc[test_mask, "writer_id"])
    overlap_writers = set(train_pool["writer_id"]) & test_writers
    if overlap_writers:
        print(f"[WARN] Removing {len(overlap_writers)} writers overlapping between official train and test from train_pool.")
        train_pool = train_pool[~train_pool["writer_id"].isin(overlap_writers)].copy()

    gss = GroupShuffleSplit(n_splits=1, test_size=args.val_ratio, random_state=args.seed)
    tr_idx, va_idx = next(gss.split(train_pool, train_pool["label"], groups=train_pool["writer_id"]))
    train_indices = train_pool.iloc[tr_idx].index
    val_indices = train_pool.iloc[va_idx].index

    df.loc[train_indices, "split"] = "train"
    df.loc[val_indices, "split"] = "val"
    df = df[df["split"].isin(["train", "val", "test"])].reset_index(drop=True)

    # Strict leakage verification
    w_train = set(df[df["split"] == "train"]["writer_id"])
    w_val = set(df[df["split"] == "val"]["writer_id"])
    w_test = set(df[df["split"] == "test"]["writer_id"])
    assert len(w_train & w_val) == 0, "Writer leakage between train and val!"
    assert len(w_train & w_test) == 0, "Writer leakage between train and test!"
    assert len(w_val & w_test) == 0, "Writer leakage between val and test!"

    h_train = set(df[df["split"] == "train"]["sha256"])
    h_val = set(df[df["split"] == "val"]["sha256"])
    h_test = set(df[df["split"] == "test"]["sha256"])
    assert len(h_train & h_val) == 0 and len(h_train & h_test) == 0 and len(h_val & h_test) == 0, "SHA-256 leakage detected!"

    manifest_path = manifest_dir / "sigcomp2011_offline_manifest.csv"
    df.to_csv(manifest_path, index=False)

    summary = {
        "source": "ICDAR SigComp 2011 (Offline Genuine & Skilled Forgeries)",
        "total_images_before_dedup": before_dedup,
        "exact_sha256_duplicates_removed": exact_dups_removed,
        "total_unique_images": int(len(df)),
        "total_unique_writers": int(df["writer_id"].nunique()),
        "languages": df["language"].value_counts().to_dict(),
        "splits": {},
        "leakage_checks": {
            "writer_overlap_train_val": 0,
            "writer_overlap_train_test": 0,
            "writer_overlap_val_test": 0,
            "sha256_overlap_any": 0,
        },
    }
    for sp in ["train", "val", "test"]:
        sub = df[df["split"] == sp]
        summary["splits"][sp] = {
            "total": int(len(sub)),
            "genuine": int((sub["label"] == 0).sum()),
            "forged": int((sub["label"] == 1).sum()),
            "unique_writers": int(sub["writer_id"].nunique()),
        }

    summary_path = manifest_dir / "sigcomp2011_split_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved manifest: {manifest_path}")
    print(f"Saved summary:  {summary_path}")


if __name__ == "__main__":
    main()
