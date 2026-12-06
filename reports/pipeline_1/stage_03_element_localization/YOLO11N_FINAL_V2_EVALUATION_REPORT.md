# OFPHIL — Pipeline 1 Stage 3 YOLO11n Final V2 Evaluation Report

## 1. Executive Summary

We exported the freshly merged 3-class element localization dataset (`689` images, `1,812` valid bounding boxes, `0` cross-split source/SHA-256 overlap) and trained **YOLO11n Final V2** (`models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v2/weights/best.pt`, `5.23 MB`, `9.83 ms/img` FP32 inference) on an **NVIDIA RTX 3050 4 GB GPU** (`peak_vram ~0.78 GB`).

- **Best Epoch**: `61` (early stopped at Epoch `76` with `patience=15`; Ultralytics fitness `0.1 * mAP@50 + 0.9 * mAP@50-95`).
- **Validation (`107` images, `296` boxes)**: `Precision=0.814`, `Recall=0.775`, **`mAP@50=0.804`**, **`mAP@50-95=0.431`**.
- **Locked Test (`104` images, `276` boxes, FP32)**: `Precision=0.7039`, `Recall=0.6803`, **`F1=0.6919`**, **`mAP@50=0.6782`**, `mAP@75=0.3259`, **`mAP@50-95=0.3609`**.

---

## 2. Dataset Summary (`yolo11n_final_v2.yaml`)

| Class (ID) | Train Boxes | Val Boxes | Test Boxes | Total Boxes |
| :--- | :---: | :---: | :---: | :---: |
| `0: SIGNATURE` | 518 | 129 | 117 | **764** |
| `1: SEAL_OR_STAMP` | 264 | 69 | 62 | **395** |
| `2: LOGO` | 458 | 98 | 97 | **653** |
| **Total (`689` images)** | **1,240** (`478` imgs) | **296** (`107` imgs) | **276** (`104` imgs) | **1,812** |

- `THUMBMARK` (`26` boxes) cleanly excluded; `1` OOB box clamped during export; `0` invalid boxes; `0` cross-split `source_document_id` or `SHA256` overlap.

---

## 3. Locked Test Evaluation (`N = 104` Images, `276` Boxes, FP32)

| Class | Precision | Recall | F1-Score | mAP@50 | mAP@50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **ALL (Overall)** | **0.7039** | **0.6803** | **0.6919** | **0.6782** | **0.3609** |
| `0: SIGNATURE` | 0.6615 | 0.6838 | 0.6724 | 0.7005 | 0.3438 |
| `1: SEAL_OR_STAMP` | 0.6368 | 0.5323 | 0.5799 | 0.5585 | 0.3140 |
| `2: LOGO` | 0.8135 | 0.8247 | 0.8191 | 0.7756 | 0.4249 |

- **Speed**: `0.40 ms` preprocess · **`9.83 ms` inference** · `1.37 ms` postprocess (`~11.6 ms/img` total).
- **Generalization Limitations**: `SEAL_OR_STAMP` has the lowest recall (`0.5323`) due to having the fewest training instances (`264`) and visually faint dry/embossed seals; `58%` of all target boxes occupy `<1%` of the full-page image area at `640px` resolution.

---

## 4. Saved Deliverables
- **Dataset & Audit**: `data/processed/pipeline1_final_v2/stage3_yolo11n/yolo11n_final_v2.yaml` · `yolo11n_final_v2_manifest.csv` · `yolo11n_dataset_audit.json`
- **Checkpoints & Logs**: `models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v2/weights/best.pt` · `last.pt` · `results.csv` · `args.yaml`
- **Metrics**: `reports/pipeline_1/stage_03_element_localization/yolo11n_final_v2_evaluation_metrics.json` · `yolo11n_final_v2_evaluation_metrics.csv`
- **5 Essential 300-DPI Figures**:
  1. `01_yolo11n_loss_curves_300dpi.png`
  2. `02_yolo11n_learning_curves_300dpi.png`
  3. `03_yolo11n_test_confusion_matrix.png`
  4. `04_yolo11n_per_class_test_300dpi.png`
  5. `05_yolo11n_test_predictions_sample.jpg`
