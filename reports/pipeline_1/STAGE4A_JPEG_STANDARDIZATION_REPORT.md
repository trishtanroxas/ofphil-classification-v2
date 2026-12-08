# OFPHIL — Stage 4A EfficientNetV2-S Dataset JPEG Standardization Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only re-encoding & validation (no ongoing training interrupted; original images preserved untouched).  
**Training Readiness Verdict**: **READY** *(awaiting researcher review and authorization before starting EfficientNetV2-S training)*.

---

## 1. Dataset Locations
- **Source Manifest**: `data/processed/authenticity/stage4_standardized_v1/manifest_standardized_v1_locked.csv` (`1,322` rows)
- **Processed Dataset Directory**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/images/`
- **Updated Locked Manifest**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/manifest_locked.csv`
- **Machine-Readable Audit**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/standardization_audit.json`

## 2. Conversion Parameters (Actual Re-Encoding)
- EXIF orientation corrected via `ImageOps.exif_transpose()`
- Converted to `RGB`
- Re-encoded to `.jpg` via `Pillow` (`format="JPEG"`, `quality=95`, `subsampling=0` [4:4:4])
- EXIF metadata stripped from processed copies; original provenance preserved in `original_image_path`
- Document content, aspect ratio, and required research sample markings preserved

## 3. Dataset Counts, Format & Partition Verification
| Metric | Value |
|---|---|
| Original Dataset Count | `1,322` |
| Converted & Verified Count | **`1,322`** (`0` missing, `0` corrupted) |
| Authentic (`label=0`) | **`663`** (`100%` JPEG Q95 `.jpg`) |
| Synthetic Manipulated (`label=1`) | **`659`** (`100%` JPEG Q95 `.jpg`; originally `365` PNG + `294` JPEG) |
| Locked Partitions | Train = **`675`**, Validation = **`267`**, Test = **`380`** |
| Cross-Split SHA-256 Overlap | `tr/va = 0`, `tr/te = 0`, `va/te = 0` |
| Cross-Split Exact dHash Overlap | `tr/va = 0`, `tr/te = 0`, `va/te = 0` |

## 4. Training Configuration Updated (`train_efficientnetv2s_stage4a.py`)
- Updated `DEFAULT_MANIFEST` to `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v1/manifest_locked.csv`.
- Configured symmetric training-only augmentations (`RandomRotation(4)`, `ColorJitter(0.12, 0.12)`, `GaussianBlur`, `RandomGrayscale(0.10)`) with **horizontal and vertical flips explicitly excluded** to preserve realistic document text/layout orientation.
- Deterministic `384×384` ImageNet-normalized preprocessing shared across validation, testing, and backend inference.

## 5. Remaining Acquisition Bias Limitations
JPEG Q95 standardization removes file-format shortcut learning (PNG vs JPEG) and standardizes chroma subsampling/metadata, but does not eliminate all potential acquisition differences (camera sensor noise, lighting, background surfaces, or resolution differences). These remain documented dataset limitations.
