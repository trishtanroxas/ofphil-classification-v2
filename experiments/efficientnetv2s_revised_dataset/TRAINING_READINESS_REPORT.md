# Revised EfficientNetV2-S Dataset Preparation & Readiness Report

**Experiment Scope:** Authentic-versus-Synthetic Document Classification (NOT independently validated real-world forgery detection).
**Training Status:** **STOPPED — Dataset prepared and verified; zero training initiated.**

## 1. Final Dataset Counts & Integrity
- **Total Eligible Images:** `993` (`499` Authentic, `494` Synthetic)
- **Newly Added Diverse Synthetic Images Included:** `0`
- **Exact SHA-256 Duplicates Excluded:** `7` (`certificate_of_indigency`: `3`)
- **Group-Aware Split:** Train `675` | Val `158` | Test `160`
- **Cross-Split Template Group Overlap:** `0` | **Cross-Split SHA-256 Overlap:** `0`

## 2. Fresh Shortcut Re-Audit (Dev Only, n = 833, Recomputed from Scratch)
- **Raw-File Metadata 5-Fold Grouped CV AUC:** `1.0000 ± 0.0000` (folds: `[1.0, 1.0, 1.0, 1.0, 1.0]`)
- **Processed-Image (EXIF + RGB + JPEG-92) 5-Fold Grouped CV AUC:** `0.9992 ± 0.0010` (folds: `[0.9984, 0.9999, 0.9976, 1.0, 1.0]`)

## 3. Readiness Recommendation
- Zero cross-split leakage verified. Because acquisition-level differences between camera-captured authentic scans and synthetic specimens still produce elevated metadata/image-statistics AUC (`0.9992`), future training should apply equivalent training-only brightness, contrast, blur, noise, and perspective augmentations and report results strictly as authentic-versus-synthetic screening.
