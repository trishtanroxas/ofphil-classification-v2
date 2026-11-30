# Stage 4A — EfficientNetV2-S ID Forgery Detection Dataset Audit & Correction Plan (Read-Only)

**Date:** 2026-11-30  
**Scope:** Strictly read-only diagnostic of `train_efficientnetv2s_id.py`, `stage4a_efficientnetv2s_id.yaml`, `image_quality_authenticity_annotations.csv`, and on-disk `government_id` directories.  
**Restrictions Honored:** Zero files, annotations, manifests, configs, or checkpoints were modified, and no training was launched.

---

## 1. Executive Summary & Root Cause

The latest Stage 4A training run (`Train: 49`, `Val: 10`, `Classes: {'AUTHENTIC': 71}`, `Val Acc: 100%`, `Val Macro-F1: 1.0000`, early stopping at Epoch `7`) is **scientifically invalid** because **100% of `SYNTHETIC_MANIPULATED` ID samples were silently dropped by a broken file-path check**.

### Exact Root Cause (Path-Prefix Mismatch)
1. `load_verified_id_dataframe()` (`train_efficientnetv2s_id.py:40-47`) reads `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv` and filters rows with `Path(p).exists()` (line 46).
2. The raw image directories on disk were reorganized under `data/raw/supporting document/physical/` and `data/raw/supporting document/scan/`:
   - `data/raw/supporting document/physical/authentic/government_id` → **`82`** images on disk
   - `data/raw/supporting document/physical/fake/government_id` → **`290`** images on disk
   - `data/raw/supporting document/scan/government_id` → **`73`** images on disk
3. However, **`447` out of `519`** `government_id` rows in `image_quality_authenticity_annotations.csv` still reference the legacy `data/raw/supporting document/supporting_docu/...` prefix:
   - **`292` `VERIFIED | SYNTHETIC_MANIPULATED`** rows → `exists=False` (**100% dropped!**)
   - **`155` `VERIFIED | AUTHENTIC`** rows → `exists=False` (dropped)
   - **`71` `VERIFIED | AUTHENTIC`** rows (`data/raw/supporting document/scan/government_id/...`) → `exists=True` (**only these 71 survived!**)
   - **`1` `NEEDS_VERIFICATION | NEEDS_VERIFICATION`** row → `exists=False` (dropped)

---

## 2. Phase 1 — Direct Answers to All 8 Diagnostic Questions

| # | Question | Evidence-Based Answer |
|---|---|---|
| 1 | Why does the class distribution show only `AUTHENTIC`? | All `292` `SYNTHETIC_MANIPULATED` rows had stale `supporting_docu/` paths and failed `Path(p).exists()` at `train_efficientnetv2s_id.py:46`. |
| 2 | Are fake/manipulated ID samples missing, incorrectly labeled, or excluded by filtering? | **Excluded by path-existence filtering** (`exists=False`). `290` synthetic manipulated ID images exist on disk under `data/raw/supporting document/physical/fake/government_id`. |
| 3 | Are synthetic manipulated IDs included in the dataset? | **Not in the loaded dataframe** (`0` loaded out of `292` labeled rows / `290` on-disk images). |
| 4 | Are authentic and synthetic/manipulated samples mapped to correct labels? | Label mapping in code is correct (`0 = AUTHENTIC`, `1 = SYNTHETIC_MANIPULATED`), but class `1` had `0` rows after path filtering. |
| 5 | Why 71 reported records but only 49 train and 10 val? | `train_efficientnetv2s_id.py:80-81` splits unique SHA-256 groups `70% / 15% / 15%`: `int(0.70 * 71) = 49` train, `int(0.15 * 71) = 10` val. |
| 6 | Is a test split of 12 records present? | **Yes (`71 - 49 - 10 = 12` implicit held-out records)**, untouched by `df_tr` and `df_va` (not evaluated in the training script). |
| 7 | Is the validation F1 (`1.0000`) meaningful? | **No — completely meaningless.** A 2-class model trained and validated solely on class `0` (`AUTHENTIC`) trivially achieves `100%` accuracy and `1.0000` macro F1 by predicting `0` for every input. |
| 8 | Is the model configured for binary or single-class classification? | **Binary classification** (`num_classes: 2`, `0: AUTHENTIC`, `1: SYNTHETIC_MANIPULATED`), which makes single-class training a fatal data-pipeline failure. |

---

## 3. Phase 2 — Dataset Correction Plan (Pending Approval)

1. **Path Resolution Fix (Read-Only Verified First):**
   - Repair stale `data/raw/supporting document/supporting_docu/` paths in `image_quality_authenticity_annotations.csv` (or resolve via canonical `physical/` + `scan/` mapping with timestamped backup) so all **`82` authentic physical** + **`73` authentic scan** + **`290` synthetic manipulated** ID images resolve cleanly on disk.
   - Flag the `2` extra `SYNTHETIC_MANIPULATED` CSV rows (`292` CSV vs. `290` on-disk) and `1` `NEEDS_VERIFICATION` row for manual review (do not auto-relabel).
2. **Prevent Physical (`_p_`) / Scan (`_s_`) & Near-Duplicate Leakage:**
   - Group by **parent document stem (`_p_` + `_s_` unified) + SHA-256 + EXIF-transposed `dHash <= 2`** connected components so no physical/scan counterpart or near-duplicate crosses train/val/test.
3. **Class Balance & Modality Transparency:**
   - Expected binary pool after path repair: **`~155` `AUTHENTIC`** (`82` physical + `73` scan; `~82` unique parent IDs) vs. **`290` `SYNTHETIC_MANIPULATED`** (`0` verified real-world counterfeits — explicitly framed as synthetic manipulation detection, not real-world counterfeit detection).
   - **Expected Stratified Group Split (`70 / 15 / 15`):**
     - **Train:** `~108` `AUTHENTIC` + `~203` `SYNTHETIC_MANIPULATED` (`~311` total)
     - **Validation:** `~23` `AUTHENTIC` + `~44` `SYNTHETIC_MANIPULATED` (`~67` total)
     - **Held-Out Test (untouched):** `~24` `AUTHENTIC` + `~43` `SYNTHETIC_MANIPULATED` (`~67` total)

---

## 4. Phase 3 — Recommended Training Configuration (After Approval)

- **Hard Guardrail in `train_efficientnetv2s_id.py`:** Abort immediately with `ValueError` if `df["authenticity_label"].nunique() < 2` or if either train/val split lacks both classes!
- **Split:** Reproducible **stratified group split** (`seed=42`) grouped by parent document (`_p_`/`_s_` unified) + SHA-256 + EXIF-transposed `dHash <= 2`, saving exact split manifest JSON/CSV alongside the checkpoint.
- **Augmentation (Training-Only):** Structure-preserving lighting/contrast/grayscale-scan augmentation (critical to mitigate the photocopy vs. digital-color modality confound noted in `stage4a_efficientnetv2s_id.yaml:17`).
- **Evaluation:** Report per-class Precision, Recall, F1, Support, Confusion Matrix, Macro-F1, and Balanced Accuracy on validation (for checkpoint selection) and one-time on the untouched held-out test set.

**Awaiting explicit user approval before repairing `image_quality_authenticity_annotations.csv` paths or modifying `train_efficientnetv2s_id.py`.**
