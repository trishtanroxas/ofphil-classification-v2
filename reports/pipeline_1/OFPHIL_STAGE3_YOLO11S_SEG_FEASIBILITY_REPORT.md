# OFPHIL Pipeline 1 Stage 3 — YOLO11s-Seg Corrected Dataset & Training Readiness Report

**Date:** 2026-12-11  
**Dataset YAML:** `data/processed/yolo11s_seg_stage3/dataset.yaml`  
**Inventory CSV:** `reports/pipeline_1/stage3_segmentation_dataset_inventory.csv`

---

## 1. Implementation Changes & Exact Annotation Reconciliation
- Rewrote `scripts/prepare_yolo11s_seg_dataset.py` to perform **per-instance, class-aware, one-to-one IoU matching (`IoU >= 0.45`)** against `stage3_yolov8s_seg` polygons instead of replacing whole-image label files.
- **Exact Accounting (`1,811` total — 0 omitted, 0 double-counted):**
  - `EXISTING_VERIFIED_SEG`: **`106`**
  - `AUTO_BOX_GUIDED_PSEUDO`: **`1,681`**
  - `UNRESOLVED_BOX_FALLBACK_REVIEW`: **`24`** (flagged in inventory CSV; preserved via fallback boundary so no object silently becomes unlabeled background)
  - **Sum:** `106 + 1,681 + 24 = 1,811` (exact match to `stage3_yolo11s_v1`).

## 2. Per-Split & Per-Class Annotation Counts (`689` Images)

| Split | Images | Total Instances | `0: SIGNATURE` | `1: SEAL_OR_STAMP` | `2: LOGO` |
|---|---:|---:|---:|---:|---:|
| **Train** | 472 | 1,216 | 504 | 260 | 452 |
| **Val** | 113 | 319 | 142 | 73 | 104 |
| **Test (Reused)** | 104 | 276 | 117 | 62 | 97 |
| **TOTAL** | **689** | **1,811** | **763** | **395** | **653** |

## 3. Annotation Quality, Leakage & Evaluation Findings
- **Leakage Checks:** `0` exact SHA-256 cross-split overlaps and `0` perceptual dHash near-duplicate cross-split overlaps (`train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0`). Because holder-ID/capture-session metadata is unavailable, zero hash overlap does not prove complete physical-source independence.
- **Evaluation Protocol:** Bounding-box detection metrics are evaluated against the original `1,811` ground-truth boxes; mask mAP on `val` and `test` must be reported explicitly as **provisional pseudo-label-based mask metrics** (and `test` as a reused split). Stage 4B retains original element crops alongside masks.

## 4. Actual Training-Step GPU Smoke Test (RTX 3050 4 GB VRAM)
- **Config:** `models/pretrained/yolo11s-seg.pt`, `imgsz=960`, `batch=2`, `AMP=True`, `workers=0` (full forward + loss + backward + AdamW optimizer step).
- **Result:** **PASSED** — **`1,366.4 MB` peak allocated VRAM** / **`1,606.0 MB` peak reserved VRAM** (< 40% of 4 GB VRAM).

## 5. Final Verdict: **`CONDITIONAL GO`**
Ready for manual staging training at `imgsz=960` (all `1,811` instances preserved, `0` hash/dHash leakage, RTX 3050 verified), conditional on reporting mask mAP as provisional pseudo-label metrics and keeping production `YOLO11s` untouched until validated.

## 6. Exact Manual PowerShell Training Command
```powershell
.\venv312\Scripts\python.exe scripts\train_yolo11s_seg_stage3.py --model models\pretrained\yolo11s-seg.pt --epochs 30 --imgsz 960 --batch 2 --patience 10 --seed 42
```
