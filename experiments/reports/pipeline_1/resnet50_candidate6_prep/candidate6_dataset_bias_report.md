# ResNet-50 Candidate 6 — Dataset Bias & Artifact Audit Report

**Scope:** All `824` readable images in the Candidate 6 dataset across all 5 document classes.

---

## 1. Per-Class Acquisition, Format, Resolution & Visual Statistics

| Class | Total (`n`) | Synthetic / Authentic | File Format | Top Resolutions | Aspect Ratio (`mean ± std`) | Border / Center Gray (`0–255`) | Median Bytes/MP |
|---|---:|---|---|---|---|---|---|
| `certificate_of_indigency` | 160 | 100 / 60 (62.5% synth) | 100% JPEG | `1000x1413` (29), `1000x1333` (27), `2296x4080` (25) | `0.679 ± 0.074` | `111.5 / 154.1` | `235.9 KB` |
| `electricity_bill` | 138 | 100 / 38 (72.5% synth) | 71% JPEG / 29% PNG | `850x1134` (60), `2250x4000` (18), `2296x4080` (17) | `0.632 ± 0.141` | `116.6 / 158.4` | `334.2 KB` |
| `government_id` | 371 | 289 / 82 (77.9% synth) | **75.7% PNG** / 24.3% JPEG | `1774x887` (67), `1536x1024` (58), `2296x4080` (31) | **`1.294 ± 0.625`** | `128.5 / 165.2` | **`1.98 MB`** |
| `medical_certificate` | 27 | **0 / 27 (100% auth)** | 100% JPEG | `2296x4080` (13), `2250x4000` (8), `3024x4032` (5) | `0.605 ± 0.079` | **`91.7 / 152.5`** | `355.7 KB` |
| `water_bill` | 128 | 100 / 28 (78.1% synth) | 100% JPEG | `850x1134` (100), `2296x4080` (15), `2250x4000` (9) | `0.715 ± 0.073` | `125.4 / 156.2` | `209.8 KB` |

---

## 2. Identified Potential Shortcuts

1. **File Format & Compression Characteristics:**
   - `government_id` is `75.7%` lossless PNG (`1.98 MB/MP`), whereas `certificate_of_indigency`, `medical_certificate`, and `water_bill` are `100%` JPEG (`0.21–0.36 MB/MP`). Although ResNet-50 receives decoded RGB tensors, lossless PNG sharpness vs. JPEG block artifacts can provide a subtle unintended cue.
2. **Aspect Ratio & Resolution:**
   - `government_id` is predominantly landscape (`1.294 ± 0.625`), while all four paper document classes are portrait (`0.605–0.715`). Standard `Resize((224, 224))` reflects real physical geometry (ID card vs. paper sheet), but exact resolution/crop boundaries should not be memorized.
3. **Background & Border Contrast (`medical_certificate`):**
   - `medical_certificate` is `100%` authentic smartphone captures (`2296x4080`, `2250x4000`, `3024x4032`) with noticeably darker outer borders (`91.7` vs. `152.5` center — a `60.8`-point drop) compared to synthetic-heavy classes (`111.5–128.5`). Without border/lighting perturbation, the model could over-rely on dark table edges.
4. **Synthetic Template Dominance:**
   - `62.5%` to `78.1%` of non-medical classes are synthetic renders (`850x1134` utility bills, fixed-resolution indigency certificates, synthetic IDs). Evaluation will therefore report **overall**, **per-class**, and **authentic-vs-synthetic** breakdowns where informative.

---

## 3. Defensible Preprocessing & Training-Only Augmentation

To suppress acquisition shortcuts without destroying document structure:
- **Deterministic Preprocessing (Train / Val / Test):** `ImageOps.exif_transpose()` -> `RGB` -> `Resize((224, 224))` -> ImageNet normalization (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`).
- **Training-Only Augmentation (Moderate, Structure-Preserving):**
  - `RandomResizedCrop(224, scale=(0.85, 1.0), ratio=(0.85, 1.15))` — disrupts exact border/table-edge memorization while keeping >85% of document layout intact.
  - `RandomRotation(degrees=5)` & `RandomPerspective(distortion_scale=0.08, p=0.3)` — simulates realistic camera tilt without breaking document readability.
  - `ColorJitter(brightness=0.2, contrast=0.2, saturation=0.15, hue=0.02)` — neutralizes lighting/tone/paper-tint shortcuts.
  - `GaussianBlur(kernel_size=3, sigma=(0.1, 1.0))` with `p=0.2` — mitigates lossless-PNG vs. JPEG-sharpness shortcuts.
- **No horizontal/vertical flips** (flips destroy natural document text orientation and header/logo layout).
