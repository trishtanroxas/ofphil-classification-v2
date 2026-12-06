# OFPHIL — YOLO11n Final V2 vs. Final V3 Comparison Report

## 1. Executive Summary & Checkpoint Selection

Both **YOLO11n Final V2** (`imgsz=640, mosaic=0.3, batch=4, best_ep=61`) and **YOLO11n Final V3** (`imgsz=960, mosaic=0.0, batch=2, best_ep=70`) were trained on the exact same verified 3-class dataset (`yolo11n_final_v2.yaml`: `478` train / `107` val / `104` test, `1,812` boxes, `0` cross-split source/SHA-256 overlap).

- **Validation Selection**: **V3** achieved higher validation **Precision (`0.879` vs `0.814`)**, **F1 (`0.8065` vs `0.7940`)**, and **`mAP@50` (`0.817` vs `0.804`)**, while **V2** achieved slightly higher validation **`mAP@50-95` (`0.431` vs `0.420`)** and **Recall (`0.775` vs `0.745`)**.
- **Historical Held-Out Test (`N=104`, `276` boxes)**: **V3** delivered a major gain on **`SIGNATURE`** (`mAP@50: 0.7005 → 0.7549`, `mAP@50-95: 0.3438 → 0.4044`, `F1: 0.6724 → 0.7600`) and tighter localization (**`mAP@75: 0.3259 → 0.3691`**), while **V2** retained higher `SEAL_OR_STAMP` recall (`0.5323` vs `0.4677`) and 2× faster inference (`9.83 ms` vs `20.07 ms`).
- **Recommendation**: Retain **V3 (`best.pt`)** when high precision (`87.9%` val), `mAP@50` (`81.7%` val), and `SIGNATURE` localization (`+6.1%` test `mAP@50-95`) are prioritized; keep **V2 (`best.pt`)** preserved as the faster `640px` baseline (`9.83 ms/img`).

---

## 2. Side-by-Side Comparison (`V2` vs. `V3`)

| Split / Metric | **YOLO11n Final V2 (`640px`, `mosaic=0.3`)** | **YOLO11n Final V3 (`960px`, `mosaic=0.0`)** | Delta (V3 − V2) |
| :--- | :---: | :---: | :---: |
| **Best Epoch / Completed** | 61 / 76 | 70 / 90 | — |
| **Val Precision / Recall / F1** | 0.814 / **0.775** / 0.7940 | **0.879** / 0.745 / **0.8065** | **+6.5% P** / −3.0% R / **+1.25% F1** |
| **Val `mAP@50` / `mAP@50-95`** | 0.804 / **0.431** | **0.817** / 0.420 | **+1.3%** / −1.1% |
| **Test Precision / Recall / F1** | **0.7039** / **0.6803** / **0.6919** | 0.6944 / 0.6445 / 0.6685 | −0.95% / −3.58% / −2.34% |
| **Test `mAP@50` / `mAP@75` / `mAP@50-95`** | **0.6782** / 0.3259 / 0.3609 | 0.6618 / **0.3691** / **0.3610** | −1.64% / **+4.32%** / +0.01% |
| **Test `SIGNATURE` F1 / `mAP@50` / `mAP@50-95`** | 0.6724 / 0.7005 / 0.3438 | **0.7600** / **0.7549** / **0.4044** | **+8.76% / +5.44% / +6.06%** |
| **Test `SEAL_OR_STAMP` F1 / `mAP@50` / `mAP@50-95`** | **0.5799** / **0.5585** / **0.3140** | 0.5115 / 0.4661 / 0.2719 | −6.84% / −9.24% / −4.21% |
| **Test `LOGO` F1 / `mAP@50` / `mAP@50-95`** | **0.8191** / **0.7756** / **0.4249** | 0.7310 / 0.7645 / 0.4067 | −8.81% / −1.11% / −1.82% |
| **Inference Latency / Model Size** | **9.83 ms/img** / 5.23 MB | 20.07 ms/img / 5.27 MB | 2× slower at `960px` |

---

## 3. Scientific Disclosures for Chapter 4
1. **Historical Held-Out Benchmark**: The 104-image test split was previously inspected during V2 evaluation and is reported as a historical held-out benchmark rather than a completely untouched independent test cohort.
2. **Simultaneous Parameter Changes**: Because V3 changed `imgsz (640→960)`, `mosaic (0.3→0.0)`, `batch (4→2)`, and `epochs (80→100)` simultaneously, the individual contribution of each change is unresolved.

---

## 4. Saved V3 Deliverables (`models/.../yolo11n_final_v3/` & `reports/.../v3/`)
- **Checkpoints & Config**: `weights/best.pt`, `weights/last.pt`, `args.yaml`, `results.csv`, `evaluation_metrics.json`
- **Metrics**: `yolo11n_final_v3_evaluation_metrics.json`, `yolo11n_final_v3_evaluation_metrics.csv`
- **5 Essential 300-DPI Figures**: `01_yolo11n_v3_loss_curves_300dpi.png`, `02_yolo11n_v3_learning_curves_300dpi.png`, `03_yolo11n_v3_test_confusion_matrix.png`, `04_yolo11n_v3_per_class_test_300dpi.png`, `05_yolo11n_v3_test_predictions_sample.jpg`
