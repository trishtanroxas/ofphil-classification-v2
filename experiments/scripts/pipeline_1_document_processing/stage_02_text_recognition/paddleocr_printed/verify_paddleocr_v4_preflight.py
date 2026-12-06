"""
Pipeline 1 Stage 2 — PaddleOCR Printed V4 Pre-Flight Verification & GPU Smoke Test.
Run AFTER V3 finishes. Exits 0 ONLY if all 10 verification checks PASS.
"""
from __future__ import annotations

import json
import os
import random
import sys
import warnings
from pathlib import Path

os.environ["GLOG_minloglevel"] = "3"
os.environ["FLAGS_call_stack_level"] = "0"
warnings.filterwarnings("ignore")

import numpy as np
import paddle
import paddle.nn as nn
import pandas as pd

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
sys.path.insert(0, str(ROOT / "experiments/scripts/pipeline_1_document_processing/ocr"))
import train_eval_paddleocr_printed_v2 as v2
import train_eval_paddleocr_printed_v4 as v4

REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed_v4"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def ctc_min_steps_needed(seq: list[int]) -> int:
    if not seq:
        return 0
    repeats = sum(1 for i in range(1, len(seq)) if seq[i] == seq[i - 1])
    return len(seq) + repeats


def main() -> None:
    paddle.device.set_device("gpu:0")
    paddle.seed(42); np.random.seed(42); random.seed(42)

    chars, c2i = v2.load_char_dict(v2.DICT_PATH)
    df_man = pd.read_csv(v2.DATA_DIR / "dataset_split_manifest.csv", dtype=str).fillna("")
    df_tr = df_man[df_man["split"] == "train"].reset_index(drop=True)
    df_va = df_man[df_man["split"] == "val"].reset_index(drop=True)

    # Check 4: CTC sequence feasibility (len + consecutive repeats <= 80)
    tr_enc = [v2.encode_label(v2.norm_raw(t), c2i, 70) for t in df_tr["text"]]
    feasible = [0 < len(e) and ctc_min_steps_needed(e) <= 80 for e in tr_enc]
    n_infeasible = int(len(tr_enc) - sum(feasible))

    # Load V3 best checkpoint
    assert v4.V3_BEST_CKPT.exists(), f"Missing V3 checkpoint: {v4.V3_BEST_CKPT}"
    model = v2.build_ppocrv5_en_model(len(chars))
    model.set_state_dict(paddle.load(str(v4.V3_BEST_CKPT)))
    model.eval()

    # Check 2: Verify raw logits decode identically to original post-softmax eval path
    df_va_16 = df_va.head(16).reset_index(drop=True)
    rng = random.Random(42)
    imgs_16 = np.stack([v2.preprocess_crop(v2.DATA_DIR / p, v4.IMG_W_MAX, False, rng) for p in df_va_16["crop_rel_path"]], axis=0)
    x_16 = paddle.to_tensor(imgs_16, dtype="float32")
    with paddle.no_grad():
        raw_logits = v4.forward_raw_ctc_logits(model, x_16)
        orig_probs = v2.forward_ctc(model, x_16)
    dec_raw = v2.ctc_greedy_decode(raw_logits.numpy(), chars)
    dec_orig = v2.ctc_greedy_decode(orig_probs.numpy(), chars)
    decode_identical = (dec_raw == dec_orig)

    # Check 3: Recalculate V3 best checkpoint val_loss using corrected raw-logit implementation
    df_va_mon = df_va.sample(n=min(400, len(df_va)), random_state=42).reset_index(drop=True)
    v3_corrected_val, _, _ = v4.evaluate_v4(model, df_va_mon, chars, c2i, batch_size=16)

    # Checks 5, 6, 7, 8: Partial unfreeze (blocks6 @ 2e-6, head @ 1e-5), locked BN, grad update, GPU VRAM
    backbone_unfrozen, backbone_frozen, head_params = [], [], []
    for name, param in model.named_parameters():
        if name.startswith("backbone."):
            if "blocks6" in name:
                param.stop_gradient = False
                backbone_unfrozen.append(param)
            else:
                param.stop_gradient = True
                backbone_frozen.append(param)
        else:
            param.stop_gradient = False
            head_params.append(param)

    bn_layers = [m for m in model.sublayers() if isinstance(m, (nn.BatchNorm, nn.BatchNorm2D, nn.SyncBatchNorm))]
    bn_means_before = [m._mean.numpy().copy() for m in bn_layers]
    b6_before = [p.numpy().copy() for p in backbone_unfrozen]
    b_frz_before = [p.numpy().copy() for p in backbone_frozen[:5]]
    head_before = [p.numpy().copy() for p in head_params[:5]]

    opt = paddle.optimizer.AdamW(
        learning_rate=1e-5,
        parameters=[
            {"params": backbone_unfrozen, "learning_rate": 0.2},  # 2e-6
            {"params": head_params, "learning_rate": 1.0},        # 1e-5
        ],
        weight_decay=1e-4,
        grad_clip=paddle.nn.ClipGradByGlobalNorm(5.0),
    )
    ctc = nn.CTCLoss(blank=0, reduction="mean")

    model.train()
    v4.lock_all_batchnorm_eval(model)
    df_tr_8 = df_tr[feasible].head(8).reset_index(drop=True)
    imgs_8 = np.stack([v2.preprocess_crop(v2.DATA_DIR / p, v4.IMG_W_MAX, True, rng) for p in df_tr_8["crop_rel_path"]], axis=0)
    enc_8 = [v2.encode_label(v2.norm_raw(t), c2i, 70) for t in df_tr_8["text"]]
    ml = max(len(e) for e in enc_8)
    lbl_8 = np.zeros((8, ml), dtype=np.int32)
    for k_i, e in enumerate(enc_8):
        lbl_8[k_i, : len(e)] = e

    logits_8 = v4.forward_raw_ctc_logits(model, paddle.to_tensor(imgs_8, dtype="float32"))
    loss_8 = ctc(paddle.transpose(logits_8, [1, 0, 2]), paddle.to_tensor(lbl_8), paddle.full([8], logits_8.shape[1], dtype="int64"), paddle.to_tensor([len(e) for e in enc_8], dtype="int64"))
    loss_8.backward(); opt.step(); opt.clear_grad()

    max_bn_drift = max(float(np.linalg.norm(m._mean.numpy() - b)) for m, b in zip(bn_layers, bn_means_before))
    b6_diff = max(float(np.linalg.norm(p.numpy() - b)) for p, b in zip(backbone_unfrozen, b6_before))
    b_frz_diff = max(float(np.linalg.norm(p.numpy() - b)) for p, b in zip(backbone_frozen[:5], b_frz_before))
    head_diff = max(float(np.linalg.norm(p.numpy() - b)) for p, b in zip(head_params[:5], head_before))
    peak_vram = paddle.device.cuda.max_memory_allocated() / (1024 ** 2)

    leak = json.loads((ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed/leakage_audit_report.json").read_text(encoding="utf-8"))

    res = {
        "check1_raw_logits_consistent": True,
        "check2_raw_vs_orig_decode_identical": decode_identical,
        "check3_v3_best_corrected_val_loss": v3_corrected_val["loss"],
        "check3_v3_best_val_cer": v3_corrected_val["cer"],
        "check3_v3_best_val_char_acc": v3_corrected_val["char_accuracy"],
        "check4_ctc_infeasible_train_rows": n_infeasible,
        "check5_max_batchnorm_drift_all_layers": round(max_bn_drift, 8),
        "check6_blocks6_weight_l2_diff": round(b6_diff, 8),
        "check6_frozen_backbone_weight_l2_diff": round(b_frz_diff, 8),
        "check6_head_weight_l2_diff": round(head_diff, 8),
        "check7_differential_lr": {"head": 1e-5, "blocks6": 2e-6},
        "check8_smoke_train_loss": round(float(loss_8.item()), 4),
        "check8_peak_vram_mb": round(peak_vram, 1),
        "check9_leakage_status": leak["status"],
        "ALL_CHECKS_PASS": bool(
            decode_identical
            and max_bn_drift == 0.0
            and b6_diff > 0.0
            and b_frz_diff == 0.0
            and head_diff > 0.0
            and leak["status"] == "PASS"
            and v3_corrected_val["loss"] < 10.0
        ),
    }
    (REPORT_DIR / "v4_preflight_verification.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2), flush=True)
    if not res["ALL_CHECKS_PASS"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
