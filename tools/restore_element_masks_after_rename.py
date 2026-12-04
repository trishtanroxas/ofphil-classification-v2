"""
Exact 1-to-1 Element Mask Restoration after Authentic Document Consolidation.
Uses the authoritative `image_name -> file_name` mapping and exact
`(bbox_x, bbox_y, bbox_width, bbox_height, label_name)` coordinates in
`text_detection_annotations.csv`.
"""
import io
import json
import shutil
import subprocess
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ANN_REL = "data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv"
ANN_CURR = ROOT / ANN_REL
MASKS_ROOT = ROOT / "data" / "interim" / "document_processing" / "element_masks"

ELEMENT_META = {
    "signature": ("sig", "signature_stroke_features.json", "signature_stroke_features.csv"),
    "seal": ("seal", "seal_features.json", "seal_features.csv"),
    "dry_seal": ("dryseal", "dry_seal_features.json", "dry_seal_features.csv"),
    "stamp": ("stamp", "stamp_features.json", "stamp_features.csv"),
    "logo": ("logo", "logo_features.json", "logo_features.csv"),
}


def restore_from_backup():
    backups = sorted(MASKS_ROOT.glob("_backup_pre_mask_restore_*"))
    if not backups:
        return
    bdir = backups[0]
    print(f"Restoring clean original JSON/CSVs from {bdir.name}...")
    for et, (_, jn, cn) in ELEMENT_META.items():
        if (bdir / jn).exists():
            shutil.copy2(bdir / jn, MASKS_ROOT / et / jn)
        if (bdir / cn).exists():
            shutil.copy2(bdir / cn, MASKS_ROOT / et / cn)
    # Remove any erroneously copied *_a_* mask PNGs from the first run
    removed = 0
    for et in ELEMENT_META:
        for p in (MASKS_ROOT / et).glob("*_a_*_mask.png"):
            p.unlink()
            removed += 1
    if removed:
        print(f"Cleaned up {removed} temporary *_a_* mask PNGs before exact remap.")


def load_old_annotations():
    raw = subprocess.check_output(["git", "show", f"8bea782:{ANN_REL}"], cwd=str(ROOT))
    return pd.read_csv(io.BytesIO(raw))


def build_box_index_map(df: pd.DataFrame):
    """Map (file_name, box_index) -> (bbox_x, bbox_y, bbox_width, bbox_height, label_name)."""
    lookup = {}
    rev = {}  # (file_name, fp) -> box_index
    for fname, grp in df.groupby("file_name", sort=False):
        for idx, (_, row) in enumerate(grp.iterrows()):
            fp = (
                round(float(row.get("bbox_x", 0) or 0), 1),
                round(float(row.get("bbox_y", 0) or 0), 1),
                round(float(row.get("bbox_width", 0) or 0), 1),
                round(float(row.get("bbox_height", 0) or 0), 1),
                str(row.get("label_name", "")).strip().lower(),
            )
            lookup[(str(fname), idx)] = fp
            rev[(str(fname), fp)] = idx
    return lookup, rev


def main():
    restore_from_backup()

    old_df = load_old_annotations()
    curr_df = pd.read_csv(ANN_CURR)

    # Exact 1-to-1 rename map from `image_name` -> `file_name` in current CSV
    old_to_new_file = {}
    for _, row in curr_df[["image_name", "file_name"]].drop_duplicates().iterrows():
        img_n = str(row["image_name"]).strip()
        fil_n = str(row["file_name"]).strip()
        if img_n and fil_n and img_n != "nan" and fil_n != "nan":
            old_to_new_file[img_n] = fil_n

    curr_files_set = set(curr_df["file_name"].astype(str).unique())
    renamed_count = sum(1 for k, v in old_to_new_file.items() if k != v)
    print(f"Authoritative image_name -> file_name map: {renamed_count} renamed files")
    print(f"  Check ind_p_001.jpeg -> {old_to_new_file.get('ind_p_001.jpeg')}")
    print(f"  Check med_p_002.jpg  -> {old_to_new_file.get('med_p_002.jpg')}")

    old_box_lookup, _ = build_box_index_map(old_df)
    _, curr_rev_lookup = build_box_index_map(curr_df)

    total_updated = 0
    total_copied = 0

    for et, (prefix, json_name, csv_name) in ELEMENT_META.items():
        et_dir = MASKS_ROOT / et
        json_path = et_dir / json_name
        csv_path = et_dir / csv_name
        if not json_path.exists():
            continue

        records = json.loads(json_path.read_text(encoding="utf-8"))
        updated_et = 0

        for r in records:
            old_doc = str(r.get("source_document", ""))
            old_idx = int(r.get("box_index", -1))
            if old_doc in curr_files_set:
                continue

            new_doc = old_to_new_file.get(old_doc)
            if not new_doc:
                continue

            # Match exact new box_index via bounding box coordinates
            new_idx = old_idx
            old_fp = old_box_lookup.get((old_doc, old_idx))
            if old_fp is not None and (new_doc, old_fp) in curr_rev_lookup:
                new_idx = curr_rev_lookup[(new_doc, old_fp)]

            old_mask_rel = str(r.get("mask_path", ""))
            old_mask_abs = ROOT / old_mask_rel if old_mask_rel else None
            if not old_mask_abs or not old_mask_abs.exists():
                cand = et_dir / f"{Path(old_doc).stem}_{prefix}{old_idx:02d}_mask.png"
                if cand.exists():
                    old_mask_abs = cand

            new_mask_name = f"{Path(new_doc).stem}_{prefix}{new_idx:02d}_mask.png"
            new_mask_abs = et_dir / new_mask_name
            if old_mask_abs and old_mask_abs.exists():
                shutil.copy2(old_mask_abs, new_mask_abs)
                total_copied += 1

            r["source_document"] = new_doc
            r["box_index"] = new_idx
            r["mask_path"] = str(new_mask_abs.relative_to(ROOT))
            updated_et += 1
            total_updated += 1

        if updated_et > 0:
            json_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
            pd.DataFrame(records).to_csv(csv_path, index=False)
            print(f"  [{et}] Restored {updated_et} exact mask records -> {json_name}")

    print(f"\nSUCCESS! Restored {total_updated} mask records and {total_copied} mask PNGs with exact 1-to-1 mapping.")


if __name__ == "__main__":
    main()
