# OFPHIL YOLO11s-Seg V6 — Google Colab Setup Guide

## Google Drive Folder Structure
```text
MyDrive/
├── OFPHIL_YOLO_V5/
│   └── runs/yolo11s_seg_v5_combined/weights/best.pt   (existing V5 Epoch-26 checkpoint reused automatically)
└── OFPHIL_YOLO_V6/
    ├── ofphil_yolo11s_seg_v6_colab.ipynb
    ├── yolo11s_seg_stage3_v6_institutional.zip        (upload ONLY under authorized/de-identified thesis clearance)
    └── runs/                                          (auto-created; persists best.pt, last.pt, and per-epoch checkpoints)
```

## Exact Notebook Cells to Execute
1. **Cell 1:** GPU check (`nvidia-smi`) & install `ultralytics`.
2. **Cell 2:** Mount Drive, verify V5 `best.pt` class order (`{0: 'SIGNATURE', 1: 'SEAL_OR_STAMP', 2: 'LOGO'}`), verify ZIP64 integrity (`testzip()`), extract, and run the pre-training OOB/count gate (aborts if any defect is found).
3. **Cell 3 (Manual Launch):** Runs 20-epoch OFPHIL institutional domain adaptation (`lr0=0.0001`, `scale=0.2`, `hsv_s=0.25`, `hsv_v=0.2`, `mask_ratio=2`, `save_period=1`). Auto-resumes from `last.pt` if Colab disconnects.
4. **Cell 4:** Evaluates V6 `best.pt` on institutional `val` (`113` images) and `test` (`104` images) with identical settings (`imgsz=960`, `batch=8`, `plots=True`).
