"""
OFPHIL Pipeline 1 Stage 4 — EfficientNetV2-S V7 Rapid Fine-Tuning Dataset Preparation.

- Target Gov ID training distribution (from eligible training pool only):
    PhilID:           25 authentic + 25 manipulated
    Driver's License: 25 authentic + 25 manipulated
    Passport:         25 authentic + 25 manipulated
    UMID:             25 authentic + 25 manipulated
  (Reports any shortage honestly; never duplicates images or borrows from val/test.)
- Retains representative supporting documents (medical_certificate, certificate_of_indigency,
  electricity_bill, water_bill) to prevent catastrophic forgetting.
- Excludes exact SHA-256 duplicates and reserves the 20 previously inspected diagnostic
  samples (lic_a_001..010, lic_f_001..010) in a separate benchmark partition.
- Normalizes encoding identically for both classes (RGB JPEG Q=92, max side 1600px)
  into staging directory while preserving all original files read-only.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import pandas as pd
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_PHYS = PROJECT_ROOT / "data/raw/supporting document/physical"
OUT_DIR = PROJECT_ROOT / "data/processed/stage4_v7_govid_balanced"
IMG_OUT = OUT_DIR / "images"

SUBTYPE_RULES = [
    ("PhilID", re.compile(r"philid|philsys|natid|national", re.I)),
    ("Drivers_License", re.compile(r"lic_|driver|lto", re.I)),
    ("Passport", re.compile(r"pass|passport", re.I)),
    ("UMID", re.compile(r"umid|sss", re.I)),
]

SUPPORTING_CATS = ["medical_certificate", "certificate_of_indigency", "electricity_bill", "water_bill"]
DIAG_BENCHMARK_NAMES = {f"lic_a_{i:03d}.jpg" for i in range(1, 11)} | {f"lic_f_{i:03d}.png" for i in range(1, 11)}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_gov_subtype(p: Path) -> str:
    text = f"{p.parent.name}/{p.name}"
    for name, pat in SUBTYPE_RULES:
        if pat.search(text):
            return name
    return "Other_GovID"


def source_group_key(p: Path, doc_group: str) -> str:
    stem = re.sub(r"(_aug\d+|_copy\d+|_rot\d+|_crop\d+)$", "", p.stem.lower())
    return f"{doc_group}:{p.parent.name.lower()}:{stem}"


def normalize_to_jpeg(src: Path, dst: Path, max_side: int = 1600, quality: int = 92) -> tuple[int, int]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            im = im.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.LANCZOS)
        im.save(dst, format="JPEG", quality=quality, subsampling=0)
        return im.size


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    seen_sha: Dict[str, str] = {}
    dup_skipped = 0
    rows: List[dict] = []

    # 1. Scan Government IDs
    gov_pools: Dict[tuple[str, int], List[dict]] = defaultdict(list)
    diag_rows: List[dict] = []

    for label_name, label_int in [("authentic", 0), ("fake", 1)]:
        base = RAW_PHYS / label_name / "government_id"
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            h = sha256_file(p)
            if h in seen_sha:
                dup_skipped += 1
                continue
            seen_sha[h] = str(p)
            subtype = detect_gov_subtype(p)
            rec = {
                "src_path": p,
                "sha256": h,
                "orig_ext": p.suffix.lower(),
                "doc_domain": "government_id",
                "subtype": subtype,
                "label": label_int,
                "label_name": "Manipulated" if label_int == 1 else "Authentic",
                "group_id": source_group_key(p, "government_id"),
            }
            if p.name.lower() in DIAG_BENCHMARK_NAMES:
                diag_rows.append(rec)
            else:
                gov_pools[(subtype, label_int)].append(rec)

    # Split each Gov ID (subtype, label) pool into train (up to 25) and val (remaining, up to 10)
    shortages = {}
    gov_counts = {}
    for subtype in ["PhilID", "Drivers_License", "Passport", "UMID"]:
        for label_int, lbl_str in [(0, "Authentic"), (1, "Manipulated")]:
            pool = gov_pools[(subtype, label_int)]
            rng.shuffle(pool)
            # Keep 20% (min 3 if >= 15) for validation, then take up to 25 for training
            val_n = min(10, max(3, int(len(pool) * 0.2))) if len(pool) >= 10 else max(1, len(pool) // 4) if len(pool) >= 4 else 0
            val_slice = pool[:val_n]
            rem = pool[val_n:]
            tr_slice = rem[:25]
            if len(tr_slice) < 25:
                shortages[f"{subtype}_{lbl_str}"] = {"available_train": len(tr_slice), "target": 25}
            gov_counts[f"{subtype}_{lbl_str}"] = {"train": len(tr_slice), "val": len(val_slice), "total_available": len(pool)}
            for r in tr_slice:
                rows.append({**r, "split": "train"})
            for r in val_slice:
                rows.append({**r, "split": "val"})

    for r in diag_rows:
        rows.append({**r, "split": "reused_diagnostic_benchmark"})

    # 2. Scan Supporting Documents (representative sample: up to 25 train + 8 val per class per category)
    supp_counts = {}
    for cat in SUPPORTING_CATS:
        for label_name, label_int in [("authentic", 0), ("fake", 1)]:
            base = RAW_PHYS / label_name / cat
            if not base.exists():
                continue
            pool = []
            for p in sorted(base.rglob("*")):
                if not p.is_file() or p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                    continue
                h = sha256_file(p)
                if h in seen_sha:
                    dup_skipped += 1
                    continue
                seen_sha[h] = str(p)
                pool.append({
                    "src_path": p,
                    "sha256": h,
                    "orig_ext": p.suffix.lower(),
                    "doc_domain": "supporting_document",
                    "subtype": cat,
                    "label": label_int,
                    "label_name": "Manipulated" if label_int == 1 else "Authentic",
                    "group_id": source_group_key(p, cat),
                })
            rng.shuffle(pool)
            val_slice = pool[:8]
            tr_slice = pool[8:33]  # up to 25
            supp_counts[f"{cat}_{'Manipulated' if label_int else 'Authentic'}"] = {"train": len(tr_slice), "val": len(val_slice)}
            for r in tr_slice:
                rows.append({**r, "split": "train"})
            for r in val_slice:
                rows.append({**r, "split": "val"})

    # 3. Normalize all selected images identically to RGB JPEG Q=92
    manifest_rows = []
    for idx, r in enumerate(rows):
        dst = IMG_OUT / r["split"] / r["doc_domain"] / r["subtype"] / f"{idx:04d}_{r['label_name'].lower()}.jpg"
        w, h = normalize_to_jpeg(r["src_path"], dst)
        manifest_rows.append({
            "sample_id": f"V7_{idx:04d}",
            "split": r["split"],
            "doc_domain": r["doc_domain"],
            "subtype": r["subtype"],
            "label": r["label"],
            "label_name": r["label_name"],
            "group_id": r["group_id"],
            "orig_ext": r["orig_ext"],
            "sha256": r["sha256"],
            "width": w,
            "height": h,
            "image_path": str(dst.relative_to(PROJECT_ROOT).as_posix()),
        })

    df = pd.DataFrame(manifest_rows)
    df.to_csv(OUT_DIR / "manifest_v7_govid_balanced.csv", index=False)

    # Leakage verification
    tr_groups = set(df.loc[df["split"] == "train", "group_id"])
    va_groups = set(df.loc[df["split"] == "val", "group_id"])
    dg_groups = set(df.loc[df["split"] == "reused_diagnostic_benchmark", "group_id"])
    audit = {
        "total_selected": len(df),
        "exact_sha256_duplicates_skipped": dup_skipped,
        "cross_split_group_overlap_train_val": len(tr_groups & va_groups),
        "cross_split_group_overlap_train_diag": len(tr_groups & dg_groups),
        "split_counts": df.groupby(["split", "doc_domain", "label_name"]).size().unstack(fill_value=0).to_dict(),
        "gov_id_subtype_counts": gov_counts,
        "gov_id_shortages": shortages,
        "supporting_doc_counts": supp_counts,
        "encoding_normalization": "RGB JPEG quality=92 subsampling=0 max_side=1600 applied identically to both classes",
    }
    (OUT_DIR / "leakage_and_distribution_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
