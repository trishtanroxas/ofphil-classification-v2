"""Build the complete Google Colab YOLO11s V3 (1280x1280) export package."""
import json
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "colab_exports" / "yolo11s_v3_1280"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    # 1. Copy best 960-resolution checkpoint
    src_ckpt = ROOT / "models/pipeline_1/stage_03_element_localization/yolo11s_v2_highres960/weights/best.pt"
    dst_ckpt = OUT / "yolo11s_960_best.pt"
    shutil.copy2(src_ckpt, dst_ckpt)
    print("COPIED_CKPT:", dst_ckpt, round(dst_ckpt.stat().st_size / (1024 * 1024), 2), "MB")

    # 2. Package 689 images + 689 labels + Linux dataset.yaml
    src_ds = ROOT / "data/processed/pipeline1_final_v2/stage3_yolo11s_v1"
    zip_path = OUT / "yolo11s_v3_dataset.zip"
    linux_yaml = (
        "path: /content/yolo11s_dataset\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n\n"
        "names:\n"
        "  0: SIGNATURE\n"
        "  1: SEAL_OR_STAMP\n"
        "  2: LOGO\n"
    )
    img_cnt = lbl_cnt = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("dataset.yaml", linux_yaml)
        for sp in ("train", "val", "test"):
            for p in sorted((src_ds / "images" / sp).glob("*")):
                if p.is_file():
                    zf.write(p, f"images/{sp}/{p.name}")
                    img_cnt += 1
            for p in sorted((src_ds / "labels" / sp).glob("*.txt")):
                if p.is_file():
                    zf.write(p, f"labels/{sp}/{p.name}")
                    lbl_cnt += 1
    print("DATASET_ZIP:", zip_path, f"imgs={img_cnt}, lbls={lbl_cnt}, size={round(zip_path.stat().st_size / (1024 * 1024), 2)} MB")

    # 3. Build Google Colab Notebook
    nb = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# OFPHIL — Stage 3 YOLO11s V3 (1280×1280) Fine-Tuning on Google Colab (Tesla T4)\n",
                    "- **Init Checkpoint:** `yolo11s_960_best.pt` (960-res baseline: P=83.50%, R=78.10%, mAP50=82.50%, mAP50–95=48.60%)\n",
                    "- **Dataset:** 689 annotated images (`472` train / `113` val / `104` locked test), 3 classes (`SIGNATURE`, `SEAL_OR_STAMP`, `LOGO`)\n",
                    "- **Config:** `imgsz=1280`, `batch=4`, `epochs=50`, `patience=15`, `AdamW(lr0=1e-4)`, `amp=True`, `scale=0.35`, `mosaic=0.0`, `fliplr=0.0`, `flipud=0.0`.\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 1. Mount Google Drive (persistent checkpoints & auto-recovery) and verify Tesla T4 GPU\n",
                    "from google.colab import drive\n",
                    "drive.mount('/content/drive')\n",
                    "!pip -q install ultralytics>=8.3.0\n",
                    "import torch\n",
                    "assert torch.cuda.is_available(), 'Enable GPU runtime (Runtime -> Change runtime type -> T4 GPU)!'\n",
                    "print('GPU:', torch.cuda.get_device_name(0), '| VRAM:', round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1), 'GB')\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 2. Extract dataset zip to fast local Colab SSD (/content/yolo11s_dataset)\n",
                    "import pathlib, zipfile\n",
                    "DRIVE_DIR = pathlib.Path('/content/drive/MyDrive/OFPHIL_YOLO11s_V3_1280')\n",
                    "DRIVE_DIR.mkdir(parents=True, exist_ok=True)\n",
                    "ZIP_PATH = DRIVE_DIR / 'yolo11s_v3_dataset.zip'\n",
                    "INIT_CKPT = DRIVE_DIR / 'yolo11s_960_best.pt'\n",
                    "assert ZIP_PATH.exists(), f'Upload yolo11s_v3_dataset.zip to {DRIVE_DIR}'\n",
                    "assert INIT_CKPT.exists(), f'Upload yolo11s_960_best.pt to {DRIVE_DIR}'\n",
                    "DS_DIR = pathlib.Path('/content/yolo11s_dataset')\n",
                    "if not (DS_DIR / 'dataset.yaml').exists():\n",
                    "    with zipfile.ZipFile(ZIP_PATH) as zf:\n",
                    "        zf.extractall(DS_DIR)\n",
                    "print('Train:', len(list((DS_DIR/'images/train').glob('*'))), 'Val:', len(list((DS_DIR/'images/val').glob('*'))), 'Test:', len(list((DS_DIR/'images/test').glob('*'))))\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 3. GPU Memory & Numerical Stability Smoke Test (batch=4, imgsz=1280, AMP)\n",
                    "from ultralytics import YOLO\n",
                    "torch.cuda.reset_peak_memory_stats()\n",
                    "m = YOLO(str(INIT_CKPT))\n",
                    "m.model.to('cuda').train()\n",
                    "x = torch.randn(4, 3, 1280, 1280, device='cuda')\n",
                    "with torch.amp.autocast('cuda'):\n",
                    "    out = m.model(x)\n",
                    "alloc = torch.cuda.max_memory_allocated() / 1024**2\n",
                    "print(f'SMOKE_TEST_PASS: batch=4, imgsz=1280, AMP | peak_alloc={alloc:.1f} MB')\n",
                    "del m, x, out; torch.cuda.empty_cache()\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 4. Train YOLO11s V3 (1280x1280) with persistent Drive checkpoints & auto-resume\n",
                    "from ultralytics import YOLO\n",
                    "RUN_DIR = DRIVE_DIR / 'yolo11s_v3_1280_run'\n",
                    "LAST_PT = RUN_DIR / 'weights/last.pt'\n",
                    "if LAST_PT.exists():\n",
                    "    print('Resuming from:', LAST_PT)\n",
                    "    model = YOLO(str(LAST_PT))\n",
                    "    model.train(resume=True)\n",
                    "else:\n",
                    "    model = YOLO(str(INIT_CKPT))\n",
                    "    model.train(\n",
                    "        data='/content/yolo11s_dataset/dataset.yaml',\n",
                    "        epochs=50, patience=15, imgsz=1280, batch=4, device=0, workers=2,\n",
                    "        amp=True, optimizer='AdamW', lr0=1e-4, weight_decay=5e-4,\n",
                    "        scale=0.35, mosaic=0.0, mixup=0.0, copy_paste=0.0, fliplr=0.0, flipud=0.0,\n",
                    "        degrees=3.0, translate=0.05, hsv_h=0.01, hsv_s=0.25, hsv_v=0.20,\n",
                    "        project=str(DRIVE_DIR), name='yolo11s_v3_1280_run', exist_ok=True, seed=42, plots=True,\n",
                    "    )\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 5. Independent Locked Test-Set Evaluation (n=104) + 300-DPI Graphs\n",
                    "import csv, json, matplotlib.pyplot as plt\n",
                    "BEST_PT = DRIVE_DIR / 'yolo11s_v3_1280_run/weights/best.pt'\n",
                    "best_model = YOLO(str(BEST_PT))\n",
                    "tm = best_model.val(data='/content/yolo11s_dataset/dataset.yaml', split='test', imgsz=1280, batch=4, device=0, plots=True, project=str(DRIVE_DIR), name='locked_test_eval', exist_ok=True)\n",
                    "p, r, m50, m95 = float(tm.box.mp), float(tm.box.mr), float(tm.box.map50), float(tm.box.map)\n",
                    "f1 = 2 * p * r / (p + r + 1e-8)\n",
                    "per_cls = {tm.names[i]: {'P': round(float(tm.box.p[i]),4), 'R': round(float(tm.box.r[i]),4), 'mAP50': round(float(tm.box.ap50[i]),4), 'mAP50_95': round(float(tm.box.ap[i]),4)} for i in tm.names}\n",
                    "res = {'test_overall': {'P': round(p,4), 'R': round(r,4), 'F1': round(f1,4), 'mAP50': round(m50,4), 'mAP50_95': round(m95,4)}, 'per_class': per_cls}\n",
                    "(DRIVE_DIR / 'evaluation_results.json').write_text(json.dumps(res, indent=2))\n",
                    "print(json.dumps(res, indent=2))\n",
                    "rows = list(csv.DictReader((DRIVE_DIR / 'yolo11s_v3_1280_run/results.csv').open()))\n",
                    "col = lambda k: [float(r[c]) for r in rows for c in r if c.strip()==k]\n",
                    "eps = col('epoch')\n",
                    "fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))\n",
                    "ax[0].plot(eps, col('metrics/precision(B)'), label='Precision'); ax[0].plot(eps, col('metrics/recall(B)'), label='Recall'); ax[0].legend(); ax[0].set_title('YOLO11s V3 (1280) Precision & Recall'); ax[0].grid(alpha=0.3)\n",
                    "ax[1].plot(eps, col('metrics/mAP50(B)'), label='mAP50'); ax[1].plot(eps, col('metrics/mAP50-95(B)'), label='mAP50-95'); ax[1].legend(); ax[1].set_title('YOLO11s V3 (1280) mAP'); ax[1].grid(alpha=0.3)\n",
                    "plt.tight_layout(); plt.savefig(DRIVE_DIR / 'yolo11s_v3_1280_curves_300dpi.png', dpi=300); plt.show()\n",
                ],
            },
        ],
        "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"display_name": "Python 3", "name": "python3"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path = OUT / "OFPHIL_YOLO11s_V3_1280_Colab.ipynb"
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print("NOTEBOOK_SAVED:", nb_path)


if __name__ == "__main__":
    main()
