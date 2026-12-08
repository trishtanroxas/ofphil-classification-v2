# OFPHIL — Feasibility Report: Standardizing ResNet-50 & EfficientNetV2-S Partitions to 70:15:15

**Status:** Read-Only Feasibility Analysis (no datasets modified; no training launched; locked test sets untouched).  
**Grouping Key Audited:** `verified_group_id` (atomic physical-document & near-duplicate groups).

---

## Executive Verdict

| Dataset | Total Images | Verified Groups (Max Size) | Current Locked Split | Target 70:15:15 | Closest Valid Split (Locked Test Preserved) | Closest Valid Split (If Test Re-Partitioned) |
|---|---:|---:|---|---|---|---|
| **ResNet-50** (`stage1_resnet50_jpeg95_v1`) | `1,254` | `963` (max `39`) | **`878 / 171 / 205`** (`70.0% / 13.6% / 16.4%`) | `878 / 188 / 188` | **`861 / 188 / 205`** (`68.7% / 15.0% / 16.4%`) | `~878 / 188 / 188` (`70.0% / 15.0% / 15.0%`) |
| **EfficientNetV2-S** (`stage4a_jpeg95_v4_optionC2`) | `1,322` | `1,028` (max `39`) | **`758 / 184 / 380`** (`57.3% / 13.9% / 28.7%`) | `926 / 198 / 198` | **`744 / 198 / 380`** (`56.3% / 15.0% / 28.7%`) | **`897 / 206 / 219`** (`67.9% / 15.6% / 16.6%`) |

### Key Conclusions

1. **Exact `70:15:15` is NOT possible without unlocking the existing locked test sets:**
   - **ResNet-50** currently has `205` locked test images (`16.35%`, `+17` over `188`). Because `878 + 188 + 205 = 1,271 > 1,254`, keeping the locked test set intact means moving `17` images from `train` to `val` gives **`861 / 188 / 205` (`68.66% / 14.99% / 16.35%`)**.
   - **EfficientNetV2-S (Option C2)** currently has `380` locked test images (`28.74%`, `+182` over `198`) because large physical-document groups (up to `39` images per group) and authentic/counterfeit pairs were locked into `test` to guarantee zero leakage. Keeping the locked test set intact limits `train + val` to `942` images (`71.26%`), so the closest locked-test split is **`744 / 198 / 380` (`56.28% / 14.98% / 28.74%`)**.

2. **Why Deviations from Exact 70:15:15 Occur (Even if Re-Partitioned):**
   - **Atomic Physical-Document Groups (`max_group_size = 39`):** Related scans/photos of the same physical document must stay together in a single partition. Moving one 39-image group shifts a split by `~3%` at once.
   - **Multi-Attribute Stratification:** EfficientNetV2-S must simultaneously balance both `document_category` (11 categories) and `authenticity_label` (`AUTHENTIC` vs. `COUNTERFEIT`), causing natural integer/group rounding deviations (`897 / 206 / 219`, or `67.85% / 15.58% / 16.57%`).

3. **Scientific Recommendation:**
   - **For ResNet-50:** **Retain the current `878 / 171 / 205` (`70.0% / 13.6% / 16.4%`) split** (already within `1.4%` of `70:15:15` while preserving 100% locked test-set integrity and `70.0%` training coverage).
   - **For EfficientNetV2-S:** **Retain the locked Option C2 `758 / 184 / 380` (`57.3% / 13.9% / 28.7%`) split** for thesis integrity (a larger locked test set of `380` images actually *strengthens* statistical confidence in test-set authenticity metrics and avoids any accusation of post-hoc test-set re-splitting). Only create a new `v5` `~68:16:16` split if you explicitly want to retire all prior Option C2 test evaluations and treat `v5` as a brand-new benchmark.
