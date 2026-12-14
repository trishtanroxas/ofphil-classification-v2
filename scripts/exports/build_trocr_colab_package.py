"""Build self-contained Google Colab T4 package: TROCR_HANDWRITTEN_COLAB.zip."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIP_OUT = ROOT / "TROCR_HANDWRITTEN_COLAB.zip"

LISTS = {
    "train.txt": ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt",
    "supp.txt": ROOT / "data/processed/paddleocr_supplementary/handwritten_supp_dict_verified.txt",
    "val.txt": ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt",
    "test.txt": ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt",
}


def main():
    orig_script = (ROOT / "scripts/training/train_trocr_handwritten_ofphil.py").read_text(encoding="utf-8")
    colab_script = (
        orig_script.replace(
            "ROOT = Path(__file__).resolve().parents[2]",
            "ROOT = Path(__file__).resolve().parent",
        )
        .replace(
            'TRAIN_OFPHIL = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_ofphil_only_clean.txt"',
            'TRAIN_OFPHIL = ROOT / "train.txt"',
        )
        .replace(
            'TRAIN_SUPP = ROOT / "data/processed/paddleocr_supplementary/handwritten_supp_dict_verified.txt"',
            'TRAIN_SUPP = ROOT / "supp.txt"',
        )
        .replace(
            'VAL_98 = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"',
            'VAL_98 = ROOT / "val.txt"',
        )
        .replace(
            'TEST_83 = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"',
            'TEST_83 = ROOT / "test.txt"',
        )
        .replace(
            'DEFAULT_OUT = ROOT / "models/pipeline_1/stage_02_ocr/experimental_trocr_handwritten"',
            'DEFAULT_OUT = ROOT / "trocr_output"',
        )
    )

    nb = {
        "nbformat": 4,
        "nbformat_minor": 0,
        "metadata": {
            "colab": {"name": "TROCR_Handwritten_Colab_T4.ipynb"},
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "accelerator": "GPU",
        },
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# OFPHIL TrOCR-base-handwritten Fine-Tuning (Google Colab T4)\n",
                    "1. Runtime -> Change runtime type -> **T4 GPU**\n",
                    "2. Upload `TROCR_HANDWRITTEN_COLAB.zip` to `/content/`\n",
                    "3. Run all cells (~5–8 minutes on T4).\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "!nvidia-smi\n",
                    "!pip -q install transformers accelerate pillow pandas matplotlib\n",
                    "!unzip -q -o /content/TROCR_HANDWRITTEN_COLAB.zip -d /content/trocr_work\n",
                    "%cd /content/trocr_work\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "!python train_trocr_handwritten_colab.py --epochs 20 --batch-size 8 --grad-accum 2 --lr 3e-5 --patience 5 --seed 42 --output-dir /content/trocr_work/trocr_output\n"
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "!zip -r -q /content/TROCR_COLAB_RESULTS.zip /content/trocr_work/trocr_output\n",
                    "from google.colab import files\n",
                    'files.download("/content/TROCR_COLAB_RESULTS.zip")\n',
                ],
            },
        ],
    }

    added_imgs = set()
    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("train_trocr_handwritten_colab.py", colab_script)
        zf.writestr("TROCR_Handwritten_Colab_T4.ipynb", json.dumps(nb, indent=2))
        for out_name, src_list in LISTS.items():
            new_lines = []
            for line in src_list.read_text(encoding="utf-8").splitlines():
                if "\t" not in line:
                    continue
                rel, txt = line.split("\t", 1)
                img_path = ROOT / rel.strip().replace("\\", "/")
                if img_path.exists():
                    arc_img = f"images/{out_name[:-4]}/{img_path.name}"
                    if arc_img not in added_imgs:
                        zf.write(img_path, arcname=arc_img)
                        added_imgs.add(arc_img)
                    new_lines.append(f"{arc_img}\t{txt}")
            zf.writestr(out_name, "\n".join(new_lines) + "\n")

    print(f"Created {ZIP_OUT} ({ZIP_OUT.stat().st_size / 1024**2:.2f} MB) with {len(added_imgs)} images + script + notebook.")


if __name__ == "__main__":
    main()
