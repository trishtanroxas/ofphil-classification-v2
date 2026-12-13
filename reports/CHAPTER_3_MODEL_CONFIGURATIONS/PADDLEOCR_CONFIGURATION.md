# Stage 2 — PaddleOCR Text Detection, Script Routing, and Recognition Configuration

**Thesis-Ready Description:** Stage 2 uses a frozen dual-branch **PaddleOCR** (`PP-OCRv5` Mobile) architecture combining official pretrained DBNet text detection, a visual script router, fine-tuned Printed V4 recognition, and official pretrained Handwritten recognition (Google Cloud Vision strictly disabled).

## A. Text Detection (`PP-OCRv5_mobile_det`)
- **Architecture:** DBNet (`PPLCNetV3` + `RSEFPN` + `DBHead`), **Official Pretrained** (not fine-tuned). Source: `configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml`, `backend/app/services/paddleocr_bridge.py`.

## B. Script Routing
- **Active Method:** Non-training visual heuristic router (`printed | handwritten | uncertain`, `83.25%` Acc, `19.28%` HW Recall on `n=1,564`). MobileNetV3-Small prepared (`configs/stage2_mobilenetv3_small_script_router.yaml`) but not yet trained.

## C. Printed Text Recognition — Printed V4 (Fine-Tuned)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Architecture / Checkpoint | `PP-OCRv5_mobile_rec` / `models/pipeline_1/stage_02_ocr/staging_v4_printed_final/best_accuracy.pdparams` | **VERIFIED** | `configs/stage2_paddleocr_frozen_production_ready.yaml` |
| Input Size / Dict / Language | `48 × 320` (runtime bridge) / `ppocrv5_en_dict.txt` / English | **VERIFIED** | `paddleocr_bridge.py` L56 |
| Epochs / Best Epoch / Train / Locked Test | `30` / `4` / `13,011` train / `1,478` locked test (`89.31%` Norm CA, `75.58%` EM) | **VERIFIED** | `stage2_paddleocr_frozen_production_ready.yaml` |

## D. Handwritten Text Recognition (Official Pretrained)
| Parameter | Verified Value | Status | Source |
|---|---|---|---|
| Model / Checkpoint | Official `en_PP-OCRv5_mobile_rec` (`models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams`) | **VERIFIED** | `stage2_paddleocr_frozen_production_ready.yaml` |
| Fine-Tuned? | **No — Official Pretrained** (fine-tuned HW runs discontinued after underperforming on val) | **VERIFIED** | `PADDLEOCR_HANDWRITTEN_FINAL_SELECTION_REPORT.md` |
| Locked Test (`n=83`) | `49.69%` Norm CA, `32.53%` Norm EM, `63.53%` Norm NED | **VERIFIED** | `PADDLEOCR_HANDWRITTEN_FINAL_SELECTION_REPORT.md` |
