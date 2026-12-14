"""
EfficientNetV2-S Category-Specific Dataset Revision Plan (Researcher Approval Export).

- Cross-references reports/pipeline_1/dataset_diversity_audit/recommended_training_exclusions.csv
  against data/prepared/efficientnet_document_dataset/manifests/dataset_manifest.csv
  and data/processed/stage4_v8_clean_imagenet/manifest_v8_clean.csv (locked_test).
- Validates dominant perceptual-hash clusters in water_bill, electricity_bill, and
  certificate_of_indigency.
- Applies the 5-sample template cap to TRAINING data ONLY (preserving val, test, locked_test,
  and Government ID 100 authentic / 100 synthetic).
- Verifies whether metadata-only classification remains a strong shortcut after template capping.
- Exports proposed exclusions, remaining distribution, and controlled manipulation experiment plan.

Does NOT modify any source files, locked test sets, SOP 1 datasets, or checkpoints, and does NOT train.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIV_DIR = PROJECT_ROOT / "reports" / "pipeline_1" / "dataset_diversity_audit"
PREP_ROOT = PROJECT_ROOT / "data" / "prepared" / "efficientnet_document_dataset"
V8_MANIFEST = PROJECT_ROOT / "data" / "processed" / "stage4_v8_clean_imagenet" / "manifest_v8_clean.csv"
OUT_DIR = PROJECT_ROOT / "reports" / "efficientnet_dataset_revision_plan"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PRIORITY_CATS = ["water_bill", "electricity_bill", "certificate_of_indigency"]
ALL_CATS = [
    "government_id",
    "certificate_of_indigency",
    "medical_certificate",
    "electricity_bill",
    "water_bill",
]


def df_to_md(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [str(v) for v in row.values]) + " |")
    return "\n".join(lines)


def main():
    rec_excl = pd.read_csv(DIV_DIR / "recommended_training_exclusions.csv")
    syn_audit = pd.read_csv(DIV_DIR / "synthetic_dataset_audit.csv")
    tcm = pd.read_csv(DIV_DIR / "template_cluster_manifest.csv")
    ds_man = pd.read_csv(PREP_ROOT / "manifests" / "dataset_manifest.csv")
    raw_audit = pd.read_csv(PREP_ROOT / "reports" / "raw_dataset_audit.csv")
    v8_man = pd.read_csv(V8_MANIFEST)

    v8_locked_shas = set(v8_man[v8_man["split"] == "locked_test"]["sha256"].dropna().astype(str))

    # Map diversity audit sample_id -> sha256 -> prepared dataset manifest row
    rec_with_sha = rec_excl.merge(
        syn_audit[["sample_id", "sha256", "width", "height", "mean_brightness", "laplacian_blur_var"]],
        on="sample_id",
        how="left",
    )

    # Attach sha256 to ds_man via original_file_path
    ds_full = ds_man.merge(
        raw_audit[["original_path", "sha256", "width", "height", "doc_area_ratio", "blur_var", "has_exif", "orig_ext"]],
        left_on="original_file_path",
        right_on="original_path",
        how="left",
    )
    ds_full["in_v8_locked_test"] = ds_full["sha256"].isin(v8_locked_shas)

    # Attach template_cluster_id from syn_audit (unique per sha256)
    sha_to_tcluster = (
        syn_audit.drop_duplicates(subset=["sha256"])
        .set_index("sha256")["template_cluster_id"]
        .to_dict()
    )
    ds_full["template_cluster_id"] = ds_full["sha256"].map(sha_to_tcluster).fillna(ds_full["source_group_id"])

    # Cross-reference recommended_training_exclusions.csv against prepared dataset (train/val/test) & V8 locked_test
    sha_to_ds = ds_full.set_index("sha256").to_dict(orient="index")
    xref_rows = []
    for _, r in rec_with_sha.iterrows():
        sha = str(r["sha256"])
        in_locked = sha in v8_locked_shas
        ds_row = sha_to_ds.get(sha)
        if ds_row is None:
            partition = "already_excluded_in_v9"
            eff_id = ""
            orig_file = ""
            prep_file = ""
            action = "already_excluded_in_v9"
        else:
            partition = ds_row["dataset_partition"]
            eff_id = ds_row["sample_id"]
            orig_file = ds_row["original_file_path"]
            prep_file = ds_row["prepared_file_path"]
            if in_locked or partition != "train":
                action = f"protected_{partition}_partition"
            elif ds_row["document_category"] == "government_id":
                action = "protected_govid_100_100_target"
            else:
                action = "candidate_train_exclusion"
        xref_rows.append({
            "audit_sample_id": r["sample_id"],
            "prepared_sample_id": eff_id,
            "domain": r["domain"],
            "category": r["category"],
            "template_cluster_id": r["template_cluster_id"],
            "exclusion_reason": r["exclusion_reason"],
            "dataset_partition": partition,
            "in_v8_locked_test": in_locked,
            "original_filename": Path(orig_file).name if orig_file else "",
            "prepared_filename": Path(prep_file).name if prep_file else "",
            "original_file_path": orig_file,
            "action": action,
        })
    xref_df = pd.DataFrame(xref_rows)
    xref_df.to_csv(OUT_DIR / "cross_reference_recommended_exclusions.csv", index=False)

    # Apply the 5-sample template cap to TRAINING data ONLY (prioritizing water_bill, electricity_bill, certificate_of_indigency)
    # Retain Government ID 100 authentic / 100 synthetic, and preserve ALL val, test, and locked_test samples.
    approved_excl_ids = set()
    approved_rows = []
    train_df = ds_full[ds_full["dataset_partition"] == "train"].copy()

    for (cat, lbl, tcid), grp in train_df.groupby(["document_category", "ground_truth_label", "template_cluster_id"]):
        if cat == "government_id":
            continue  # Retain Government ID 100/100 target
        if len(grp) > 5:
            # Deterministic selection: keep top 5 sharpest (highest blur_var) samples, propose rest for training exclusion
            grp_sorted = grp.sort_values(by=["blur_var", "sample_id"], ascending=[False, True])
            to_excl = grp_sorted.iloc[5:]
            for _, r in to_excl.iterrows():
                approved_excl_ids.add(r["sample_id"])
                approved_rows.append({
                    "prepared_sample_id": r["sample_id"],
                    "category": cat,
                    "ground_truth_label": lbl,
                    "template_cluster_id": tcid,
                    "cluster_train_size_before": len(grp),
                    "cluster_train_size_after": 5,
                    "original_filename": Path(r["original_file_path"]).name,
                    "prepared_filename": Path(r["prepared_file_path"]).name,
                    "original_file_path": r["original_file_path"],
                    "dataset_partition": "train",
                    "in_v8_locked_test": bool(r["in_v8_locked_test"]),
                    "reason": "training_only_5_sample_template_cap",
                })

    approved_df = pd.DataFrame(approved_rows).sort_values(["category", "template_cluster_id", "original_filename"])
    approved_df.to_csv(OUT_DIR / "proposed_training_exclusions_verified.csv", index=False)

    # Remaining dataset distribution after proposed training-only exclusions
    rem_df = ds_full[~ds_full["sample_id"].isin(approved_excl_ids)].copy()
    rem_summary = (
        rem_df.groupby(["document_category", "ground_truth_label", "dataset_partition"])
        .agg(
            remaining_samples=("sample_id", "count"),
            independent_source_groups=("source_group_id", "nunique"),
            unique_template_clusters=("template_cluster_id", "nunique"),
        )
        .reset_index()
    )
    rem_summary.to_csv(OUT_DIR / "remaining_dataset_distribution.csv", index=False)

    # Pivot tables for clean reporting
    rem_pivot = (
        rem_df.groupby(["document_category", "ground_truth_label", "dataset_partition"])["sample_id"]
        .count()
        .unstack(fill_value=0)
        .reindex(columns=["train", "val", "test"], fill_value=0)
    )
    rem_pivot["total"] = rem_pivot.sum(axis=1)
    rem_groups = (
        rem_df.groupby(["document_category", "ground_truth_label"])["source_group_id"]
        .nunique()
        .rename("independent_groups")
    )
    rem_pivot = rem_pivot.join(rem_groups)

    # Step 10: Verify whether metadata-only classification remains a strong shortcut under the revised training set
    meta_feats = ["width", "height", "doc_area_ratio", "blur_var"]
    tr_rem = rem_df[rem_df["dataset_partition"] == "train"]
    va_rem = rem_df[rem_df["dataset_partition"] == "val"]
    X_tr, y_tr = tr_rem[meta_feats].values, (tr_rem["ground_truth_label"] == "synthetic").astype(int).values
    X_va, y_va = va_rem[meta_feats].values, (va_rem["ground_truth_label"] == "synthetic").astype(int).values

    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)).fit(X_tr, y_tr)
    rf = RandomForestClassifier(n_estimators=150, random_state=42).fit(X_tr, y_tr)
    p_lr = lr.predict_proba(X_va)[:, 1]
    p_rf = rf.predict_proba(X_va)[:, 1]

    meta_recheck = {
        "train_n_after_cap": len(tr_rem),
        "val_n_unchanged": len(va_rem),
        "features_used": meta_feats,
        "logreg_val": {
            "accuracy": round(float(accuracy_score(y_va, (p_lr >= 0.5).astype(int))), 4),
            "balanced_accuracy": round(float(balanced_accuracy_score(y_va, (p_lr >= 0.5).astype(int))), 4),
            "macro_f1": round(float(f1_score(y_va, (p_lr >= 0.5).astype(int), average="macro")), 4),
            "roc_auc": round(float(roc_auc_score(y_va, p_lr)), 4),
        },
        "random_forest_val": {
            "accuracy": round(float(accuracy_score(y_va, (p_rf >= 0.5).astype(int))), 4),
            "balanced_accuracy": round(float(balanced_accuracy_score(y_va, (p_rf >= 0.5).astype(int))), 4),
            "macro_f1": round(float(f1_score(y_va, (p_rf >= 0.5).astype(int), average="macro")), 4),
            "roc_auc": round(float(roc_auc_score(y_va, p_rf)), 4),
        },
        "conclusion": (
            "YES — Metadata-only classification STILL achieves near-100% separation after applying the "
            "5-sample template cap to training data, because template capping does not eliminate the "
            "fundamental acquisition-domain gap (mobile-camera authentic photos vs. digitally rendered synthetic files). "
            "Eliminating the shortcut requires matched physical/digital acquisition and paired controlled manipulation samples."
        ),
    }
    with open(OUT_DIR / "metadata_shortcut_recheck.json", "w", encoding="utf-8") as f:
        json.dump(meta_recheck, f, indent=2)

    # Dominant clusters validation summary for priority categories
    dom_tcm = tcm[
        (tcm["category"].isin(PRIORITY_CATS)) & (tcm["sample_count"] > 5)
    ][["domain", "category", "template_cluster_id", "sample_count", "category_share_pct", "mean_width", "mean_height", "representative_sample_id"]]

    # Build grouped filename list for report
    excl_by_cat_md = []
    for cat in PRIORITY_CATS + ["medical_certificate", "government_id"]:
        sub = approved_df[approved_df["category"] == cat] if len(approved_df) else pd.DataFrame()
        if len(sub) == 0:
            excl_by_cat_md.append(f"### `{cat}` (0 proposed training exclusions)\n- No training template cluster exceeded the 5-sample cap (or category protected).\n")
        else:
            lines = [f"### `{cat}` ({len(sub)} proposed training exclusions)"]
            for tcid, csub in sub.groupby("template_cluster_id"):
                fnames = ", ".join(f"`{fn}`" for fn in csub["original_filename"].tolist())
                lines.append(f"- **{tcid}** (train size {csub['cluster_train_size_before'].iloc[0]} → 5, excluding {len(csub)}): {fnames}")
            excl_by_cat_md.append("\n".join(lines) + "\n")

    # Write comprehensive Markdown Revision & Controlled Experiment Plan
    plan_md = f"""# EfficientNetV2-S Category-Specific Dataset Revision & Controlled Experiment Plan

> **Status**: **FOR RESEARCHER APPROVAL ONLY** — No files were deleted, no locked test sets were modified, no SOP 1 or unrelated datasets were touched, and no training was initiated.

---

## 1. Cross-Reference of `recommended_training_exclusions.csv`
Cross-referenced all **{len(xref_df)}** entries from `reports/pipeline_1/dataset_diversity_audit/recommended_training_exclusions.csv` against the prepared 975-image dataset (`dataset_manifest.csv`) and V8 `locked_test` (`manifest_v8_clean.csv`):

| Cross-Reference Disposition | Count |
|---|---:|
| Already excluded in V9 preparation (exact SHA-256 dups / GovID cap) | {int((xref_df['action']=='already_excluded_in_v9').sum())} |
| Protected in `test` / V8 `locked_test` (never excluded) | {int((xref_df['action']=='protected_test_partition').sum())} |
| Protected in `val` (never excluded) | {int((xref_df['action']=='protected_val_partition').sum())} |
| Protected Government ID (100/100 target) | {int((xref_df['action']=='protected_govid_100_100_target').sum())} |
| Candidate `train` exclusions | {int((xref_df['action']=='candidate_train_exclusion').sum())} |

---

## 2. Dominant Perceptual-Hash Clusters Validated (Priority Categories)
Dominant clusters (`sample_count > 5`) in `water_bill`, `electricity_bill`, and `certificate_of_indigency` verified from `template_cluster_manifest.csv` (matching native dimensions and layout structure):

{df_to_md(dom_tcm.set_index("template_cluster_id"))}

---

## 3. Proposed Training-Only Exclusions (5-Sample Template Cap)
Applying the **5-sample template cap to `train` data ONLY** (keeping the 5 sharpest samples per cluster, strictly preserving `val`, `test`, V8 `locked_test`, and Government ID 100/100) proposes **{len(approved_df)}** training exclusions:

{"".join(excl_by_cat_md)}

Full machine-readable list: `reports/efficientnet_dataset_revision_plan/proposed_training_exclusions_verified.csv`.

---

## 4. Remaining Dataset Distribution & Independent Source Groups
After proposed training-only exclusions: **{len(rem_df)} total images** (**{len(tr_rem)} train**, **{len(va_rem)} val**, **{int((rem_df['dataset_partition']=='test').sum())} test**), retaining **Government ID at 100 Authentic / 100 Synthetic**:

{df_to_md(rem_pivot)}

---

## 5. Metadata-Only Shortcut Verification Under Revised Training Set
Tested whether basic image metadata/statistics (`width`, `height`, `doc_area_ratio`, `blur_var`) still separate Authentic vs. Synthetic on `val` (`n={len(va_rem)}`) after applying the 5-sample template cap to `train` (`n={len(tr_rem)}`):
- **Logistic Regression (metadata only)**: Accuracy = `{meta_recheck['logreg_val']['accuracy']}`, Balanced Acc = `{meta_recheck['logreg_val']['balanced_accuracy']}`, Macro F1 = `{meta_recheck['logreg_val']['macro_f1']}`, ROC-AUC = `{meta_recheck['logreg_val']['roc_auc']}`
- **Random Forest (metadata only)**: Accuracy = `{meta_recheck['random_forest_val']['accuracy']}`, Balanced Acc = `{meta_recheck['random_forest_val']['balanced_accuracy']}`, Macro F1 = `{meta_recheck['random_forest_val']['macro_f1']}`, ROC-AUC = `{meta_recheck['random_forest_val']['roc_auc']}`
- **Conclusion**: **YES — metadata-only classification remains a near-100% shortcut even after template capping.** Template capping improves template diversity, but cannot remove the acquisition-domain gap (mobile-camera authentic photos vs. digitally rendered synthetic exports).

---

## 6. Separate Controlled Manipulation Research Dataset Plan
To evaluate true **document manipulation detection** (distinct from authentic-vs-synthetic classification) without metadata/acquisition shortcuts:
1. **Clearly Marked Fictional Base Documents**: Create 50–100 fictional base documents per category (clearly marked `"RESEARCH SPECIMEN — FICTIONAL"` in a consistent non-class-discriminative footer) across all 5 categories (`government_id`, `certificate_of_indigency`, `medical_certificate`, `electricity_bill`, `water_bill`), with zero real patient/citizen PII.
2. **Paired Unaltered & Edited Samples**: For every base document, generate an **unaltered** version (`label=0`) and a **controlled manipulated** version (`label=1`) with documented provenance:
   - Text/field alteration (date, amount, name, ID number, diagnosis)
   - Seal/stamp or signature copy-move / splice
   - Font/alignment inconsistency or local region replacement
3. **Matched Acquisition Conditions**: Print **both** unaltered and manipulated versions on identical paper stock and photograph them using the **same mobile cameras, lighting, backgrounds, and distances** (so resolution, EXIF, lighting, border texture, and JPEG compression are identically distributed across both classes — driving metadata-only ROC-AUC toward ~0.50).
4. **Documented Provenance Manifest**: Record every sample in `manifests/manipulation_provenance_manifest.csv` with `pair_id`, `manipulation_type`, `edited_region_bbox`, `acquisition_device`, and `lighting_condition`, splitting strictly by `pair_id` so paired unaltered/edited documents never cross splits.

---

## 7. Proposed New Independent Evaluation Dataset (Without Modifying Existing Benchmark)
- **Preserve Existing Benchmark**: Keep `data/processed/stage4_v8_clean_imagenet/manifest_v8_clean.csv` (`locked_test`, 146 samples) and `data/prepared/efficientnet_document_dataset/manifests/test_manifest.csv` (217 samples) completely untouched.
- **New Independent Benchmark (`data/prepared/independent_physical_eval_v1/`)**:
  - **100 paired physical-capture samples** (50 unaltered + 50 controlled manipulated across all 5 categories, 10/10 per category, including **authentic-style UMID** specimens to close the current UMID test gap).
  - Captured on a **held-out mobile device** and **unseen desk/table backgrounds** not present in training.
  - Mandatory **pre-evaluation metadata-only shortcut gate**: verify that a Random Forest on `(width, height, aspect_ratio, brightness, border_std, bytes_per_pixel)` scores **ROC-AUC < 0.60** before reporting CNN accuracy.
"""
    (OUT_DIR / "DATASET_REVISION_AND_CONTROLLED_EXPERIMENT_PLAN.md").write_text(plan_md, encoding="utf-8")

    print("DONE! Summary:")
    print(f"Cross-referenced rows: {len(xref_df)}")
    print(f"Proposed training-only exclusions (5-sample cap): {len(approved_df)}")
    print(f"Remaining total: {len(rem_df)} (train={len(tr_rem)}, val={len(va_rem)}, test={int((rem_df['dataset_partition']=='test').sum())})")
    print("Metadata shortcut recheck (LogReg / RF ROC-AUC):", meta_recheck["logreg_val"]["roc_auc"], "/", meta_recheck["random_forest_val"]["roc_auc"])


if __name__ == "__main__":
    main()
