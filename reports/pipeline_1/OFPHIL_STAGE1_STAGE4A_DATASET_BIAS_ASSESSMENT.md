# OFPHIL Pipeline 1 — Consolidated Stage 1 (ResNet-50) & Stage 4A (EfficientNetV2-S) Dataset Bias Assessment (Corrected)

**Date:** 2026-12-11  
**Supporting Artifacts:**
- `reports/pipeline_1/stage1_watermark_distribution.csv`
- `reports/pipeline_1/stage4a_watermark_distribution.csv`
- `reports/pipeline_1/stage1_stage4a_dataset_correction_plan.md`
- `reports/pipeline_1/resnet50_final_10ep/evaluation_results.json`
- `models/pipeline_1/stage_04_authenticity/staging_v8_clean_imagenet/final_evaluation.json`

---

## 1. Verified Dataset Counts & Provenance Distinction
- **ResNet-50 V6 Actual Dataset (`1,254` images):** Distinct from the current `1,357`-image raw physical pool (`667` Authentic, `690` Manipulated). Government IDs are intentionally larger because they span multiple distinct subtypes (`PhilID`, `Driver's License`, `Passport`, `UMID`) that require adequate subtype representation — **do not automatically downsample Government IDs to 200**.
- **EfficientNetV2-S V8 Dataset (`manifest_v8_clean.csv`, `961` deduplicated images):** `671` train (`348` Auth / `323` Manip), `144` val (`75` Auth / `69` Manip), `146` locked test (`75` Auth / `71` Manip); `49` exact/near-duplicates excluded; `0` cross-split overlap.
- **Stage 4A Non-Destructive Ground-Truth Inventory (Current Raw Pool = `1,357`):**
  - **Authentic Documents (`667`):** Camera-captured `.jpg/.jpeg` physical documents (`267` Gov ID, `100` each for Indigency, Medical Cert, Electricity Bill, Water Bill). Suitable as authentic baseline; **not** acquisition-matched to digital PNGs.
  - **Fully Generated / Synthetic Research Documents (`~690` in `fake/`):** Contains synthetic research watermarks, digital `.png` renders (`282` Gov ID, `70` Med Cert, `40` Elec Bill), and `.jpg` synthetic/edited variants (`100` Indigency, `100` Water Bill, `60` Elec Bill, `30` Med Cert, `8` Gov ID). Suitable for **synthetic-document screening benchmarks**, **not** equivalent to verified real-world local forgery ground truth.
  - **Verified Controlled Manipulation Samples (Acquisition-Matched, Unwatermarked):** **0** currently available locally.
  - **Unverified / Unlabeled Samples:** **0** in `manifest_v8_clean.csv` (`49` duplicates excluded via manifest).

---

## 2. Confirmed & Methodologically Qualified Limitations
- **Acquisition Confounding:** Matching JPEG encoding (`Q=92`) removes file-format headers but is **not** proof of matched acquisition conditions (physical camera glare, shadows, and sensor noise still differ from digital renders).
- **Watermark Detection Caveat:** High-saturation red-pixel heuristics (`78%` in manipulated medical certificates vs `0%` in authentic) indicate strong class-correlated red markings, but red-pixel detection alone is **not** definitive proof of research watermark presence (legitimate card emblems/stamps also contain red pixels).
- **Government ID Layout Skew:** `83.1%` portrait in Authentic vs. `29.7%` portrait in Manipulated.

---

## 3. Corrected Model Inventory & Separate Readiness Verdicts

| Checkpoint | Training & Evaluation Evidence | Verdict | Rationale |
|---|---|---|---|
| **ResNet-50 V6** (`final_v6_jpeg95_10ep/best_model.pt`) | Trained on `1,254`-image V6 manifest; verified active in production (`10/10` Gov IDs, live supporting docs). | **CONDITIONAL GO (Retain)** | Retain untouched for defense; no retraining required. Preserve Gov ID subtype diversity. |
| **EfficientNetV2-S V6** (`optionC2_v6_rrc_crop_20ep/best_model.pt`) | Active production checkpoint (`threshold=0.28`); working on supporting docs (`med_a_003`, `elec_a_007`) and `10/10` manipulated Gov IDs; `30%` FPR on authentic Gov IDs. | **CONDITIONAL GO (Retain with Limitations)** | Retain untouched in production for defense; explicitly document acquisition-domain limitations. |
| **EfficientNetV2-S V8** (`staging_v8_clean_imagenet/best_model.pt`, `81.6 MB`) | **COMPLETED** (ImageNet1K init, `671/144/146`, `4/10` epochs early-stopped): Best Val Acc `99.31%` (`macro_f1=0.9930`), `val_selected_threshold=0.66`, Locked Test `n=146` Acc **`100.0%`**, ROC-AUC **`1.0000`** (`cm=[75, 0, 0, 71]`). | **NO-GO (Do Not Promote)** | Eliminates V6 warm-start & duplicate leakage, but `99.31%` Epoch-1 val and `100%` test confirm reliance on unresolved physical-vs-digital acquisition, layout, and watermark shortcuts. Perfect test score does **not** establish production readiness. |
