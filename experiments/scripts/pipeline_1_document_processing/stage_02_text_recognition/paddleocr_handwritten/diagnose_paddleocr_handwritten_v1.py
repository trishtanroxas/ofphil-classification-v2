"""
Pipeline 1 Stage 2 — Pre-Training Diagnostics for PaddleOCR Handwritten Recognition V1.
Supports --cpu-only (safe while Printed V3 is using GPU) and full GPU mode (after Printed V3 finishes).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import warnings
from pathlib import Path

os.environ["GLOG_minloglevel"] = "3"
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_v1"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_handwritten_v1"
PRETRAINED_PATH = ROOT / "experiments/checkpoints/pipeline_1/paddleocr_printed/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
DICT_PATH = ROOT / "tools/PaddleOCR/ppocr/utils/dict/ppocrv5_en_dict.txt"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu-only", action="store_true", help="Run CPU-safe checks only (zero GPU usage).")
    args = ap.parse_args()

    df_man = pd.read_csv(DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    leak = json.loads((REPORT_DIR / "leakage_audit_report.json").read_text(encoding="utf-8"))
    dict_lines = [line.rstrip("\r\n") for line in DICT_PATH.read_text(encoding="utf-8").splitlines()]

    diag = {
        "mode": "CPU_ONLY" if args.cpu_only else "FULL_GPU",
        "pretrained_weights_exist": PRETRAINED_PATH.exists(),
        "dictionary_classes": len(dict_lines) + 2,
        "ctc_blank_index": 0,
        "dataset_splits": df_man["split"].value_counts().to_dict(),
        "leakage_status": leak["status"],
        "all_crops_exist": all((DATA_DIR / p).exists() for p in df_man["crop_rel_path"]),
    }

    if not args.cpu_only:
        import paddle
        import paddle.nn as nn
        sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
        import train_eval_paddleocr_printed_v2 as v2

        paddle.device.set_device("gpu:0")
        paddle.seed(42); np.random.seed(42); random.seed(42)
        chars, c2i = v2.load_char_dict(DICT_PATH)
        model = v2.build_ppocrv5_en_model(len(chars))
        state = paddle.load(str(PRETRAINED_PATH))
        m_state = model.state_dict()
        matched = {k: v for k, v in state.items() if k in m_state and list(v.shape) == list(m_state[k].shape)}
        model.set_state_dict(matched)

        for p in model.backbone.parameters():
            p.stop_gradient = True
        model.train()
        model.backbone.eval()
        for m in model.backbone.sublayers():
            if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D, nn.SyncBatchNorm)):
                m.eval()

        bn_layers = [m for m in model.backbone.sublayers() if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D))]
        bn0_before = bn_layers[0]._mean.numpy().copy()

        df_tiny = df_man[df_man["split"] == "train"].head(8).reset_index(drop=True)
        rng = random.Random(42)
        imgs = np.stack([v2.preprocess_crop(DATA_DIR / p, 640, False, rng) for p in df_tiny["crop_rel_path"]], axis=0)
        enc = [v2.encode_label(v2.norm_raw(t), c2i, 70) for t in df_tiny["text"]]
        ml = max(len(e) for e in enc)
        lbl_a = np.zeros((len(df_tiny), ml), dtype=np.int32)
        for k_i, e in enumerate(enc):
            lbl_a[k_i, : len(e)] = e

        x_t = paddle.to_tensor(imgs, dtype="float32")
        y_t = paddle.to_tensor(lbl_a, dtype="int32")
        yl_t = paddle.to_tensor([len(e) for e in enc], dtype="int64")
        ctc = nn.CTCLoss(blank=0, reduction="mean")
        opt = paddle.optimizer.AdamW(learning_rate=3e-4, parameters=[p for p in model.parameters() if not p.stop_gradient])

        losses = []
        for _ in range(15):
            logits = v2.forward_ctc(model, x_t)
            loss = ctc(paddle.transpose(logits, [1, 0, 2]), y_t, paddle.full([len(df_tiny)], logits.shape[1], dtype="int64"), yl_t)
            loss.backward(); opt.step(); opt.clear_grad()
            losses.append(round(float(loss.item()), 4))

        bn_drift = float(np.linalg.norm(bn_layers[0]._mean.numpy() - bn0_before))
        peak_vram = paddle.device.cuda.max_memory_allocated() / (1024 ** 2)
        diag.update({
            "matched_tensors": f"{len(matched)}/{len(m_state)}",
            "bn_drift_locked": round(bn_drift, 6),
            "small_batch_loss_start": losses[0],
            "small_batch_loss_end": losses[-1],
            "small_batch_overfit_pass": losses[-1] < losses[0] * 0.5,
            "peak_vram_mb": round(peak_vram, 1),
        })

    (REPORT_DIR / "handwritten_v1_diagnostic_report.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")
    print(json.dumps(diag, indent=2))


if __name__ == "__main__":
    main()
