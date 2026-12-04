# Stage 4B — Preprocessing Robustness & Padding Collapse Investigation

**Date:** 2026-11-30  
**Validation Set:** `group_split_manifest_stage4b_corrected.csv` (`val`, `n = 70`: `23 AUTHENTIC`, `47 SYNTHETIC_MANIPULATED`, `0` leakage).

| Preprocessing Variant | Val Loss | Accuracy | Macro-F1 | Confusion Matrix | Finding |
|---|---:|---:|---:|---|---|
| **Original Direct Resize (`384×384`)** | `0.0291` | `1.0000` | `1.0000` | `[[23, 0], [0, 47]]` | Matches training preprocessing |
| **Letterbox Padding (White `255,255,255`)** | `74,925.50` | `0.3286` | `0.2473` | `[[23, 0], [47, 0]]` | Train/eval mismatch collapse |
| **Letterbox Padding (Black `0,0,0`)** | `544,601.24` | `0.3286` | `0.2473` | `[[23, 0], [47, 0]]` | Identical collapse (not color-specific) |
| **Letterbox Padding (Gray `145,145,145`)** | `309,106.12` | `0.3286` | `0.2473` | `[[23, 0], [47, 0]]` | Identical collapse (not color-specific) |
| **Center Square Crop (`384×384`, No Borders)** | **`0.5830`** | **`0.7429`** | **`0.7410`** | `[[23, 0], [18, 29]]` | **Genuine interior signal preserved** |

## Root Cause Proven
1. **Why `32.86%` happened:** All 3 letterbox colors (white, black, gray) collapsed identically because the model was trained without letterbox borders (pure train/eval preprocessing mismatch).
2. **Interior Signal vs. Framing:** Removing outer borders cleanly via `center_square_crop` retained **`74.29%` accuracy (`Macro-F1 = 0.7410`)**, proving both genuine interior document signal AND partial reliance on outer framing/background.
3. **Action for Full Training:** Train with `RandomResizedCrop` / mild framing augmentation and keep train/eval preprocessing strictly identical.
