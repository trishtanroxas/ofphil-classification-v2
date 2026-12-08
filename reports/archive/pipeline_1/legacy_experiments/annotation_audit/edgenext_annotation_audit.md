# Pipeline 1 — Stage 4A: EdgeNeXt-XXS Annotation Audit

**Audit Date:** 2026-11-30  
**Primary Metadata Source:** `data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv`  
**Safety Gate Script:** `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_edgenext.py`

---

## 1. Required Class Distinctions (Government ID Scope)

| Audit Category | Government ID Count (Existing on Disk) | All Documents Count (Existing on Disk) | Notes |
|---|---:|---:|---|
| `VERIFIED_AUTHENTIC` | **82** | **235** | `72` photocopies, `4` PhilID, `3` Passport, `2` License, `1` UMID |
| `SYNTHETIC_MANIPULATED` | **290** | **661** | `100` License, `100` Passport, `70` PhilID, `20` UMID (all digital color renders) |
| `VERIFIED_REAL_WORLD_COUNTERFEIT` | **0** | **0** | **Zero** verified real-world counterfeit IDs exist |
| `UNVERIFIED_OR_UNCERTAIN` | **1** (missing on disk) | **1** (missing on disk) | `umi_p_002.jpg` (`NEEDS_VERIFICATION`) |
| `INVALID_OR_MISSING_LABEL` (stale paths) | **3** (2 draft + 1 UMID) | **4** | Rows in CSV whose `image_path` does not exist on disk |

> **Critical Provenance Note:** `SYNTHETIC_MANIPULATED` samples are strictly separated from `VERIFIED_REAL_WORLD_COUNTERFEIT` and are never combined into real-world counterfeit counts.

---

## 2. Classification Experiment Assessment

### Experiment A — Authentic vs. Synthetic Manipulated
- **Status:** **`CONDITIONALLY_READY`**
- **Findings:**
  - Valid `VERIFIED_AUTHENTIC` (`82`) and `SYNTHETIC_MANIPULATED` (`290`) Government ID samples exist on disk.
  - **Major Scientific Confound (Modality Bias):** `72/82` (**87.8%**) of authentic Government IDs are grayscale/scanned **photocopies** (`authentic/government_id/photocopy`), whereas `290/290` (**100%**) of synthetic manipulated IDs are digital **color** images (`license`, `passport`, `philid`, `umid`). Only `10` authentic color IDs exist (`4` PhilID, `3` Passport, `2` License, `1` UMID). Training a binary classifier directly risks learning "photocopy vs. color" rather than genuine manipulation artifacts.
  - **Duplicate Grouping:** `8` SHA-256 / dHash duplicate groups exist within `government_id` and must be grouped before splitting.
  - **Stale CSV Rows:** `3` Government ID rows in `image_quality_authenticity_annotations.csv` point to missing files (`Fictional Citizen ID Cards on Table-1.png`, `Fictional Citizen ID Cards on Wood-6.png`, `umi_p_002.jpg`).

### Experiment B — Authentic vs. Verified Real-World Counterfeit
- **Status:** **`BLOCKED`** (`INSUFFICIENT_DATA`)
- **Findings:** **`0`** verified real-world counterfeit IDs exist in the repository. Synthetic manipulated samples cannot be substituted for this experiment.

### Experiment C — Combined Manipulation Classification
- **Status:** **`NOT_RECOMMENDED` / `BLOCKED`**
- **Findings:** Because `VERIFIED_REAL_WORLD_COUNTERFEIT = 0`, a combined experiment is vacuous and would silently reduce to Experiment A while misrepresenting synthetic data as real-world counterfeit evidence.

---

## 3. Safety Gate Verification (`train_edgenext.py`)

Inspected `experiments/scripts/pipeline_1_document_processing/forgery_detection/train_edgenext.py`:
- Correctly excludes `UNVERIFIED` / `NEEDS_VERIFICATION` rows (filters `verification_status == "VERIFIED"`).
- Checks `authenticity_label == "AUTHENTIC"` and `authenticity_label == "COUNTERFEIT"` with `MIN_PER_CLASS = 10`.
- **Does NOT** recognize `SYNTHETIC_MANIPULATED` as a training class (intentionally blocks binary real-counterfeit training when `COUNTERFEIT == 0`).
- **Does NOT** yet implement document-level grouping or a full training loop (template safety gate only).
- **Recommendation:** Preserve the existing safety gate unchanged. Any future Experiment A (Authentic vs. Synthetic Manipulated) would require a separate, explicitly named configuration and script after resolving the photocopy-vs-color modality confound and creating a document-grouped split.

---

## 4. PII-Redacted Visual Previews

- Authentic Government ID (`VERIFIED_AUTHENTIC`): `experiments/reports/pipeline_1/annotation_audit/previews/edgenext_verified_authentic_preview.png`
- Synthetic Manipulated Government ID (`SYNTHETIC_MANIPULATED`): `experiments/reports/pipeline_1/annotation_audit/previews/edgenext_synthetic_manipulated_preview.png`
