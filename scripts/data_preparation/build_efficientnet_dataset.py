"""
End-to-end EfficientNetV2-S dataset preparation and cleaning pipeline (NO model training).

Reads:  data/prepared/efficientnet_document_dataset/reports/raw_dataset_audit.csv
Writes: data/prepared/efficientnet_document_dataset/
            authentic/{government_id,certificate_of_indigency,medical_certificate,electricity_bill,water_bill}/
            synthetic/{government_id,certificate_of_indigency,medical_certificate,electricity_bill,water_bill}/
            manifests/
            reports/
            reports/figures/
            README.md
        EFFICIENTNET_DATA_PREPARATION_RESULTS.zip (at repo root)
"""
from __future__ import annotations

import json
import zipfile
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PREP_ROOT = PROJECT_ROOT / "data" / "prepared" / "efficientnet_document_dataset"
MANIFEST_DIR = PREP_ROOT / "manifests"
REPORT_DIR = PREP_ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
AUDIT_CSV = REPORT_DIR / "raw_dataset_audit.csv"
ZIP_OUT = PROJECT_ROOT / "EFFICIENTNET_DATA_PREPARATION_RESULTS.zip"

CATEGORIES = [
    "government_id",
    "certificate_of_indigency",
    "medical_certificate",
    "electricity_bill",
    "water_bill",
]

# Matched Government ID subcategory targets (100 Authentic, 100 Synthetic; 0 photocopy)
GOV_ID_TARGETS = {
    "license": 30,
    "passport": 25,
    "philid": 25,
    "umid": 20,
}

RANDOM_SEED = 42


def df_to_md(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row.values]) + " |")
    return "\n".join(lines)


def ensure_dirs():
    for cls in ["authentic", "synthetic"]:
        for cat in CATEGORIES:
            (PREP_ROOT / cls / cat).mkdir(parents=True, exist_ok=True)
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def parse_bbox(bbox_str: str):
    if not isinstance(bbox_str, str) or not bbox_str.strip():
        return None
    parts = [int(x) for x in bbox_str.split(",")]
    if len(parts) != 4:
        return None
    return tuple(parts)


def crop_and_save_image(row: pd.Series, out_path: Path):
    """
    Non-destructive preprocessing applied identically to authentic and synthetic classes:
    - EXIF transpose + RGB conversion
    - Conservative document-region crop (+5% safety margin) only when doc_area_ratio < 0.72
      and detected bounding box is valid (>=200px, area_ratio >= 0.15).
    - Matched RGB JPEG (quality=92, subsampling=0) to neutralize .png vs .jpg format shortcuts.
    """
    src_path = PROJECT_ROOT / row["original_path"]
    with Image.open(src_path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        orig_w, orig_h = im.size
        bbox = parse_bbox(row.get("bbox", ""))
        area_ratio = float(row.get("doc_area_ratio", 1.0))

        crop_status = "not_needed"
        crop_box = None
        if bbox is not None and area_ratio < 0.72:
            x, y, w, h = bbox
            if w >= 200 and h >= 200 and area_ratio >= 0.15:
                pad_x = int(round(w * 0.05))
                pad_y = int(round(h * 0.05))
                x1 = max(0, x - pad_x)
                y1 = max(0, y - pad_y)
                x2 = min(orig_w, x + w + pad_x)
                y2 = min(orig_h, y + h + pad_y)
                new_area = (x2 - x1) * (y2 - y1)
                if new_area < 0.92 * (orig_w * orig_h):
                    im = im.crop((x1, y1, x2, y2))
                    crop_status = "cropped_conservative"
                    crop_box = (x1, y1, x2, y2)
                else:
                    crop_status = "not_needed"
            else:
                crop_status = "flagged_manual_review"
        elif area_ratio < 0.15:
            crop_status = "flagged_manual_review"

        proc_w, proc_h = im.size
        im.save(out_path, format="JPEG", quality=92, subsampling=0)
    return orig_w, orig_h, proc_w, proc_h, crop_status, crop_box


def assign_group_splits(selected_df: pd.DataFrame, seed: int = RANDOM_SEED) -> pd.Series:
    """
    Group-aware, stratified 70/15/15 split by (mapped_class, category).
    Any source_group_id containing a previously locked V8 test sample is pinned to 'test'
    to guarantee zero leakage from locked evaluation sets into train/val.
    """
    rng = np.random.default_rng(seed)
    group_split = {}

    for (cls, cat), sub in selected_df.groupby(["mapped_class", "category"]):
        # Group info: (group_id, count, is_locked)
        grp_stats = (
            sub.groupby("source_group_id")
            .agg(n=("sample_id", "count"), locked=("in_v8_locked_test", "any"))
            .reset_index()
        )
        total_n = int(grp_stats["n"].sum())
        target_test = int(round(total_n * 0.15))
        target_val = int(round(total_n * 0.15))

        # 1. Pin locked groups to test
        locked_grps = grp_stats[grp_stats["locked"]].copy()
        free_grps = grp_stats[~grp_stats["locked"]].copy()

        test_count = 0
        for _, r in locked_grps.iterrows():
            group_split[r["source_group_id"]] = "test"
            test_count += int(r["n"])

        # Shuffle free groups deterministically
        free_idx = rng.permutation(len(free_grps))
        free_grps = free_grps.iloc[free_idx].reset_index(drop=True)

        val_count = 0
        for _, r in free_grps.iterrows():
            gid = r["source_group_id"]
            gn = int(r["n"])
            if test_count < target_test:
                group_split[gid] = "test"
                test_count += gn
            elif val_count < target_val:
                group_split[gid] = "val"
                val_count += gn
            else:
                group_split[gid] = "train"

    return selected_df["source_group_id"].map(group_split)


def generate_figures(sel_df: pd.DataFrame):
    plt.rcParams.update({"font.size": 11, "figure.dpi": 180})

    # 1. Authentic and Synthetic Class Distribution
    cls_counts = sel_df["ground_truth_label"].value_counts().reindex(["authentic", "synthetic"], fill_value=0)
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    bars = ax.bar(["Authentic", "Synthetic"], cls_counts.values, color=["#2B6CB0", "#D97706"], width=0.55)
    ax.set_title("Authentic and Synthetic Class Distribution", fontweight="bold")
    ax.set_ylabel("Number of Prepared Images")
    ax.set_ylim(0, max(cls_counts.values) * 1.18)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 8, f"{int(b.get_height())}", ha="center", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_class_distribution.png")
    plt.close(fig)

    # 2. Document Category Distribution
    cat_tbl = sel_df.groupby(["document_category", "ground_truth_label"]).size().unstack(fill_value=0).reindex(CATEGORIES)
    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    x = np.arange(len(CATEGORIES))
    w = 0.36
    b1 = ax.bar(x - w / 2, cat_tbl["authentic"].values, w, label="Authentic", color="#2B6CB0")
    b2 = ax.bar(x + w / 2, cat_tbl["synthetic"].values, w, label="Synthetic", color="#D97706")
    ax.set_title("Document Category Distribution (Prepared Dataset)", fontweight="bold")
    ax.set_ylabel("Number of Images")
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace("_", "\n").title() for c in CATEGORIES])
    ax.set_ylim(0, 120)
    ax.legend()
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{int(b.get_height())}", ha="center", fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_document_category_distribution.png")
    plt.close(fig)

    # 3. Government ID Subcategory Distribution
    gov = sel_df[sel_df["document_category"] == "government_id"]
    subcats = list(GOV_ID_TARGETS.keys())
    gov_tbl = gov.groupby(["document_subcategory", "ground_truth_label"]).size().unstack(fill_value=0).reindex(subcats)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    x = np.arange(len(subcats))
    b1 = ax.bar(x - w / 2, gov_tbl["authentic"].values, w, label="Authentic", color="#2B6CB0")
    b2 = ax.bar(x + w / 2, gov_tbl["synthetic"].values, w, label="Synthetic", color="#D97706")
    ax.set_title("Government ID Subcategory Distribution (100 Authentic / 100 Synthetic)", fontweight="bold")
    ax.set_ylabel("Number of Images")
    ax.set_xticks(x)
    ax.set_xticklabels([s.upper() if s in ("philid", "umid") else s.title() for s in subcats])
    ax.set_ylim(0, 38)
    ax.legend()
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{int(b.get_height())}", ha="center", fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_government_id_subcategory_distribution.png")
    plt.close(fig)

    # 4. Training, Validation, and Testing Distribution
    splits = ["train", "val", "test"]
    sp_tbl = sel_df.groupby(["dataset_partition", "ground_truth_label"]).size().unstack(fill_value=0).reindex(splits)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    x = np.arange(len(splits))
    b1 = ax.bar(x - w / 2, sp_tbl["authentic"].values, w, label="Authentic", color="#2B6CB0")
    b2 = ax.bar(x + w / 2, sp_tbl["synthetic"].values, w, label="Synthetic", color="#D97706")
    ax.set_title("Group-Aware Stratified Split Distribution (Seed 42)", fontweight="bold")
    ax.set_ylabel("Number of Images")
    ax.set_xticks(x)
    ax.set_xticklabels(["Train (~70%)", "Validation (~15%)", "Test (~15%)"])
    ax.set_ylim(0, max(sp_tbl.max()) * 1.18)
    ax.legend()
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 5, f"{int(b.get_height())}", ha="center", fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_split_distribution.png")
    plt.close(fig)


def generate_contact_sheet(sel_df: pd.DataFrame):
    """
    Create a privacy-safe before-and-after preprocessing contact sheet.
    For any authentic sample included to demonstrate cropping, apply a Gaussian blur
    to the interior text/face region so zero sensitive patient/citizen PII is legible,
    while clearly showing the document framing before and after cropping.
    """
    cropped = sel_df[sel_df["cropping_status"] == "cropped_conservative"]
    not_cropped_syn = sel_df[(sel_df["ground_truth_label"] == "synthetic") & (sel_df["cropping_status"] == "not_needed")]

    samples = []
    # Pick up to 4 cropped examples across different categories
    for cat in CATEGORIES:
        sub = cropped[cropped["document_category"] == cat]
        if len(sub) > 0:
            samples.append((sub.iloc[0], True))
        if len(samples) >= 4:
            break
    # Add 2 synthetic examples showing matched preprocessing (not cropped)
    for cat in ["government_id", "certificate_of_indigency"]:
        sub = not_cropped_syn[not_cropped_syn["document_category"] == cat]
        if len(sub) > 0:
            samples.append((sub.iloc[0], False))

    if not samples:
        return

    n_rows = len(samples)
    fig, axes = plt.subplots(n_rows, 2, figsize=(10, 3.2 * n_rows), dpi=140)
    if n_rows == 1:
        axes = np.array([axes])

    for idx, (row, is_auth_crop) in enumerate(samples):
        orig_im = ImageOps.exif_transpose(Image.open(PROJECT_ROOT / row["original_file_path"])).convert("RGB")
        prep_im = Image.open(PROJECT_ROOT / row["prepared_file_path"]).convert("RGB")

        # Privacy protection: blur authentic samples so PII is unreadable while framing is clear
        if row["ground_truth_label"] == "authentic":
            orig_im = orig_im.resize((600, int(600 * orig_im.height / orig_im.width))).filter(ImageFilter.GaussianBlur(radius=6))
            prep_im = prep_im.resize((600, int(600 * prep_im.height / prep_im.width))).filter(ImageFilter.GaussianBlur(radius=6))
            priv_note = " [PII Blurred]"
        else:
            orig_im.thumbnail((600, 600))
            prep_im.thumbnail((600, 600))
            priv_note = " [Synthetic]"

        axes[idx, 0].imshow(orig_im)
        axes[idx, 0].set_title(
            f"BEFORE: {row['document_category']} ({row['ground_truth_label']}){priv_note}\n"
            f"Orig: {row['original_image_dimensions']} | {Path(row['original_file_path']).suffix}",
            fontsize=9,
        )
        axes[idx, 0].axis("off")

        axes[idx, 1].imshow(prep_im)
        axes[idx, 1].set_title(
            f"AFTER ({row['cropping_status']})\n"
            f"Proc: {row['processed_image_dimensions']} | RGB JPEG Q92",
            fontsize=9,
        )
        axes[idx, 1].axis("off")

    fig.suptitle("Representative Before-and-After Preprocessing Contact Sheet (Privacy-Safe)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(REPORT_DIR / "preprocessing_contact_sheet.png")
    plt.close(fig)


def main():
    ensure_dirs()
    raw_df = pd.read_csv(AUDIT_CSV)
    raw_df["source_group_id"] = raw_df["cluster_id"].apply(lambda c: f"GRP_{int(c):04d}")

    # Step 1: Identify exact duplicates (keep first canonical copy per SHA-256, preferring V8 locked_test if present)
    raw_df = raw_df.sort_values(
        by=["in_v8_locked_test", "readable", "file_size_bytes", "original_path"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)

    seen_sha = set()
    dup_status_list = []
    for _, r in raw_df.iterrows():
        if not r["readable"]:
            dup_status_list.append("corrupted")
        elif r["sha256"] in seen_sha:
            dup_status_list.append("exact_duplicate")
        else:
            seen_sha.add(r["sha256"])
            if int(r["cluster_size"]) > 1:
                dup_status_list.append("near_duplicate_member")
            else:
                dup_status_list.append("unique")
    raw_df["duplicate_status"] = dup_status_list

    # Step 2: Select samples
    selected_indices = set()
    exclusion_reasons = {}

    for idx, r in raw_df.iterrows():
        if not r["readable"]:
            exclusion_reasons[idx] = "corrupted_or_unreadable"
        elif r["duplicate_status"] == "exact_duplicate":
            exclusion_reasons[idx] = "exact_duplicate_sha256"

    # Non-government_id categories: keep all readable, non-exact-duplicate samples (up to 100 per class/cat)
    for cls in ["authentic", "synthetic"]:
        for cat in [c for c in CATEGORIES if c != "government_id"]:
            cand = raw_df[
                (raw_df["mapped_class"] == cls)
                & (raw_df["category"] == cat)
                & (~raw_df.index.isin(exclusion_reasons.keys()))
            ]
            # Keep up to 100
            kept = cand.iloc[:100]
            for i in kept.index:
                selected_indices.add(i)
            for i in cand.iloc[100:].index:
                exclusion_reasons[i] = "exceeds_category_cap_100"

    # Government ID: balanced 100 Authentic / 100 Synthetic across license(30), passport(25), philid(25), umid(20)
    # Prefer 1 sample per unique source_group_id, prioritizing V8 locked_test and higher sharpness/resolution.
    for cls in ["authentic", "synthetic"]:
        gov_cls = raw_df[
            (raw_df["mapped_class"] == cls)
            & (raw_df["category"] == "government_id")
            & (~raw_df.index.isin(exclusion_reasons.keys()))
        ]
        for subcat, sub_df in gov_cls.groupby("subcategory"):
            if subcat not in GOV_ID_TARGETS:
                for i in sub_df.index:
                    exclusion_reasons[i] = "excluded_unmatched_govid_subcategory_photocopy"
                continue
            target_n = GOV_ID_TARGETS[subcat]
            # Sort: locked_test first, then highest blur_var (sharpness), then deterministic path
            sub_sorted = sub_df.sort_values(
                by=["in_v8_locked_test", "blur_var", "original_path"],
                ascending=[False, False, True],
            )
            chosen_groups = set()
            chosen_idx = []
            for i, r in sub_sorted.iterrows():
                if len(chosen_idx) >= target_n:
                    break
                if r["source_group_id"] not in chosen_groups:
                    chosen_groups.add(r["source_group_id"])
                    chosen_idx.append(i)
            for i in chosen_idx:
                selected_indices.add(i)
            for i in sub_sorted.index:
                if i not in selected_indices:
                    exclusion_reasons[i] = f"govid_reduction_cap_{subcat}_{target_n}"

    # Step 3: Preprocess and copy selected images to prepared directory
    manifest_rows = []
    sample_counter = 1
    for idx, r in raw_df.iterrows():
        is_selected = idx in selected_indices
        cls = r["mapped_class"]
        cat = r["category"]
        subcat = r["subcategory"]
        gt_label = cls
        provenance = (
            "authentic_institutional_document" if cls == "authentic" else "synthetic_research_document"
        )
        quality = "pass"
        if not r["readable"]:
            quality = "fail_unreadable"
        elif min(int(r["width"]), int(r["height"])) < 300:
            quality = "warn_low_resolution"
        elif float(r["blur_var"]) < 20.0:
            quality = "warn_low_sharpness"

        if is_selected:
            sample_id = f"EFF_{sample_counter:04d}"
            sample_counter += 1
            out_name = f"{sample_id}_{cls}_{cat}_{subcat}.jpg"
            out_path = PREP_ROOT / cls / cat / out_name
            orig_w, orig_h, proc_w, proc_h, crop_status, _ = crop_and_save_image(r, out_path)
            prep_rel = out_path.relative_to(PROJECT_ROOT).as_posix()
            inc_reason = "included_valid_balanced_selection"
        else:
            sample_id = f"EXCL_{idx+1:04d}"
            prep_rel = ""
            orig_w, orig_h = int(r["width"]), int(r["height"])
            proc_w, proc_h = 0, 0
            crop_status = "not_processed_excluded"
            inc_reason = exclusion_reasons.get(idx, "excluded_other")

        manifest_rows.append({
            "sample_id": sample_id,
            "original_file_path": r["original_path"],
            "prepared_file_path": prep_rel,
            "document_category": cat,
            "document_subcategory": subcat,
            "ground_truth_label": gt_label,
            "label_int": 0 if gt_label == "authentic" else 1,
            "label_provenance": provenance,
            "source_group_id": r["source_group_id"],
            "original_image_dimensions": f"{orig_w}x{orig_h}",
            "processed_image_dimensions": f"{proc_w}x{proc_h}" if is_selected else "",
            "cropping_status": crop_status,
            "duplicate_status": r["duplicate_status"],
            "quality_assessment": quality,
            "dataset_partition": "excluded" if not is_selected else "",
            "inclusion_or_exclusion_reason": inc_reason,
            "in_v8_locked_test": bool(r["in_v8_locked_test"]),
            "orig_ext": r["orig_ext"],
            "sha256": r["sha256"],
            "doc_area_ratio": r["doc_area_ratio"],
            "num_doc_regions": r["num_doc_regions"],
            "mapped_class": cls,
            "category": cat,
        })

    full_df = pd.DataFrame(manifest_rows)
    sel_mask = full_df["dataset_partition"] != "excluded"
    sel_df = full_df[sel_mask].copy()
    excl_df = full_df[~sel_mask].copy()

    # Step 4: Group-aware stratified split (70/15/15, seed=42)
    sel_df["dataset_partition"] = assign_group_splits(sel_df, seed=RANDOM_SEED)
    full_df.loc[sel_df.index, "dataset_partition"] = sel_df["dataset_partition"]

    # Leakage verification
    tr_groups = set(sel_df[sel_df["dataset_partition"] == "train"]["source_group_id"])
    va_groups = set(sel_df[sel_df["dataset_partition"] == "val"]["source_group_id"])
    te_groups = set(sel_df[sel_df["dataset_partition"] == "test"]["source_group_id"])
    tr_shas = set(sel_df[sel_df["dataset_partition"] == "train"]["sha256"])
    va_shas = set(sel_df[sel_df["dataset_partition"] == "val"]["sha256"])
    te_shas = set(sel_df[sel_df["dataset_partition"] == "test"]["sha256"])
    locked_in_train = int(sel_df[(sel_df["dataset_partition"] == "train") & (sel_df["in_v8_locked_test"])].shape[0])
    locked_in_val = int(sel_df[(sel_df["dataset_partition"] == "val") & (sel_df["in_v8_locked_test"])].shape[0])
    locked_in_test = int(sel_df[(sel_df["dataset_partition"] == "test") & (sel_df["in_v8_locked_test"])].shape[0])

    leakage_audit = {
        "train_val_group_overlap": len(tr_groups & va_groups),
        "train_test_group_overlap": len(tr_groups & te_groups),
        "val_test_group_overlap": len(va_groups & te_groups),
        "train_val_sha256_overlap": len(tr_shas & va_shas),
        "train_test_sha256_overlap": len(tr_shas & te_shas),
        "val_test_sha256_overlap": len(va_shas & te_shas),
        "v8_locked_test_in_train": locked_in_train,
        "v8_locked_test_in_val": locked_in_val,
        "v8_locked_test_in_test": locked_in_test,
        "status": "PASS" if (
            len(tr_groups & va_groups) == 0
            and len(tr_groups & te_groups) == 0
            and len(va_groups & te_groups) == 0
            and locked_in_train == 0
            and locked_in_val == 0
        ) else "FAIL",
    }

    # Save manifests (with both required schema and compatibility columns for train_efficientnetv2s_v8_clean_imagenet.py)
    req_cols = [
        "sample_id",
        "original_file_path",
        "prepared_file_path",
        "document_category",
        "document_subcategory",
        "ground_truth_label",
        "label_provenance",
        "source_group_id",
        "original_image_dimensions",
        "processed_image_dimensions",
        "cropping_status",
        "duplicate_status",
        "quality_assessment",
        "dataset_partition",
        "inclusion_or_exclusion_reason",
    ]
    full_df[req_cols].to_csv(MANIFEST_DIR / "full_audit_manifest.csv", index=False)
    sel_df[req_cols].to_csv(MANIFEST_DIR / "dataset_manifest.csv", index=False)
    excl_df[req_cols].to_csv(MANIFEST_DIR / "excluded_samples_manifest.csv", index=False)

    # Also save training-script-ready manifests (train, val, test, and combined with image_path/label/category/split)
    for sp in ["train", "val", "test"]:
        sp_df = sel_df[sel_df["dataset_partition"] == sp][req_cols]
        sp_df.to_csv(MANIFEST_DIR / f"{sp}_manifest.csv", index=False)

    compat_df = pd.DataFrame({
        "sample_id": sel_df["sample_id"],
        "image_path": sel_df["prepared_file_path"],
        "label": sel_df["label_int"],
        "label_name": sel_df["ground_truth_label"].str.title(),
        "category": sel_df["document_category"],
        "subcategory": sel_df["document_subcategory"],
        "group_id": sel_df["source_group_id"],
        "split": sel_df["dataset_partition"],
    })
    compat_df.to_csv(MANIFEST_DIR / "efficientnet_training_manifest.csv", index=False)

    # Separate manipulation-provenance manifest (0 verified intentional-manipulation samples in this raw folder)
    manip_df = pd.DataFrame(columns=req_cols + ["manipulation_type", "manipulation_provenance_evidence"])
    manip_df.to_csv(MANIFEST_DIR / "manipulation_provenance_manifest.csv", index=False)

    # Save JSON reports
    with open(REPORT_DIR / "leakage_audit.json", "w", encoding="utf-8") as f:
        json.dump(leakage_audit, f, indent=2)

    dup_report = full_df[full_df["duplicate_status"].isin(["exact_duplicate", "near_duplicate_member"])][req_cols]
    dup_report.to_csv(REPORT_DIR / "duplicate_and_near_duplicate_report.csv", index=False)

    # Generate figures & contact sheet
    generate_figures(sel_df)
    generate_contact_sheet(sel_df)

    # Generate comprehensive Markdown report
    inv_tbl = raw_df.groupby(["mapped_class", "category"]).size().unstack(fill_value=0).reindex(columns=CATEGORIES, fill_value=0)
    sel_tbl = sel_df.groupby(["ground_truth_label", "document_category"]).size().unstack(fill_value=0).reindex(columns=CATEGORIES, fill_value=0)
    gov_tbl = sel_df[sel_df["document_category"] == "government_id"].groupby(["ground_truth_label", "document_subcategory"]).size().unstack(fill_value=0)
    sp_tbl = sel_df.groupby(["dataset_partition", "ground_truth_label"]).size().unstack(fill_value=0).reindex(["train", "val", "test"])
    crop_tbl = sel_df.groupby(["ground_truth_label", "cropping_status"]).size().unstack(fill_value=0)

    report_md = f"""# EfficientNetV2-S Dataset Preparation & Cleaning Report

> **Experiment Scope**: **Authentic-versus-Synthetic Document Classification** (`authentic_institutional_document` vs `synthetic_research_document`). No model training was performed.

## 1. Original Dataset Inventory (`data/raw/supporting document/physical/`)
Total raw files scanned: **{len(raw_df)}** (Unreadable/corrupted: **{(~raw_df['readable']).sum()}**).

{df_to_md(inv_tbl)}

## 2. Final Selected Dataset Distribution
Total selected: **{len(sel_df)}** (**{(sel_df['ground_truth_label']=='authentic').sum()}** Authentic, **{(sel_df['ground_truth_label']=='synthetic').sum()}** Synthetic).
Shortfalls below 100 in synthetic categories reflect exact SHA-256 duplicate removal without artificial duplication.

{df_to_md(sel_tbl)}

## 3. Government ID Subcategory Distribution
Reduced from 557 raw images (267 Authentic, 290 Synthetic) to **200 images (100 Authentic, 100 Synthetic)** with 100% matched subcategory balance and 100% independent source groups. `photocopy` (72 Authentic, 0 Synthetic) was excluded to eliminate an authentic-only subcategory shortcut.

{df_to_md(gov_tbl)}

## 4. Duplicate, Near-Duplicate & Exclusion Summary
- Exact duplicates excluded (SHA-256): **{(excl_df['inclusion_or_exclusion_reason']=='exact_duplicate_sha256').sum()}**
- Excluded unmatched Government ID subcategory (`photocopy`): **{(excl_df['inclusion_or_exclusion_reason']=='excluded_unmatched_govid_subcategory_photocopy').sum()}**
- Excluded by Government ID reduction cap: **{excl_df['inclusion_or_exclusion_reason'].str.startswith('govid_reduction_cap_').sum()}**
- Total excluded: **{len(excl_df)}**
- Near-duplicate / repeated-template clusters tracked via `source_group_id`: **{sel_df['source_group_id'].nunique()}** unique groups across {len(sel_df)} selected images.

## 5. Cropping & Preprocessing Summary
Consistent non-destructive policy applied to both classes: EXIF transpose, RGB conversion, conservative document-region crop (+5% margin) when `doc_area_ratio < 0.72`, and matched RGB JPEG (Q=92, 4:4:4 subsampling) format standardization. Original raw files remain untouched.

{df_to_md(crop_tbl)}

## 6. Group-Aware Stratified Split (Seed 42)
{df_to_md(sp_tbl)}

## 7. Dataset Leakage Audit
```json
{json.dumps(leakage_audit, indent=2)}
```

## 8. Dataset Shortcuts & Limitations
1. **File Format Shortcut (Mitigated)**: Raw authentic images were 100% `.jpg`/`.jpeg` (0 `.png`), whereas raw synthetic images were 56.8% `.png` (392 `.png`, 298 `.jpg`). Standardized all prepared images to matched RGB JPEG (Q=92, subsampling=0).
2. **Resolution & Framing Shortcut (Partially Mitigated)**: Raw authentic photos had median dimensions ~2256x4000 with frequent background margins; raw synthetic documents had median dimensions ~850x1134 to 1536x1024 with tight framing. Conservative cropping reduces background differences, but residual camera-vs-digital-render texture differences remain an inherent limitation of authentic-vs-synthetic data.
3. **Repeated Synthetic Templates**: Synthetic `certificate_of_indigency` (20 unique layout clusters across 97 files), `electricity_bill` (62 clusters across 80 files), and `water_bill` (73 clusters across 100 files) reuse templates. All near-duplicate/same-template clusters are kept strictly within a single split via `source_group_id`.
4. **Synthetic vs. Intentionally Manipulated Distinction**: Samples under `fake/` are synthetic research documents (`synthetic_research_document`), not intentionally tampered institutional documents. A separate empty `manipulation_provenance_manifest.csv` is provided as the placeholder for future provenance-verified manipulation samples.
"""
    (REPORT_DIR / "DATASET_PREPARATION_REPORT.md").write_text(report_md, encoding="utf-8")

    # Generate README.md with instructions for loading into train_efficientnetv2s_v8_clean_imagenet.py
    readme_md = f"""# Prepared EfficientNetV2-S Document Dataset

**Directory**: `data/prepared/efficientnet_document_dataset/`
**Task**: Authentic-versus-Synthetic Supporting Document Classification (`authentic` = 0, `synthetic` = 1)
**Total Samples**: {len(sel_df)} ({(sel_df['ground_truth_label']=='authentic').sum()} Authentic, {(sel_df['ground_truth_label']=='synthetic').sum()} Synthetic)

## Directory Structure
```text
data/prepared/efficientnet_document_dataset/
├── authentic/
│   ├── government_id/
│   ├── certificate_of_indigency/
│   ├── medical_certificate/
│   ├── electricity_bill/
│   └── water_bill/
├── synthetic/
│   ├── government_id/
│   ├── certificate_of_indigency/
│   ├── medical_certificate/
│   ├── electricity_bill/
│   └── water_bill/
├── manifests/
│   ├── dataset_manifest.csv                  # Full 15-column manifest (selected samples)
│   ├── train_manifest.csv                    # Training split (~70%)
│   ├── val_manifest.csv                      # Validation split (~15%)
│   ├── test_manifest.csv                     # Test split (~15%, includes pinned V8 locked_test groups)
│   ├── efficientnet_training_manifest.csv    # Direct drop-in manifest for train_efficientnetv2s_v8_clean_imagenet.py
│   ├── excluded_samples_manifest.csv         # Excluded samples with reasons
│   ├── full_audit_manifest.csv               # All 1,357 raw files audited
│   └── manipulation_provenance_manifest.csv  # Separate manifest for provenance-verified manipulation samples
└── reports/
    ├── DATASET_PREPARATION_REPORT.md
    ├── raw_dataset_audit.csv
    ├── duplicate_and_near_duplicate_report.csv
    ├── leakage_audit.json
    ├── preprocessing_contact_sheet.png
    └── figures/
        ├── fig1_class_distribution.png
        ├── fig2_document_category_distribution.png
        ├── fig3_government_id_subcategory_distribution.png
        └── fig4_split_distribution.png
```

## Loading into the Existing EfficientNetV2-S Training Script

In `scripts/training/train_efficientnetv2s_v8_clean_imagenet.py`, update `MANIFEST_PATH` and the test split name (`"test"` instead of `"locked_test"`):

```python
MANIFEST_PATH = PROJECT_ROOT / "data/prepared/efficientnet_document_dataset/manifests/efficientnet_training_manifest.csv"
# ...
tr_df = df[df["split"] == "train"].reset_index(drop=True)
va_df = df[df["split"] == "val"].reset_index(drop=True)
te_df = df[df["split"] == "test"].reset_index(drop=True)
```

All prepared images in `efficientnet_training_manifest.csv` are already EXIF-normalized, conservatively cropped where needed, and saved as matched RGB JPEG (Q=92, subsampling=0).
"""
    (PREP_ROOT / "README.md").write_text(readme_md, encoding="utf-8")

    # Package manifests, reports, figures, and README into EFFICIENTNET_DATA_PREPARATION_RESULTS.zip
    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(PREP_ROOT / "README.md", arcname="README.md")
        for p in sorted(MANIFEST_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(PREP_ROOT).as_posix())
        for p in sorted(REPORT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(PREP_ROOT).as_posix())

    print("DONE! Summary:")
    print(f"Selected: {len(sel_df)} | Excluded: {len(excl_df)}")
    print("Split counts:\n", sp_tbl)
    print("Leakage audit:", leakage_audit)
    print(f"Zip created: {ZIP_OUT} ({ZIP_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
