# OFPHIL YOLO11s-Seg V5 — Google Colab Setup Guide

## ⚠️ CRITICAL PRIVACY & AUTHORIZATION GATE
Before uploading `yolo11s_seg_v5_combined.zip` to Google Drive/Colab:
- The combined V5 dataset (`data/processed/yolo11s_seg_stage3_v5_combined/`) contains **394 authentic institutional beneficiary documents (`*_a_*`)** in `train` (plus institutional `val` and `test`).
- **Do NOT upload institutional patient documents to Google Drive/Colab** unless you have explicit institutional authorization / de-identification clearance.
- If cloud upload is **not** authorized, run training **locally** on your RTX 3050 using `data/processed/yolo11s_seg_stage3_v5_combined/dataset.yaml` (with `batch=2`, `workers=0`), OR upload only public-only data to Colab.

## Google Drive Folder Structure (Once Authorized)
```text
MyDrive/
└── OFPHIL_YOLO_V5/
    ├── yolo11s_seg_v5_combined.zip
    ├── yolo11s_seg_v4_best.pt
    ├── ofphil_yolo11s_seg_v5_colab.ipynb
    └── runs/   (auto-created by Colab; persists best.pt, last.pt, and every-5-epoch checkpoints)
```

## Step-by-Step Colab Execution
1. Open `ofphil_yolo11s_seg_v5_colab.ipynb` in Google Colab (`Runtime` → `Change runtime type` → **T4 / L4 / A100 GPU**).
2. Run **Cell 1** (GPU detection; auto-selects `batch=8` on T4 15 GB or `batch=16` on L4/A100 ≥20 GB).
3. Run **Cell 2** (Mount Google Drive, unzip dataset to `/content/datasets/yolo11s_seg_v5_combined`, write Linux `dataset.yaml`).
4. Run **Cell 3** (Starts 120-epoch AdamW cosine continuation from `yolo11s_seg_v4_best.pt`, `lr0=0.0003`, `mask_ratio=2`, `mosaic=0.0`, `save_period=5`; if Colab disconnects, re-run Cells 1–3 to auto-resume from Drive `last.pt`).
5. Run **Cell 4** (Evaluates `best.pt` on `val` and locked `test`).
6. Download `MyDrive/OFPHIL_YOLO_V5/runs/yolo11s_seg_v5_combined/weights/best.pt` to your local repository.
