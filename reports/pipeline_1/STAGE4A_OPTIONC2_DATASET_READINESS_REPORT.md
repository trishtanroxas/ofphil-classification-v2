# OFPHIL — Stage 4A Option C2 Corrected Dataset Readiness Report

**Date**: 2026-12-08  
**Execution Mode**: CPU-only (YOLO11s GPU training undisturbed; EfficientNetV2-S training NOT started).  
**Manifest**: `data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v4_optionC2/manifest_optionC2_locked.csv` (`1,322` images, 100% JPEG Q95).

## 1. Root Cause of Water Bill & Electricity Bill Deficit (Confirmed)
- In Option C (`v3_optionC`), applying `dHash <= 8` across utility bills collapsed **78** synthetic `water_bill` images (`optC_water_bill_0677`) and **57** synthetic `electricity_bill` images (`optC_electricity_bill_0520`) into single template mega-groups that touched a prior `test` sample, pulling them out of `train`/`val`.
- **Correction (Option C2)**: Restored verified hash/provenance `group_id` (`s4grp_*`, `1,028` groups), preserved **100% of original independent test holdout groups (`380` images)**, and group-stratified the remaining `942` dev images via `StratifiedGroupKFold(k=5)`.

## 2. Corrected Option C2 Split & Class Distribution
| Partition | Authentic (`0`) | Synthetic Manipulated (`1`) | Total | Share |
|---|---:|---:|---:|---:|
| **Train** | 416 | 342 | **758** | **57.3%** |
| **Validation** | 99 | 85 | **184** | **13.9%** |
| **Test (Locked Holdout)** | 148 | 232 | **380** | **28.7%** |
| **Total** | **663** | **659** | **1,322** | **100.0%** |

- **Training-Only Class Weight**: `BCEWithLogitsLoss(pos_weight = 1.2164)`
- **Leakage Verification**: `0` cross-split `verified_group_id` overlaps (including `train-to-val = 0`), `0` cross-split SHA-256 overlaps (`0 / 0 / 0`).
- **Conservative Clean Independent Test Subset**: **`262`** test images (`conservative_eval_eligible = True`), excluding test samples from the `31` unresolved multi-angle ID candidate groups.

## 3. Per-Category × Per-Split × Per-Class Coverage (Option C2)
| Category | Train (`Auth / Manip`) | Val (`Auth / Manip`) | Test (`Auth / Manip`) |
|---|---:|---:|---:|
| `certificate_of_indigency` | `64 / 50` | `16 / 15` | `20 / 32` |
| `electricity_bill` | `64 / 52` | `16 / 12` | `20 / 16` |
| `license` | `44 / 42` | `10 / 10` | `14 / 44` |
| `medical_certificate` | `64 / 64` | `16 / 15` | `20 / 20` |
| `passport` | `32 / 28` | `8 / 6` | `10 / 63` |
| `philid` | `30 / 40` | `6 / 10` | `14 / 20` |
| `photocopy` | `38 / 0` | `9 / 0` | `24 / 0` |
| `umid` | `16 / 12` | `3 / 3` | `6 / 5` |
| `water_bill` | `64 / 54` | `15 / 14` | `20 / 32` |


---

## 4. Final Conservative Validation & Test Eligibility Verification (CPU-Only)
- **Train-to-Validation Independence**: `15` unresolved multi-angle ID candidate groups spanned `train` and `val` (`26` validation samples). Added `conservative_val_eligible` to `manifest_optionC2_locked.csv`:
  - **Conservative Validation Subset (for checkpoint selection & temperature/threshold calibration)**: **`158 / 184`** (`82` Authentic / `76` Synthetic Manipulated) — `0` unresolved `train-val` multi-angle candidates.
- **Primary Evaluation — 262-Image Conservative Clean Test Subset** (`conservative_eval_eligible = True`, `109` Authentic / `153` Synthetic Manipulated):
  - `certificate_of_indigency`: `20 Auth / 32 Manip`
  - `electricity_bill`: `20 Auth / 16 Manip`
  - `license`: `7 Auth / 10 Manip`
  - `medical_certificate`: `20 Auth / 20 Manip`
  - `passport`: `6 Auth / 28 Manip`
  - `philid`: `6 Auth / 12 Manip`
  - `photocopy`: `9 Auth / 0 Manip`
  - `umid`: `1 Auth / 3 Manip`
  - `water_bill`: `20 Auth / 32 Manip`
- **Supplementary Evaluation**: Full **`380`-image locked test set** (`148` Authentic / `232` Synthetic Manipulated) retained intact; 100% of previously locked holdout restrictions preserved.
- **Documented Biases**: Standardized official templates (ID emblems, utility bill layouts), required research sample markings/watermarks (preserved), and lighting/background/camera-angle acquisition differences remain documented study limitations.
