# OFPHIL — Final Physical-Document Grouping & Dataset Correction Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only (no original images deleted/modified; Pipeline 2 untouched; training NOT started — awaiting researcher approval).

---

## 1. Versioned Physically Grouped Manifests Created
- **EfficientNetV2-S**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v2_grouped/manifest_grouped_v2_locked.csv` (`1,322` images)
- **ResNet-50**: `data/processed/pipeline1_final_v2/stage1_resnet50/manifest_v3_physically_grouped_locked.csv` (`1,254` images; `1,254/1,254` matched to consistent `verified_physical_group_id`)
- **Machine-Readable Audit**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v2_grouped/physical_grouping_v2_audit.json`

## 2. Grouping & Leakage Audit Results
- **Total Images**: `1,322` (100% JPEG Q95, `0` missing/corrupt)
- **Unique Verified Physical Groups**: **`721`** (combining existing hash groups + confirmed ORB-RANSAC `≥35` inliers across all 9 document categories)
  - Supporting document ORB-RANSAC merges: `certificate_of_indigency = 40`, `electricity_bill = 88`, `medical_certificate = 22`, `water_bill = 80`.
- **Cross-Split Physical-Group Leakage**: **`0`**
- **Cross-Split SHA-256 Leakage**: **`0`** (`tr/va=0`, `tr/te=0`, `va/te=0`)
- **Samples Reassigned to Preserve Prior Holdout (`test > val > train`)**: `304`

## 3. Resulting Partition & Class Distribution (Strictly Holdout-Preserving)
| Partition | Authentic (`label=0`) | Synthetic Manipulated (`label=1`) | Total |
|---|---:|---:|---:|
| **Train** | 291 | 159 | **450** |
| **Validation** | 128 | 91 | **219** |
| **Test** | 244 | 409 | **653** |
| **Total** | **663** | **659** | **1,322** |

## 4. Documented Acquisition & Template Biases
- Standardized templates (official Philippine ID emblems/headers, barangay letterheads, utility bill layouts) can inflate keypoint similarity; only high-inlier pairs (`≥35` RANSAC inliers) were merged to avoid falsely merging unrelated documents.
- Research sample markings, synthetic headings, lighting/background variations, and front/back capture differences remain documented dataset limitations; all required research markings are preserved.

## 5. Researcher Decision Required Before Training
- **Option A**: Approve training EfficientNetV2-S on the strictly holdout-preserving `v2_grouped` split (`450` train / `219` val / `653` test, `0` leakage).
- **Option B**: Approve a clean group-stratified 70/15/15 re-split of the `721` verified physical groups (`~925` train / `~198` val / `~199` test, `0` leakage) to restore balanced training size before training.
