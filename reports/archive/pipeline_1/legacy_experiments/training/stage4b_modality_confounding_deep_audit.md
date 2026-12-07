# Stage 4B — Deep Modality Confounding & Shortcut Investigation

**Date:** 2026-11-30  
**Model & Split:** `EfficientNetV2SDocumentClassifier` (`smoke_test/stage4b_corrected/smoke_epoch1.pth`), `group_split_manifest_stage4b_corrected.csv` (`377 train / 70 val / 77 untouched test`, `0` SHA-256 & `0` dHash `<= 4` leakage).  
**Final Status:** **`CLEAN_WITH_LIMITATIONS`**

---

## 1. Full 524-Image Modality Distribution Audit

| Feature | AUTHENTIC (`n = 153`) | SYNTHETIC_MANIPULATED (`n = 371`) | Shortcut Risk |
|---|---:|---:|---|
| File Formats | `153` JPEG (`0` PNG) | `290` JPEG, `81` PNG | Moderate |
| EXIF Metadata Present | **`100.0%`** | **`0.0%`** | High (if metadata used) |
| Median Resolution (`W × H`) | **`2296 × 4032`** | **`864 × 1333`** | High |
| Median Aspect Ratio (`W / H`) | **`0.563`** (9:16 phone camera) | **`0.750`** (3:4 document render) | **Very High** |
| Median File Size (KB) | `3,212.1 KB` | `258.3 KB` | High |
| Mean Brightness / Contrast | `140.39` / `48.61` | `154.04` / `40.56` | Moderate |
| Median Sharpness (Laplacian var) | `628.37` | `1,413.76` | High |
| Mean Noise Std / Saturation | `7.76` / `34.10` | `11.07` / `27.90` | Moderate |

---

## 2. Controlled Modality Shortcut Experiments (`val`, `n = 70`: `23 AUTH`, `47 SYNTH`)

| Experiment | Val Loss | Accuracy | Macro-F1 | Mean Conf | Confusion Matrix | Interpretation |
|---|---:|---:|---:|---:|---|---|
| **Baseline** (Original Val) | `0.0291` | `1.0000` | `1.0000` | `0.9720` | `[[23, 0], [0, 47]]` | Clean split reference |
| **Exp A: Aspect-Preserving Pad + 384×384** | `74925.50` | **`0.3286`** | **`0.2473`** | `1.0000` | `[[23, 0], [47, 0]]` | **COLLAPSE:** Adding white borders breaks framing/aspect cue (`0.563` vs `0.750`) |
| **Exp B: Uniform JPEG `q=85`** | `0.0320` | `1.0000` | `1.0000` | `0.9695` | `[[23, 0], [0, 47]]` | NOT relying solely on PNG vs JPEG encoding |
| **Exp C: Metadata/EXIF Stripped** | `0.0291` | `1.0000` | `1.0000` | `0.9720` | `[[23, 0], [0, 47]]` | CNN does not read EXIF headers |
| **Exp D: Matched `864×1333` + JPEG `q=85` + No EXIF** | `0.0364` | `1.0000` | `1.0000` | `0.9658` | `[[23, 0], [0, 47]]` | NOT relying solely on raw pixel resolution |

## 3. Conclusion
Stage 4B has **zero data leakage** and is **not** a trivial PNG/EXIF shortcut, **but Exp A proves strong sensitivity to document framing, aspect ratio, and background acquisition cues** (phone camera vs. full-bleed digital render). Real-world print-and-scan manipulated samples are required before claiming acquisition-invariant forgery detection.
""",Overwrite:true,Path: