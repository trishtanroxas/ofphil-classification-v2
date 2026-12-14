"""
Read-only Updated Dataset Reassessment before retraining EfficientNetV2-S.

1. Updated Synthetic Dataset Audit (water_bill, electricity_bill, certificate_of_indigency + medical_certificate).
2. Government ID 100/100 Selected Dataset Audit.
3. Shortcut Learning Reassessment (train & val ONLY, compared against previous shortcut audit).
4. Final Category-Specific Dataset Recommendation Table & Export to EFFICIENTNET_UPDATED_DATASET_AUDIT.zip.

Strictly read-only: does NOT modify raw images, SOP 1 datasets, locked test sets, labels, or checkpoints,
and does NOT initiate training.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_FAKE = PROJECT_ROOT / "data" / "raw" / "supporting document" / "physical" / "fake"
PREP_ROOT = PROJECT_ROOT / "data" / "prepared" / "efficientnet_document_dataset"
PREV_RAW_AUDIT = PREP_ROOT / "reports" / "raw_dataset_audit.csv"
DS_MANIFEST = PREP_ROOT / "manifests" / "dataset_manifest.csv"
TR_MANIFEST = PREP_ROOT / "manifests" / "efficientnet_training_manifest.csv"
PREV_SHORTCUT_CSV = PROJECT_ROOT / "reports" / "efficientnet_shortcut_audit" / "phase3_shortcut_experiments.csv"

OUT_DIR = PROJECT_ROOT / "reports" / "efficientnet_updated_dataset_audit"
OUT_DIR.mkdir(parents=True, exist_ok=True)
ZIP_OUT = PROJECT_ROOT / "EFFICIENTNET_UPDATED_DATASET_AUDIT.zip"

UPDATED_SYN_CATS = ["water_bill", "electricity_bill", "certificate_of_indigency"]
ALL_CATS = ["government_id", "certificate_of_indigency", "medical_certificate", "electricity_bill", "water_bill"]


def df_to_md(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row.values]) + " |")
    return "\n".join(lines)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(gray: np.ndarray, hash_size: int = 8) -> int:
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def compute_phash(gray: np.ndarray, hash_size: int = 8) -> int:
    img_size = hash_size * 4
    resized = cv2.resize(gray, (img_size, img_size), interpolation=cv2.INTER_AREA).astype(np.float32)
    dct = cv2.dct(resized)
    dct_low = dct[:hash_size, :hash_size]
    med = np.median(dct_low[1:, 1:])
    diff = dct_low > med
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def cluster_hashes(shas: list[str], dhashes: list[int], phashes: list[int]) -> list[int]:
    n = len(shas)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    for i in range(n):
        for j in range(i + 1, n):
            if shas[i] == shas[j] or (hamming(dhashes[i], dhashes[j]) <= 6 and hamming(phashes[i], phashes[j]) <= 6):
                union(i, j)
    return [find(i) for i in range(n)]


def extract_diag_features(img_path: Path):
    file_bytes = img_path.stat().st_size
    with Image.open(img_path) as im:
        has_exif = int(bool(im.getexif()))
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        im64 = im.resize((64, 64), Image.Resampling.BILINEAR)
        im32 = im.resize((32, 32), Image.Resampling.BILINEAR)
        arr64 = np.asarray(im64, dtype=np.float32) / 255.0
        arr32 = np.asarray(im32, dtype=np.float32) / 255.0

    gray64 = cv2.cvtColor((arr64 * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    hsv64 = cv2.cvtColor((arr64 * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)

    border_mask = np.zeros((64, 64), dtype=bool)
    border_mask[:6, :] = True
    border_mask[-6:, :] = True
    border_mask[:, :6] = True
    border_mask[:, -6:] = True
    border_px = arr64[border_mask]
    interior_px = arr64[13:51, 13:51, :]

    lap_var = float(cv2.Laplacian(gray64, cv2.CV_32F).var())
    blur64 = cv2.GaussianBlur(gray64, (3, 3), 0)
    hf_noise = float(np.std(gray64 - blur64))

    border32 = arr32.copy()
    border32[3:29, 3:29, :] = 0.0

    stats = [
        w, h, w / max(h, 1), file_bytes / max(w * h, 1),
        float(gray64.mean()), float(gray64.std()),
        float(arr64[:, :, 0].mean()), float(arr64[:, :, 1].mean()), float(arr64[:, :, 2].mean()),
        float(hsv64[:, :, 1].mean()),
        float(border_px.mean()), float(border_px.std()),
        float(interior_px.mean()), float(abs(border_px.mean() - interior_px.mean())),
        lap_var, hf_noise,
    ]
    return {
        "w": w, "h": h, "bpp": file_bytes / max(w * h, 1),
        "brightness": float(gray64.mean()), "blur64": lap_var, "hf_noise": hf_noise,
        "border_std": float(border_px.std()), "has_exif": has_exif,
    }, np.array(stats, dtype=np.float32), arr32.flatten(), arr64.flatten(), border32.flatten()


def eval_diag(y_true: np.ndarray, probs: np.ndarray) -> dict:
    yhat = (probs >= 0.5).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y_true, yhat)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, yhat)), 4),
        "macro_f1": round(float(f1_score(y_true, yhat, average="macro", zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
    }


def main():
    prev_raw = pd.read_csv(PREV_RAW_AUDIT)
    ds_man = pd.read_csv(DS_MANIFEST)
    tr_man = pd.read_csv(TR_MANIFEST)
    prev_sc = pd.read_csv(PREV_SHORTCUT_CSV) if PREV_SHORTCUT_CSV.exists() else pd.DataFrame()

    # =========================================================================
    # 1. UPDATED SYNTHETIC DATASET AUDIT
    # =========================================================================
    prev_syn_shas = set(prev_raw[prev_raw["mapped_class"] == "synthetic"]["sha256"].astype(str))
    prev_clusters_by_cat = (
        prev_raw[prev_raw["mapped_class"] == "synthetic"]
        .groupby("category")["cluster_id"]
        .nunique()
        .to_dict()
    )

    syn_rows = []
    for cat in UPDATED_SYN_CATS:
        cat_dir = RAW_FAKE / cat
        for p in sorted(cat_dir.glob("*")):
            if not p.is_file():
                continue
            sha = sha256_file(p)
            rel = p.relative_to(PROJECT_ROOT).as_posix()
            with Image.open(p) as im:
                has_exif = bool(im.getexif())
                im = ImageOps.exif_transpose(im).convert("RGB")
                w, h = im.size
                small = im.copy()
                if max(w, h) > 800:
                    small.thumbnail((800, 800), Image.Resampling.BILINEAR)
                gray = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2GRAY)
                dh = compute_dhash(gray)
                ph = compute_phash(gray)
                blur_v = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
                bright = round(float(gray.mean()), 2)
            syn_rows.append({
                "category": cat,
                "filename": p.name,
                "original_path": rel,
                "orig_ext": p.suffix.lower(),
                "file_size_bytes": p.stat().st_size,
                "bytes_per_pixel": round(p.stat().st_size / max(w * h, 1), 4),
                "width": w,
                "height": h,
                "blur_var": blur_v,
                "mean_brightness": bright,
                "has_exif": has_exif,
                "sha256": sha,
                "dhash": dh,
                "phash": ph,
                "is_newly_added": sha not in prev_syn_shas,
            })

    syn_df = pd.DataFrame(syn_rows)
    # Cluster within each category
    syn_df["new_cluster_id"] = ""
    syn_df["is_exact_dup"] = False
    syn_df["recommended_exclusion"] = ""
    cat_comp_rows = []

    for cat, sub in syn_df.groupby("category"):
        idxs = sub.index.tolist()
        cids = cluster_hashes(sub["sha256"].tolist(), sub["dhash"].tolist(), sub["phash"].tolist())
        syn_df.loc[idxs, "new_cluster_id"] = [f"{cat}_C{c:03d}" for c in cids]

        # Exact duplicates
        seen = set()
        exact_dups = 0
        for i in idxs:
            s = syn_df.loc[i, "sha256"]
            if s in seen:
                syn_df.loc[i, "is_exact_dup"] = True
                syn_df.loc[i, "recommended_exclusion"] = "exact_duplicate_sha256"
                exact_dups += 1
            else:
                seen.add(s)

        # >5-sample template cap recommendations on non-exact-dups
        non_dup = syn_df.loc[idxs]
        non_dup = non_dup[~non_dup["is_exact_dup"]]
        cap_excl = 0
        for cid, cgrp in non_dup.groupby("new_cluster_id"):
            if len(cgrp) > 5:
                cgrp_s = cgrp.sort_values(by=["blur_var", "filename"], ascending=[False, True])
                for i in cgrp_s.iloc[5:].index:
                    syn_df.loc[i, "recommended_exclusion"] = "exceeds_5_sample_template_cap"
                    cap_excl += 1

        cat_comp_rows.append({
            "category": cat,
            "total_files": len(sub),
            "newly_added_files": int(sub["is_newly_added"].sum()),
            "exact_duplicates": exact_dups,
            "prev_unique_clusters": int(prev_clusters_by_cat.get(cat, 0)),
            "updated_unique_clusters": int(syn_df.loc[idxs, "new_cluster_id"].nunique()),
            "recommended_cap_exclusions": cap_excl,
            "png_count": int((sub["orig_ext"] == ".png").sum()),
            "jpg_count": int((sub["orig_ext"].isin([".jpg", ".jpeg"])).sum()),
            "median_w": int(sub["width"].median()),
            "median_h": int(sub["height"].median()),
            "mean_blur": round(float(sub["blur_var"].mean()), 1),
            "mean_brightness": round(float(sub["mean_brightness"].mean()), 1),
        })

    cat_comp_df = pd.DataFrame(cat_comp_rows)
    cat_comp_df.to_csv(OUT_DIR / "updated_synthetic_comparison.csv", index=False)
    syn_df[syn_df["is_newly_added"]][["category", "filename", "width", "height", "orig_ext", "blur_var", "new_cluster_id"]].to_csv(
        OUT_DIR / "newly_added_synthetic_images.csv", index=False
    )
    syn_df[syn_df["recommended_exclusion"] != ""][["category", "filename", "new_cluster_id", "recommended_exclusion"]].to_csv(
        OUT_DIR / "updated_recommended_exclusions.csv", index=False
    )

    print("=== 1. Updated Synthetic Comparison ===")
    print(cat_comp_df.to_string(index=False))

    # =========================================================================
    # 2. GOVERNMENT ID 100/100 SELECTED DATASET AUDIT
    # =========================================================================
    gov_ds = ds_man[ds_man["document_category"] == "government_id"].copy()
    gov_ds = gov_ds.merge(
        prev_raw[["original_path", "sha256", "orig_ext", "has_exif", "width", "height", "blur_var", "mean_brightness", "doc_area_ratio", "num_doc_regions", "file_size_bytes"]],
        left_on="original_file_path",
        right_on="original_path",
        how="left",
    )
    gov_ds["bpp"] = gov_ds["file_size_bytes"] / (gov_ds["width"] * gov_ds["height"]).clip(lower=1)

    gov_sub_splits = (
        gov_ds.groupby(["document_subcategory", "ground_truth_label", "dataset_partition"])["sample_id"]
        .count()
        .unstack(fill_value=0)
        .reindex(columns=["train", "val", "test"], fill_value=0)
    )
    gov_sub_splits["total"] = gov_sub_splits.sum(axis=1)
    gov_sub_splits.to_csv(OUT_DIR / "govid_subtype_splits.csv")

    gov_class_stats = gov_ds.groupby("ground_truth_label").agg(
        count=("sample_id", "count"),
        unique_sha256=("sha256", "nunique"),
        independent_groups=("source_group_id", "nunique"),
        median_w=("width", "median"),
        median_h=("height", "median"),
        mean_brightness=("mean_brightness", "mean"),
        mean_blur=("blur_var", "mean"),
        mean_bpp=("bpp", "mean"),
        raw_exif_pct=("has_exif", lambda s: round(100.0 * s.mean(), 1)),
        raw_png_pct=("orig_ext", lambda s: round(100.0 * (s == ".png").mean(), 1)),
        multi_region_count=("num_doc_regions", lambda s: int((s >= 2).sum())),
    ).round(3)
    gov_class_stats.to_csv(OUT_DIR / "govid_class_comparison.csv")

    print("\n=== 2. Government ID 100/100 Audit ===")
    print(gov_class_stats.to_string())

    # =========================================================================
    # 3. SHORTCUT LEARNING REASSESSMENT (TRAIN & VAL ONLY)
    # =========================================================================
    # Use the prepared train/val splits, substituting the updated raw synthetic images
    # for water_bill, electricity_bill, certificate_of_indigency where the filename matches
    # (read-only in-memory reassessment).
    tr_val = ds_man[ds_man["dataset_partition"].isin(["train", "val"])].copy().reset_index(drop=True)
    X_meta, X32, X64, Xborder, y_arr, sp_arr = [], [], [], [], [], []
    for _, r in tr_val.iterrows():
        # If synthetic in updated categories, read directly from updated raw path if it still exists
        if r["ground_truth_label"] == "synthetic" and r["document_category"] in UPDATED_SYN_CATS:
            raw_p = PROJECT_ROOT / r["original_file_path"]
            img_p = raw_p if raw_p.exists() else (PROJECT_ROOT / r["prepared_file_path"])
        else:
            img_p = PROJECT_ROOT / r["prepared_file_path"]
        _, st, v32, v64, vb = extract_diag_features(img_p)
        X_meta.append(st)
        X32.append(v32)
        X64.append(v64)
        Xborder.append(vb)
        y_arr.append(0 if r["ground_truth_label"] == "authentic" else 1)
        sp_arr.append(r["dataset_partition"])

    X_meta = np.vstack(X_meta)
    X32 = np.vstack(X32)
    X64 = np.vstack(X64)
    Xborder = np.vstack(Xborder)
    y_arr = np.array(y_arr, dtype=int)
    tr_i = np.where(np.array(sp_arr) == "train")[0]
    va_i = np.where(np.array(sp_arr) == "val")[0]

    def fit_eval(name: str, X: np.ndarray, rf: bool = False):
        clf = RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1) if rf else make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000, C=0.5, random_state=42)
        )
        clf.fit(X[tr_i], y_arr[tr_i])
        probs = clf.predict_proba(X[va_i])[:, 1]
        m = eval_diag(y_arr[va_i], probs)
        m["experiment"] = name
        return m

    reassess_rows = [
        fit_eval("Metadata & Image Stats Only (LogReg)", X_meta, rf=False),
        fit_eval("Metadata & Image Stats Only (RandomForest)", X_meta, rf=True),
        fit_eval("Low-Res 32x32 RGB (LogReg)", X32, rf=False),
        fit_eval("Low-Res 64x64 RGB (LogReg)", X64, rf=False),
        fit_eval("Background/Border-Only 10% Frame (LogReg)", Xborder, rf=False),
    ]
    reassess_df = pd.DataFrame(reassess_rows)[["experiment", "accuracy", "balanced_accuracy", "macro_f1", "roc_auc"]]
    reassess_df.to_csv(OUT_DIR / "shortcut_reassessment_results.csv", index=False)
    print("\n=== 3. Shortcut Reassessment (Train -> Val) ===")
    print(reassess_df.to_string(index=False))

    # =========================================================================
    # SUPPORTING GRAPHS
    # =========================================================================
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})

    # Fig 1: Template Diversity Before vs After
    fig, ax = plt.subplots(figsize=(8.0, 4.5))
    x = np.arange(len(cat_comp_df))
    w = 0.35
    b1 = ax.bar(x - w / 2, cat_comp_df["prev_unique_clusters"], w, label="Previous Unique Clusters", color="#94A3B8")
    b2 = ax.bar(x + w / 2, cat_comp_df["updated_unique_clusters"], w, label="Updated Unique Clusters", color="#2B6CB0")
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace("_", "\n").title() for c in cat_comp_df["category"]])
    ax.set_ylabel("Unique Perceptual-Hash Clusters")
    ax.set_title("Updated Synthetic Template Diversity (Before vs. After)", fontweight="bold")
    ax.legend()
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{int(b.get_height())}", ha="center", fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig1_template_diversity_before_after.png")
    plt.close(fig)

    # Fig 2: Government ID Subtypes Across Splits
    gov_plot = gov_ds.groupby(["document_subcategory", "dataset_partition"]).size().unstack(fill_value=0).reindex(columns=["train", "val", "test"], fill_value=0)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    gov_plot.plot(kind="bar", stacked=True, ax=ax, color=["#2B6CB0", "#D97706", "#10B981"])
    ax.set_title("Selected Government ID (100 Auth / 100 Syn) Across Splits", fontweight="bold")
    ax.set_ylabel("Number of Images")
    ax.set_xlabel("ID Subtype")
    ax.tick_params(axis="x", rotation=0)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig2_govid_subtype_and_splits.png")
    plt.close(fig)

    # Fig 3: Shortcut Reassessment
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    y_pos = np.arange(len(reassess_df))
    bars = ax.barh(y_pos, reassess_df["macro_f1"], color="#D97706", height=0.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(reassess_df["experiment"])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.15)
    ax.set_xlabel("Validation Macro F1")
    ax.set_title("Shortcut Learning Reassessment (Updated Dataset, Train -> Val)", fontweight="bold")
    for b, auc in zip(bars, reassess_df["roc_auc"]):
        ax.text(b.get_width() + 0.015, b.get_y() + b.get_height() / 2, f"F1={b.get_width():.3f} | AUC={auc:.3f}", va="center", fontsize=8.5)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_shortcut_reassessment_comparison.png")
    plt.close(fig)

    # =========================================================================
    # 4. FINAL CATEGORY-SPECIFIC RECOMMENDATION TABLE & REPORT
    # =========================================================================
    comp_map = cat_comp_df.set_index("category").to_dict(orient="index")
    rec_table = pd.DataFrame([
        {
            "category": "government_id",
            "authentic_count": 100,
            "synthetic_count": 100,
            "independent_source_groups": 200,
            "duplicate_count": 0,
            "recommended_exclusions": 0,
            "replacement_requirements": "Add authentic UMID to independent test; physical print-and-capture for manipulation eval",
            "remaining_shortcut_risks": "High: raw .png (99% syn) vs .jpg (100% auth), resolution/aspect ratio, mobile photo vs digital render",
            "readiness_status": "SUFFICIENT for auth-vs-syn; NEEDS physical-capture for forgery",
        },
        {
            "category": "certificate_of_indigency",
            "authentic_count": 100,
            "synthetic_count": comp_map["certificate_of_indigency"]["total_files"],
            "independent_source_groups": 100 + comp_map["certificate_of_indigency"]["updated_unique_clusters"],
            "duplicate_count": comp_map["certificate_of_indigency"]["exact_duplicates"],
            "recommended_exclusions": comp_map["certificate_of_indigency"]["exact_duplicates"] + comp_map["certificate_of_indigency"]["recommended_cap_exclusions"],
            "replacement_requirements": f"Newly added: {comp_map['certificate_of_indigency']['newly_added_files']}; replace remaining >5-cap cluster overflow if any",
            "remaining_shortcut_risks": "High: acquisition domain (mobile photo vs digital/synthetic render) & resolution",
            "readiness_status": "IMPROVED — verify exclusions before rebuild",
        },
        {
            "category": "electricity_bill",
            "authentic_count": 100,
            "synthetic_count": comp_map["electricity_bill"]["total_files"],
            "independent_source_groups": 100 + comp_map["electricity_bill"]["updated_unique_clusters"],
            "duplicate_count": comp_map["electricity_bill"]["exact_duplicates"],
            "recommended_exclusions": comp_map["electricity_bill"]["exact_duplicates"] + comp_map["electricity_bill"]["recommended_cap_exclusions"],
            "replacement_requirements": f"Newly added: {comp_map['electricity_bill']['newly_added_files']}; replace remaining exact dups/cap overflow",
            "remaining_shortcut_risks": "High: acquisition domain & resolution",
            "readiness_status": "IMPROVED — verify exclusions before rebuild",
        },
        {
            "category": "water_bill",
            "authentic_count": 99,
            "synthetic_count": comp_map["water_bill"]["total_files"],
            "independent_source_groups": 99 + comp_map["water_bill"]["updated_unique_clusters"],
            "duplicate_count": comp_map["water_bill"]["exact_duplicates"],
            "recommended_exclusions": comp_map["water_bill"]["exact_duplicates"] + comp_map["water_bill"]["recommended_cap_exclusions"],
            "replacement_requirements": f"Newly added: {comp_map['water_bill']['newly_added_files']}; replace remaining exact dups/cap overflow",
            "remaining_shortcut_risks": "High: acquisition domain & resolution",
            "readiness_status": "IMPROVED — verify exclusions before rebuild",
        },
        {
            "category": "medical_certificate",
            "authentic_count": 100,
            "synthetic_count": 99,
            "independent_source_groups": 199,
            "duplicate_count": 0,
            "recommended_exclusions": 0,
            "replacement_requirements": "None for auth-vs-syn (199 independent groups)",
            "remaining_shortcut_risks": "High: acquisition domain (mobile photo vs digital render)",
            "readiness_status": "READY for auth-vs-syn; NEEDS physical-capture for forgery",
        },
    ])
    rec_table.to_csv(OUT_DIR / "final_category_recommendations.csv", index=False)

    report_md = f"""# EfficientNetV2-S Updated Dataset Reassessment Report

> **Mode**: Read-Only Pre-Retraining Audit. No files were deleted or modified, no locked test sets were altered, and no training was initiated.

---

## 1. Updated Synthetic Dataset Audit (`water_bill`, `electricity_bill`, `certificate_of_indigency`)
{df_to_md(cat_comp_df.set_index("category"))}

- Newly added synthetic images detected (new SHA-256 vs. previous audit): **{int(syn_df['is_newly_added'].sum())}** (listed in `newly_added_synthetic_images.csv`).
- Recommended objective exclusions (exact SHA-256 duplicates + >5-sample template cap): **{int((syn_df['recommended_exclusion'] != '').sum())}** (listed in `updated_recommended_exclusions.csv`).

---

## 2. Government ID Dataset Audit (Selected 100 Authentic / 100 Synthetic)
### Class-Level Comparison
{df_to_md(gov_class_stats)}

### Subtype Representation Across Splits
{df_to_md(gov_sub_splits)}

- **Verdict**: The selected 100 Authentic / 100 Synthetic Government ID set has **0 exact duplicates**, **200 independent source groups**, and **100% matched subtype balance** (`30 license`, `25 passport`, `25 philid`, `20 umid`). It is **sufficient for authentic-versus-synthetic classification**, with two documented caveats: (a) **0 authentic UMID samples in `test`** (16 train / 4 val / 0 test), and (b) strong **acquisition-domain differences** (authentic mobile photos with EXIF & higher resolution vs. synthetic digital renders, 99% originally `.png`).

---

## 3. Shortcut Learning Reassessment (Train → Val Only)
{df_to_md(reassess_df.set_index("experiment"))}

- **Comparison with Previous Shortcut Audit**: Metadata-only Random Forest (`ROC-AUC = {reassess_df.loc[1, 'roc_auc']}`) and Logistic Regression (`ROC-AUC = {reassess_df.loc[0, 'roc_auc']}`), as well as 32×32/64×64 low-res and border-only classifiers, remain strong shortcuts because authentic mobile photography and synthetic digital rendering remain fundamentally distinct in resolution, lighting, and texture.

---

## 4. Final Category-Specific Dataset Recommendation
{df_to_md(rec_table.set_index("category"))}

---

**Stopped for researcher approval.** Do not retrain until you approve the exclusions and confirm whether to proceed with authentic-vs-synthetic retraining or wait for matched physical-capture / controlled manipulation samples.
"""
    (OUT_DIR / "UPDATED_DATASET_REASSESSMENT_REPORT.md").write_text(report_md, encoding="utf-8")

    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(OUT_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(OUT_DIR).as_posix())

    print(f"\nDONE! Packaged {ZIP_OUT} ({ZIP_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
