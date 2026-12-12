"""Strict-Compatibility PaddleOCR Training Subprocess (preserves YAML NRTRLabelDecode=440 -> [384, 441]).

Fixes upstream tools/PaddleOCR/tools/train.py lines 136-137 which unconditionally overwrote
out_channels_list['NRTRLabelDecode'] = char_num + 3 (causing 442 vs 441 mismatch).
Includes an in-process fail-fast 968/968 tensor gate before training begins.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

import tools.program as program
from ppocr.data import build_dataloader
from ppocr.losses import build_loss
from ppocr.metrics import build_metric
from ppocr.modeling.architectures import build_model
from ppocr.optimizer import build_optimizer
from ppocr.postprocess import build_post_process
from ppocr.utils.logging import get_logger
from ppocr.utils.save_load import load_model


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-c", "--config", required=True)
    ap.add_argument("--verify-only", action="store_true", help="CPU-only exact runtime init + 1-batch MultiLoss check (no training).")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.verify_only:
        cfg["Global"]["use_gpu"] = False
        cfg["Train"]["loader"]["num_workers"] = 0
        cfg["Train"]["loader"]["batch_size_per_card"] = 4

    device = paddle.set_device("cpu" if args.verify_only or not cfg["Global"].get("use_gpu", True) else "gpu:0")
    logger = get_logger()

    # Build model using the EXACT YAML out_channels_list (NEVER overwritten to char_num + 3)
    model = build_model(cfg["Architecture"])

    # In-subprocess FAIL-FAST 968/968 tensor compatibility gate
    pretrain_prefix = cfg["Global"].get("pretrained_model")
    if pretrain_prefix:
        ckpt_file = Path(str(pretrain_prefix) + ".pdparams")
        if not ckpt_file.exists():
            raise SystemExit(f"[FAIL-FAST ABORT] Missing pretrained checkpoint: {ckpt_file}")
        sd = paddle.load(str(ckpt_file))
        msd = model.state_dict()
        mismatched = [k for k in msd if k not in sd or list(msd[k].shape) != list(sd[k].shape)]
        if mismatched:
            raise SystemExit(f"[FAIL-FAST ABORT] {len(mismatched)} tensor shape mismatches: {mismatched[:5]}")
        print(f"[SUBPROCESS GATE OK] {len(msd)}/{len(msd)} tensors matched exactly (0 mismatches).", flush=True)

    train_dataloader = build_dataloader(cfg, "Train", device, logger)
    valid_dataloader = build_dataloader(cfg, "Eval", device, logger)
    # Dynamically lock eval_batch_step to exact len(train_dataloader) so validation runs once per completed epoch
    cfg["Global"]["eval_batch_step"] = [0, len(train_dataloader)]
    loss_class = build_loss(cfg["Loss"])
    post_process_class = build_post_process(cfg["PostProcess"], cfg["Global"])
    eval_class = build_metric(cfg["Metric"])

    if args.verify_only:
        model.set_state_dict(sd)
        # Verify actual tensor values loaded (not just shapes)
        max_diff = max(float((model.state_dict()[k].astype("float32") - sd[k].astype("float32")).abs().max()) for k in sd)
        assert max_diff == 0.0, f"Tensor value mismatch: max_diff={max_diff}"
        batch = next(iter(train_dataloader()))
        model.train()
        with paddle.no_grad():
            preds = model(batch[0], data=batch[1:])
            losses = loss_class(preds, batch)
        vals = {k: round(float(v.item()), 4) for k, v in losses.items()}
        assert all(math.isfinite(v) for v in vals.values()), f"Non-finite loss: {vals}"
        # Evaluate initialized model BEFORE any training updates on ALL 98 val crops
        model.eval()
        val_total = 0
        with paddle.no_grad():
            for vb in valid_dataloader():
                val_total += int(vb[0].shape[0])
                vout = model(vb[0])
                vres = post_process_class(vout, vb[1].numpy())
                eval_class(vres, vb)
        vmet = eval_class.get_metric()
        print(f"[SUBPROCESS VERIFY OK] max_tensor_diff={max_diff} | train_batches={len(train_dataloader)} | val_samples={val_total} | init_val_acc={vmet['acc']*100:.2f}% | init_val_ned={vmet['norm_edit_dis']*100:.2f}% | MultiLoss={vals}", flush=True)
        assert val_total == 98, f"Expected 98 val samples, got {val_total}"
        assert vmet["acc"] >= 0.15, f"Initialized model degraded below untruncated 98-crop baseline: {vmet['acc']}"
        return

    optimizer, lr_scheduler = build_optimizer(
        cfg["Optimizer"],
        epochs=cfg["Global"]["epoch_num"],
        step_each_epoch=len(train_dataloader),
        model=model,
    )[:2]
    pre_best_model_dict = load_model(cfg, model, optimizer, cfg["Architecture"]["model_type"])
    scaler = paddle.amp.GradScaler(init_loss_scaling=1024) if cfg["Global"].get("use_amp", False) else None
    program.train(
        cfg, train_dataloader, valid_dataloader, device, model, loss_class,
        optimizer, lr_scheduler, post_process_class, eval_class,
        pre_best_model_dict, logger, len(train_dataloader), None, scaler,
        "O1", [], [], "float16",
    )


if __name__ == "__main__":
    main()
