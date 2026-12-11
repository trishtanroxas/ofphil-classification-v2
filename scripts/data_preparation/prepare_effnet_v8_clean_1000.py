"""
OFPHIL Pipeline 1 Stage 4 — Focused Dataset Quality Audit & Clean V8 Manifest Preparation.

- Audits all 5 categories under `data/raw/supporting document/physical/` (read-only).
- Checks exact SHA-256 duplicates, perceptual dHash near-duplicates, corrupt images,
  file-format/acquisition confounding, and source-group clustering.
- Targets up to 100 authentic + 100 manipulated per category (max 1,000) without duplicating.
- Creates a clean group-aware 70:15:15 train / val / locked_test split with 0 group overlap.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_PHYS = PROJECT_ROOT / "data/raw/supporting document/physical"
OUT_DIR = PROJECT_ROOT / "data/processed/stage4_v8_clean_imagenet"

CATEGORIES = [
    "government_id",
    "certificate_of_indigency",
    "medical_certificate",
    "electricity_bill",
    "water_bill",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash_hex(im: Image.Image) -> str:
    g = im.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(g, dtype=np.int16)
    bits = (arr[:, 1:] > arr[:, :-1]).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return f"{val:016x}"


def stem_group(p: Path, cat: str) -> str:
    stem = re.sub(r"(_aug\d+|_copy\d+|_rot\d+|_crop\d+|_front|_back|\(\d+\))$", "", p.stem.lower())
    return f"{cat}:{p.parent.name.lower()}:{stem}"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    seen_sha: Dict[str, str] = {}
    seen_dhash: Dict[str, str] = {}
    excluded_rows: List[dict] = []
    selected_rows: List[dict] = []
    table_summary: List[dict] = []
    format_audit: Dict[str, dict] = {}

    for cat in CATEGORIES:
        raw_auth, raw_manip = 0, 0
        usable_pools = {0: [], 1: []}
        ext_counts = {"Authentic": defaultdict(int), "Manipulated": defaultdict(int)}

        for lbl_dir, lbl_int, lbl_name in [("authentic", 0, "Authentic"), ("fake", 1, "Manipulated")]:
            base = RAW_PHYS / lbl_dir / cat
            if not base.exists():
                continue
            files = sorted([p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}])
            if lbl_int == 0:
                raw_auth = len(files)
            else:
                raw_manip = len(files)

            for p in files:
                ext_counts[lbl_name][p.suffix.lower()] += 1
                h = sha256_file(p)
                if h in seen_sha:
                    excluded_rows.append({"path": str(p.relative_to(PROJECT_ROOT).as_posix()), "category": cat, "label": lbl_name, "reason": "EXACT_SHA256_DUPLICATE"})
                    continue
                try:
                    with Image.open(p) as im:
                        im = ImageOps.exif_transpose(im)
                        w, h_px = im.size
                        if min(w, h_px) < 100:
                            excluded_rows.append({"path": str(p.relative_to(PROJECT_ROOT).as_posix()), "category": cat, "label": lbl_name, "reason": "LOW_RESOLUTION_UNUSABLE"})
                            continue
                        dh = dhash_hex(im)
                except Exception:
                    excluded_rows.append({"path": str(p.relative_to(PROJECT_ROOT).as_posix()), "category": cat, "label": lbl_name, "reason": "CORRUPT_OR_UNREADABLE"})
                    continue

                if dh in seen_dhash:
                    excluded_rows.append({"path": str(p.relative_to(PROJECT_ROOT).as_posix()), "category": cat, "label": lbl_name, "reason": "PERCEPTUAL_NEAR_DUPLICATE_DHASH"})
                    continue

                seen_sha[h] = str(p)
                seen_dhash[dh] = str(p)
                usable_pools[lbl_int].append({
                    "category": cat,
                    "label": lbl_int,
                    "label_name": lbl_name,
                    "group_id": stem_group(p, cat),
                    "orig_ext": p.suffix.lower(),
                    "sha256": h,
                    "dhash": dh,
                    "width": w,
                    "height": h_px,
                    "image_path": str(p.relative_to(PROJECT_ROOT).as_posix()),
                })

        format_audit[cat] = {k: dict(v) for k, v in ext_counts.items()}

        # Group-aware selection up to 100 per class (70:15:15 by unique groups)
        u_auth = len(usable_pools[0])
        u_manip = len(usable_pools[1])
        all_groups = set(r["group_id"] for r in usable_pools[0] + usable_pools[1])
        need_auth = max(0, 100 - u_auth)
        need_manip = max(0, 100 - u_manip)

        table_summary.append({
            "document_category": cat,
            "raw_authentic": raw_auth,
            "raw_manipulated": raw_manip,
            "usable_authentic": u_auth,
            "usable_manipulated": u_manip,
            "independent_source_groups": len(all_groups),
            "additional_samples_needed": f"{need_auth} Auth / {need_manip} Manip",
        })

        for lbl_int in (0, 1):
            pool = usable_pools[lbl_int]
            # Group records by group_id so related images stay together
            by_grp = defaultdict(list)
            for r in pool:
                by_grp[r["group_id"]].append(r)
            grp_keys = list(by_grp.keys())
            rng.shuffle(grp_keys)

            # Cap at 100 images per class without splitting groups
            chosen_grps = []
            cnt = 0
            for gk in grp_keys:
                if cnt >= 100:
                    break
                chosen_grps.append(gk)
                cnt += len(by_grp[gk])

            n_g = len(chosen_grps)
            n_tr = int(round(n_g * 0.70))
            n_va = int(round(n_g * 0.15))
            tr_g = set(chosen_grps[:n_tr])
            va_g = set(chosen_grps[n_tr : n_tr + n_va])
            te_g = set(chosen_grps[n_tr + n_va :])

            for gk in chosen_grps:
                sp = "train" if gk in tr_g else ("val" if gk in va_g else "locked_test")
                for r in by_grp[gk]:
                    selected_rows.append({**r, "split": sp})

    df = pd.DataFrame(selected_rows)
    df.to_csv(OUT_DIR / "manifest_v8_clean.csv", index=False)
    pd.DataFrame(excluded_rows).to_csv(OUT_DIR / "exclusion_manifest_v8.csv", index=False)

    tr_g = set(df.loc[df["split"] == "train", "group_id"])
    va_g = set(df.loc[df["split"] == "val", "group_id"])
    te_g = set(df.loc[df["split"] == "locked_test", "group_id"])

    summary = {
        "table": table_summary,
        "total_selected": len(df),
        "total_excluded": len(excluded_rows),
        "split_counts": {f"{s}|{l}": int(c) for (s, l), c in df.groupby(["split", "label_name"]).size().items()},
        "cross_split_overlap_train_val": len(tr_g & va_g),
        "cross_split_overlap_train_test": len(tr_g & te_g),
        "cross_split_overlap_val_test": len(va_g & te_g),
        "format_audit": format_audit,
    }
    (OUT_DIR / "audit_v8_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
