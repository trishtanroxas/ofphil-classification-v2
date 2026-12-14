# EfficientNetV2-S Category-Specific Dataset Revision & Controlled Experiment Plan

> **Status**: **FOR RESEARCHER APPROVAL ONLY** — No files were deleted, no locked test sets were modified, no SOP 1 or unrelated datasets were touched, and no training was initiated.

---

## 1. Cross-Reference of `recommended_training_exclusions.csv`
Cross-referenced all **276** entries from `reports/pipeline_1/dataset_diversity_audit/recommended_training_exclusions.csv` against the prepared 975-image dataset (`dataset_manifest.csv`) and V8 `locked_test` (`manifest_v8_clean.csv`):

| Cross-Reference Disposition | Count |
|---|---:|
| Already excluded in V9 preparation (exact SHA-256 dups / GovID cap) | 43 |
| Protected in `test` / V8 `locked_test` (never excluded) | 86 |
| Protected in `val` (never excluded) | 37 |
| Protected Government ID (100/100 target) | 7 |
| Candidate `train` exclusions | 103 |

---

## 2. Dominant Perceptual-Hash Clusters Validated (Priority Categories)
Dominant clusters (`sample_count > 5`) in `water_bill`, `electricity_bill`, and `certificate_of_indigency` verified from `template_cluster_manifest.csv` (matching native dimensions and layout structure):

| template_cluster_id | domain | category | sample_count | category_share_pct | mean_width | mean_height | representative_sample_id |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AUTH_ELEC_T001 | authentic | electricity_bill | 8 | 8.0 | 2151.6 | 2890.9 | AUTH_ELEC_0140 |
| AUTH_ELEC_T002 | authentic | electricity_bill | 6 | 6.0 | 2256.0 | 4000.0 | AUTH_ELEC_0181 |
| AUTH_WATE_T001 | authentic | water_bill | 10 | 10.0 | 2280.0 | 4048.0 | AUTH_WATE_0573 |
| AUTH_WATE_T002 | authentic | water_bill | 6 | 6.0 | 2256.0 | 4000.0 | AUTH_WATE_0643 |
| SYNT_CERT_T001 | synthetic | certificate_of_indigency | 19 | 19.0 | 1000.0 | 1364.1 | FAKE_CERT_0672 |
| SYNT_CERT_T002 | synthetic | certificate_of_indigency | 16 | 16.0 | 1000.0 | 1381.5 | FAKE_CERT_0682 |
| SYNT_CERT_T003 | synthetic | certificate_of_indigency | 10 | 10.0 | 1000.0 | 1333.0 | FAKE_CERT_0674 |
| SYNT_CERT_T004 | synthetic | certificate_of_indigency | 9 | 9.0 | 1000.0 | 1413.0 | FAKE_CERT_0669 |
| SYNT_CERT_T005 | synthetic | certificate_of_indigency | 9 | 9.0 | 1000.0 | 1413.0 | FAKE_CERT_0670 |
| SYNT_CERT_T006 | synthetic | certificate_of_indigency | 9 | 9.0 | 1000.0 | 1410.0 | FAKE_CERT_0671 |
| SYNT_CERT_T007 | synthetic | certificate_of_indigency | 9 | 9.0 | 989.0 | 1450.0 | FAKE_CERT_0673 |
| SYNT_CERT_T008 | synthetic | certificate_of_indigency | 8 | 8.0 | 1000.0 | 1413.0 | FAKE_CERT_0668 |
| SYNT_CERT_T009 | synthetic | certificate_of_indigency | 8 | 8.0 | 1000.0 | 1389.0 | FAKE_CERT_0681 |
| SYNT_ELEC_T001 | synthetic | electricity_bill | 62 | 62.0 | 851.2 | 1154.6 | FAKE_ELEC_0796 |
| SYNT_ELEC_T002 | synthetic | electricity_bill | 6 | 6.0 | 725.0 | 2169.7 | FAKE_ELEC_0790 |
| SYNT_WATE_T001 | synthetic | water_bill | 98 | 98.0 | 850.0 | 1134.0 | FAKE_WATE_1258 |

---

## 3. Proposed Training-Only Exclusions (5-Sample Template Cap)
Applying the **5-sample template cap to `train` data ONLY** (keeping the 5 sharpest samples per cluster, strictly preserving `val`, `test`, V8 `locked_test`, and Government ID 100/100) proposes **112** training exclusions:

### `water_bill` (51 proposed training exclusions)
- **AUTH_WATE_T001** (train size 9 → 5, excluding 4): `water_a_016.jpg`, `water_a_019.jpg`, `water_a_020.jpg`, `water_a_073.jpg`
- **AUTH_WATE_T002** (train size 6 → 5, excluding 1): `water_a_089.jpg`
- **SYNT_WATE_T001** (train size 51 → 5, excluding 46): `water_f_001.jpg`, `water_f_002.jpg`, `water_f_003.jpg`, `water_f_004.jpg`, `water_f_005.jpg`, `water_f_008.jpg`, `water_f_009.jpg`, `water_f_011.jpg`, `water_f_012.jpg`, `water_f_014.jpg`, `water_f_022.jpg`, `water_f_023.jpg`, `water_f_024.jpg`, `water_f_027.jpg`, `water_f_028.jpg`, `water_f_030.jpg`, `water_f_035.jpg`, `water_f_036.jpg`, `water_f_040.jpg`, `water_f_042.jpg`, `water_f_043.jpg`, `water_f_044.jpg`, `water_f_047.jpg`, `water_f_048.jpg`, `water_f_049.jpg`, `water_f_051.jpg`, `water_f_053.jpg`, `water_f_054.jpg`, `water_f_056.jpg`, `water_f_057.jpg`, `water_f_059.jpg`, `water_f_061.jpg`, `water_f_064.jpg`, `water_f_071.jpg`, `water_f_074.jpg`, `water_f_076.jpg`, `water_f_077.jpg`, `water_f_078.jpg`, `water_f_081.jpg`, `water_f_084.jpg`, `water_f_085.jpg`, `water_f_087.jpg`, `water_f_092.jpg`, `water_f_093.jpg`, `water_f_095.jpg`, `water_f_096.jpg`
### `electricity_bill` (31 proposed training exclusions)
- **SYNT_ELEC_T001** (train size 36 → 5, excluding 31): `elec_f_041.jpg`, `elec_f_043.jpg`, `elec_f_044.jpg`, `elec_f_045.jpg`, `elec_f_047.jpg`, `elec_f_048.jpg`, `elec_f_049.jpg`, `elec_f_050.jpg`, `elec_f_052.jpg`, `elec_f_054.jpg`, `elec_f_055.jpg`, `elec_f_056.jpg`, `elec_f_058.jpg`, `elec_f_059.jpg`, `elec_f_060.jpg`, `elec_f_063.jpg`, `elec_f_064.jpg`, `elec_f_067.jpg`, `elec_f_069.jpg`, `elec_f_074.jpg`, `elec_f_075.jpg`, `elec_f_082.jpg`, `elec_f_084.jpg`, `elec_f_085.jpg`, `elec_f_087.jpg`, `elec_f_088.jpg`, `elec_f_090.jpg`, `elec_f_093.jpg`, `elec_f_094.jpg`, `elec_f_098.jpg`, `elec_f_100.jpg`
### `certificate_of_indigency` (10 proposed training exclusions)
- **SYNT_CERT_T002** (train size 12 → 5, excluding 7): `ind_f_027.jpg`, `ind_f_038.jpg`, `ind_f_048.jpg`, `ind_f_059.jpg`, `ind_f_082.jpg`, `ind_f_092.jpg`, `ind_f_093.jpg`
- **SYNT_CERT_T009** (train size 8 → 5, excluding 3): `ind_f_036.jpg`, `ind_f_047.jpg`, `ind_f_069.jpg`
### `medical_certificate` (20 proposed training exclusions)
- **AUTH_MEDI_T001** (train size 25 → 5, excluding 20): `med_a_013.jpg`, `med_a_014.jpg`, `med_a_019.jpg`, `med_a_021.jpg`, `med_a_024.jpg`, `med_a_025.jpg`, `med_a_026.jpg`, `med_a_054.jpg`, `med_a_057.jpg`, `med_a_059.jpg`, `med_a_063.jpg`, `med_a_068.jpg`, `med_a_072.jpg`, `med_a_078.jpg`, `med_a_080.jpg`, `med_a_083.jpg`, `med_a_084.jpg`, `med_a_090.jpg`, `med_a_092.jpg`, `med_a_094.jpg`
### `government_id` (0 proposed training exclusions)
- No training template cluster exceeded the 5-sample cap (or category protected).


Full machine-readable list: `reports/efficientnet_dataset_revision_plan/proposed_training_exclusions_verified.csv`.

---

## 4. Remaining Dataset Distribution & Independent Source Groups
After proposed training-only exclusions: **863 total images** (**497 train**, **149 val**, **217 test**), retaining **Government ID at 100 Authentic / 100 Synthetic**:

|  | train | val | test | total | independent_groups |
| --- | --- | --- | --- | --- | --- |
| ('certificate_of_indigency', 'authentic') | 70 | 15 | 15 | 100 | 100 |
| ('certificate_of_indigency', 'synthetic') | 13 | 17 | 57 | 87 | 19 |
| ('electricity_bill', 'authentic') | 70 | 15 | 15 | 100 | 100 |
| ('electricity_bill', 'synthetic') | 14 | 12 | 23 | 49 | 37 |
| ('government_id', 'authentic') | 70 | 15 | 15 | 100 | 100 |
| ('government_id', 'synthetic') | 70 | 15 | 15 | 100 | 100 |
| ('medical_certificate', 'authentic') | 50 | 15 | 15 | 80 | 80 |
| ('medical_certificate', 'synthetic') | 69 | 15 | 15 | 99 | 99 |
| ('water_bill', 'authentic') | 64 | 15 | 15 | 94 | 94 |
| ('water_bill', 'synthetic') | 7 | 15 | 32 | 54 | 33 |

---

## 5. Metadata-Only Shortcut Verification Under Revised Training Set
Tested whether basic image metadata/statistics (`width`, `height`, `doc_area_ratio`, `blur_var`) still separate Authentic vs. Synthetic on `val` (`n=149`) after applying the 5-sample template cap to `train` (`n=497`):
- **Logistic Regression (metadata only)**: Accuracy = `0.9262`, Balanced Acc = `0.9263`, Macro F1 = `0.9262`, ROC-AUC = `0.9483`
- **Random Forest (metadata only)**: Accuracy = `1.0`, Balanced Acc = `1.0`, Macro F1 = `1.0`, ROC-AUC = `1.0`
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
