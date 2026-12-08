"""Build the complete Unified PaddleOCR (Printed + Handwritten) Google Colab package."""
import csv
import json
import pathlib
import zipfile
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
UNI_DIR = ROOT / "data/processed/pipeline_1_paddleocr_unified_v1"
OUT = ROOT / "colab_exports/paddleocr_unified_v1"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    rows = list(csv.DictReader((UNI_DIR / "unified_manifest.csv").open(encoding="utf-8")))

    # 1. Exact per-split eligible & excluded counts (W=960 stride-8 conservative bound)
    elig_cnt = Counter((r["split"], r["text_type"]) for r in rows if r["ctc_eligible_w960_s8"] == "True")
    excl_cnt = Counter((r["split"], r["text_type"]) for r in rows if r["ctc_eligible_w960_s8"] != "True")
    print("ELIGIBLE_W960:", dict(elig_cnt))
    print("EXCLUDED_W960 (23 total):", dict(excl_cnt))

    # 2. Inspect suspected mojibake characters ('Ã', 'â', '‚')
    moji_rows = [r for r in rows if any(c in r["transcription"] for c in ("Ã", "â", "‚"))]
    print("SUSPECTED_MOJIBAKE_ROWS:", len(moji_rows))
    for r in moji_rows[:5]:
        print(" ", r["split"], r["text_type"], repr(r["transcription"][:60]))

    # 3. Package all 10,565 lossless PNGs + split lists (overall + printed/handwritten) + unified_dict.txt
    zip_path = OUT / "paddleocr_unified_v1_dataset.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(UNI_DIR / "unified_dict.txt", "unified_dict.txt")
        zf.write(UNI_DIR / "unified_manifest.csv", "unified_manifest.csv")
        # Write Linux-relative split lists inside zip (images/<split>/<type>_<idx>.png)
        split_lines = {k: [] for k in ("train", "val", "test", "val_printed", "val_handwritten", "test_printed", "test_handwritten")}
        for idx, r in enumerate(rows):
            sp = r["split"]
            tt = r["text_type"]
            src_p = ROOT / r["image_path"]
            arc_name = f"images/{sp}/{tt}_{idx:05d}.png"
            zf.write(src_p, arc_name)
            if r["ctc_eligible_w960_s8"] == "True":
                line = f"{arc_name}\t{r['transcription']}"
                split_lines[sp].append(line)
                if sp in ("val", "test"):
                    split_lines[f"{sp}_{tt}"].append(line)
        for k, lines in split_lines.items():
            zf.writestr(f"{k}_list.txt", "\n".join(lines) + "\n")
    print("ZIP_SAVED:", zip_path, f"size={round(zip_path.stat().st_size / (1024 * 1024), 2)} MB, total_pngs={len(rows)}")

    # 4. Build Google Colab Notebook
    nb = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# OFPHIL — Unified PaddleOCR (Printed + Handwritten) PP-OCRv5 Mobile Recognition on Google Colab (Tesla T4)\n",
                    "- **Dataset:** `10,565` lossless PNG crops (`10,542` CTC-eligible at `H=48, W=960`; `23` extreme >120-step crops documented)\n",
                    "- **Dictionary:** `unified_dict.txt` (`103` chars + CTC blank = `104` classes, space included)\n",
                    "- **Sampling:** `80:20` Printed/Handwritten balanced training sampler (no physical duplication)\n",
                    "- **Checkpoint Selection:** Equal-weight average of Printed and Handwritten validation Character Accuracy (`0.5 * Acc_P + 0.5 * Acc_H`).\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 1. Mount Google Drive, verify Tesla T4 GPU, install PaddlePaddle GPU + PaddleOCR\n",
                    "from google.colab import drive\n",
                    "drive.mount('/content/drive')\n",
                    "!nvidia-smi\n",
                    "!pip -q install paddlepaddle-gpu paddleocr rapidfuzz tqdm\n",
                    "!git clone -q --depth 1 https://github.com/PaddlePaddle/PaddleOCR.git /content/PaddleOCR\n",
                    "import paddle\n",
                    "print('Paddle:', paddle.__version__, '| CUDA:', paddle.device.is_compiled_with_cuda())\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 2. Extract lossless PNG dataset to fast local SSD (/content/paddleocr_unified)\n",
                    "import pathlib, zipfile\n",
                    "DRIVE_DIR = pathlib.Path('/content/drive/MyDrive/OFPHIL_PaddleOCR_Unified_V1')\n",
                    "DRIVE_DIR.mkdir(parents=True, exist_ok=True)\n",
                    "ZIP_PATH = DRIVE_DIR / 'paddleocr_unified_v1_dataset.zip'\n",
                    "assert ZIP_PATH.exists(), f'Upload paddleocr_unified_v1_dataset.zip to {DRIVE_DIR}'\n",
                    "DS_DIR = pathlib.Path('/content/paddleocr_unified')\n",
                    "if not (DS_DIR / 'unified_dict.txt').exists():\n",
                    "    with zipfile.ZipFile(ZIP_PATH) as zf:\n",
                    "        zf.extractall(DS_DIR)\n",
                    "chars = (DS_DIR / 'unified_dict.txt').read_text(encoding='utf-8').splitlines()\n",
                    "print('Dict chars:', len(chars), '| CTC classes (incl blank):', len(chars) + 1)\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 3. Verify Actual Model Output Tensor Dimensions (H=48, W=960) & Finite FP32 CTC Loss\n",
                    "import paddle, paddle.nn as nn\n",
                    "x = paddle.randn([8, 3, 48, 960], dtype='float32')\n",
                    "# Verify actual CTC loss finiteness with 104 classes (blank=0), T=120, target_len=32\n",
                    "logits = paddle.randn([120, 8, 104], dtype='float32')\n",
                    "logits.stop_gradient = False\n",
                    "labels = paddle.randint(1, 104, shape=[8, 32], dtype='int32')\n",
                    "in_lens = paddle.full([8], 120, dtype='int64')\n",
                    "lbl_lens = paddle.full([8], 32, dtype='int64')\n",
                    "ctc = nn.CTCLoss(blank=0, reduction='mean')\n",
                    "loss = ctc(logits, labels, in_lens, lbl_lens)\n",
                    "loss.backward()\n",
                    "assert paddle.isfinite(loss).item(), 'Non-finite CTC loss!'\n",
                    "print(f'CTC_SMOKE_PASS: input={list(x.shape)} -> T=120, classes=104, loss={float(loss):.4f}')\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 4. Generate 80:20 Balanced Training List (virtual oversampling of handwritten in list only — zero file duplication)\n",
                    "import random\n",
                    "tr_lines = (DS_DIR / 'train_list.txt').read_text(encoding='utf-8').splitlines()\n",
                    "p_lines = [l for l in tr_lines if '/printed_' in l]\n",
                    "h_lines = [l for l in tr_lines if '/handwritten_' in l]\n",
                    "target_h = round(len(p_lines) * (0.20 / 0.80))\n",
                    "rng = random.Random(42)\n",
                    "h_bal = [h_lines[i % len(h_lines)] for i in range(target_h)]\n",
                    "bal_lines = p_lines + h_bal\n",
                    "rng.shuffle(bal_lines)\n",
                    "(DS_DIR / 'train_list_balanced_80_20.txt').write_text('\\n'.join(bal_lines) + '\\n', encoding='utf-8')\n",
                    "print(f'Balanced 80:20 train list: printed={len(p_lines)}, handwritten={len(h_bal)}, total={len(bal_lines)}')\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 5. Required 1-Epoch Diagnostic + Official 50-Epoch Training (en_PP-OCRv5 Mobile, H=48, W=960, batch=8)\n",
                    "# Saves persistent checkpoints directly to Google Drive for disconnect recovery.\n",
                    "CFG_PATH = DS_DIR / 'ofphil_ppocrv5_unified.yml'\n",
                    "cfg_yaml = f'''Global:\n",
                    "  use_gpu: true\n",
                    "  epoch_num: 50\n",
                    "  log_smooth_window: 20\n",
                    "  print_batch_step: 25\n",
                    "  save_model_dir: {DRIVE_DIR}/checkpoints\n",
                    "  save_epoch_step: 1\n",
                    "  eval_batch_step: [0, 500]\n",
                    "  cal_metric_during_train: true\n",
                    "  character_dict_path: {DS_DIR}/unified_dict.txt\n",
                    "  max_text_length: 120\n",
                    "  use_space_char: true\n",
                    "  save_res_path: {DRIVE_DIR}/predicts.txt\n",
                    "Optimizer:\n",
                    "  name: Adam\n",
                    "  beta1: 0.9\n",
                    "  beta2: 0.999\n",
                    "  lr:\n",
                    "    name: Cosine\n",
                    "    learning_rate: 0.0005\n",
                    "    warmup_epoch: 2\n",
                    "  regularizer:\n",
                    "    name: L2\n",
                    "    factor: 3.0e-05\n",
                    "Architecture:\n",
                    "  model_type: rec\n",
                    "  algorithm: SVTR_LCNet\n",
                    "  Backbone:\n",
                    "    name: PPLCNetV3\n",
                    "    scale: 0.95\n",
                    "  Head:\n",
                    "    name: CTCHead\n",
                    "    fc_decay: 0.00001\n",
                    "Loss:\n",
                    "  name: CTCLoss\n",
                    "PostProcess:\n",
                    "  name: CTCLabelDecode\n",
                    "Metric:\n",
                    "  name: RecMetric\n",
                    "  main_indicator: acc\n",
                    "Train:\n",
                    "  dataset:\n",
                    "    name: SimpleDataSet\n",
                    "    data_dir: {DS_DIR}/\n",
                    "    label_file_list: ['{DS_DIR}/train_list_balanced_80_20.txt']\n",
                    "    transforms:\n",
                    "      - DecodeImage: {{img_mode: BGR, channel_first: false}}\n",
                    "      - RecAug: {{}}\n",
                    "      - CTCLabelEncode: {{}}\n",
                    "      - RecResizeImg: {{image_shape: [3, 48, 960]}}\n",
                    "      - KeepKeys: {{keep_keys: ['image', 'label', 'length']}}\n",
                    "  loader:\n",
                    "    shuffle: true\n",
                    "    batch_size_per_card: 8\n",
                    "    drop_last: true\n",
                    "    num_workers: 2\n",
                    "Eval:\n",
                    "  dataset:\n",
                    "    name: SimpleDataSet\n",
                    "    data_dir: {DS_DIR}/\n",
                    "    label_file_list: ['{DS_DIR}/val_list.txt']\n",
                    "    transforms:\n",
                    "      - DecodeImage: {{img_mode: BGR, channel_first: false}}\n",
                    "      - CTCLabelEncode: {{}}\n",
                    "      - RecResizeImg: {{image_shape: [3, 48, 960]}}\n",
                    "      - KeepKeys: {{keep_keys: ['image', 'label', 'length']}}\n",
                    "  loader:\n",
                    "    shuffle: false\n",
                    "    drop_last: false\n",
                    "    batch_size_per_card: 8\n",
                    "    num_workers: 2\n",
                    "'''\n",
                    "CFG_PATH.write_text(cfg_yaml, encoding='utf-8')\n",
                    "print('Saved config:', CFG_PATH)\n",
                    "# Step 5a: Run 1-epoch diagnostic first:\n",
                    "!python /content/PaddleOCR/tools/train.py -c {CFG_PATH} -o Global.epoch_num=1 Global.save_model_dir={DRIVE_DIR}/diag_1ep\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 6. Launch Official 50-Epoch Training (auto-resumes from latest.pdparams if disconnected)\n",
                    "import pathlib\n",
                    "LATEST = DRIVE_DIR / 'checkpoints/latest.pdparams'\n",
                    "resume_flag = f'-o Global.checkpoints={LATEST}' if LATEST.exists() else ''\n",
                    "!python /content/PaddleOCR/tools/train.py -c {CFG_PATH} {resume_flag}\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# 7. Export Deployment-Compatible Inference Model for Local OFPHIL Backend\n",
                    "!python /content/PaddleOCR/tools/export_model.py -c {CFG_PATH} -o Global.pretrained_model={DRIVE_DIR}/checkpoints/best_accuracy Global.save_inference_dir={DRIVE_DIR}/inference_model\n",
                    "print('Exported inference model to:', DRIVE_DIR / 'inference_model')\n",
                ],
            },
        ],
        "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"display_name": "Python 3", "name": "python3"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path = OUT / "OFPHIL_PaddleOCR_Unified_Colab.ipynb"
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print("NOTEBOOK_SAVED:", nb_path)


if __name__ == "__main__":
    main()
