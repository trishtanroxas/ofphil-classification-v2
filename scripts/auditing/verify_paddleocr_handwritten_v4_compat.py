"""Fail-fast checkpoint compatibility gate, DataLoader bottleneck benchmark, and 98-crop CPU baseline eval
for PaddleOCR Handwritten V4 (CPU-only, zero training, zero optimizer updates).
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

from ppocr.data import build_dataloader
from ppocr.modeling.architectures import build_model
from ppocr.postprocess import build_post_process
from ppocr.utils.logging import get_logger
from ppocr.utils.save_load import load_model

CFG_PATH = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_final/config.yml"
HANDOFF_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model"
EP1_CKPT = ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_final/latest"
TRAIN_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_train_expanded_v4.txt"
VAL_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"


def edit_dist(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1]


def word_ed(a: str, b: str) -> tuple[int, int]:
    wa, wb = a.split(), b.split()
    if not wb:
        return len(wa), 0
    prev = list(range(len(wb) + 1))
    for i, ca in enumerate(wa, 1):
        curr = [i] + [0] * len(wb)
        for j, cb in enumerate(wb, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1], len(wb)


def norm_t(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def metrics_from_pairs(preds: list[str], gts: list[str]) -> dict:
    n = len(gts)
    rce = rcl = rwe = rwl = rem = nce = ncl = nwe = nwl = nem = 0
    rned = nned = 0.0
    for p, g in zip(preds, gts):
        e = edit_dist(p, g); rce += e; rcl += len(g)
        we, wl = word_ed(p, g); rwe += we; rwl += wl
        rem += int(p == g); rned += 1.0 - e / max(1, len(p), len(g))
        np_, ng = norm_t(p), norm_t(g)
        ne = edit_dist(np_, ng); nce += ne; ncl += len(ng)
        nwe_, nwl_ = word_ed(np_, ng); nwe += nwe_; nwl += nwl_
        nem += int(np_ == ng); nned += 1.0 - ne / max(1, len(np_), len(ng))
    rcer = rce / max(1, rcl); ncer = nce / max(1, ncl)
    return {
        "n": n,
        "raw_char_acc": round(1 - rcer, 4), "raw_cer": round(rcer, 4), "raw_wer": round(rwe / max(1, rwl), 4),
        "raw_exact_match": round(rem / max(1, n), 4), "raw_norm_edit_sim": round(rned / max(1, n), 4),
        "norm_char_acc": round(1 - ncer, 4), "norm_cer": round(ncer, 4), "norm_wer": round(nwe / max(1, nwl), 4),
        "norm_exact_match": round(nem / max(1, n), 4), "norm_edit_sim": round(nned / max(1, n), 4),
    }


def main() -> None:
    paddle.set_device("cpu")
    cfg = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))
    cfg["Global"]["use_gpu"] = False
    logger = get_logger()

    # 1. Inspect exact 442 vs 441 mismatch
    pp = build_post_process(cfg["PostProcess"], cfg["Global"])
    char_num = len(getattr(pp, "character"))
    sd = paddle.load(str(HANDOFF_CKPT) + ".pdparams")
    ckpt_ctc = int(sd["head.ctc_head.fc.weight"].shape[-1])
    ckpt_nrtr = int(sd["head.gtc_head.tgt_word_prj.weight"].shape[-1])
    print(f"CHAR_NUM={char_num} | CKPT_CTC={ckpt_ctc} | CKPT_NRTR={ckpt_nrtr} | NRTR_OFFSET={ckpt_nrtr - char_num}")

    # MultiHead/NRTR adds +1 internally to NRTRLabelDecode out_channels -> pass ckpt_nrtr - 1 (440) to match 441 exactly
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": ckpt_ctc,
        "SARLabelDecode": ckpt_ctc + 2,
        "NRTRLabelDecode": ckpt_nrtr - 1,
    }
    model = build_model(cfg["Architecture"])
    msd = model.state_dict()
    mismatched = [k for k in msd if k not in sd or list(msd[k].shape) != list(sd[k].shape)]
    print(f"TOTAL_MODEL_TENSORS={len(msd)} | MISMATCHED_TENSORS={len(mismatched)} ({mismatched[:5]})")
    assert len(mismatched) == 0, f"FAIL-FAST: {len(mismatched)} mismatched tensors!"
    model.set_state_dict(sd)
    model.eval()

    # CPU-only forward pass check (zero optimizer updates)
    dummy = paddle.zeros([2, 3, 48, 640], dtype="float32")
    with paddle.no_grad():
        out = model(dummy)
    print("CPU_FORWARD_OK:", {k: list(v.shape) for k, v in out.items()} if isinstance(out, dict) else list(out.shape))

    # 2. Image size audit on handwritten_train_expanded_v4.txt (sample 400 images: 200 institutional + 200 IAM)
    lines = [l.split("\t", 1) for l in TRAIN_LIST.read_text(encoding="utf-8").splitlines() if "\t" in l]
    inst_lines = [x for x in lines if "iam" not in x[0].lower()][:200]
    iam_lines = [x for x in lines if "iam" in x[0].lower()][:200]
    for tag, subset in [("institutional_200", inst_lines), ("iam_200", iam_lines)]:
        ws, hs, kbs = [], [], []
        for rel, _ in subset:
            p = ROOT / rel
            if p.exists():
                kbs.append(p.stat().st_size / 1024.0)
                im = cv2.imread(str(p))
                if im is not None:
                    hs.append(im.shape[0]); ws.append(im.shape[1])
        print(f"IMG_STATS {tag}: median_w={int(np.median(ws))}, max_w={max(ws)}, median_h={int(np.median(hs))}, max_h={max(hs)}, median_kb={np.median(kbs):.1f}, max_kb={max(kbs):.1f}")

    # 3. DataLoader throughput benchmark (10 batches on CPU): num_workers=0 vs 2, with & without RecAug/RecConAug
    for nw in [0, 2]:
        for drop_aug in [False, True]:
            c_test = yaml.safe_load(yaml.safe_dump(cfg))
            c_test["Train"]["dataset"]["data_dir"] = str(ROOT)
            c_test["Train"]["dataset"]["label_file_list"] = [str(TRAIN_LIST)]
            c_test["Train"]["loader"]["num_workers"] = nw
            c_test["Train"]["loader"]["use_shared_memory"] = False
            c_test["Train"]["loader"]["batch_size_per_card"] = 8
            if drop_aug:
                c_test["Train"]["dataset"]["transforms"] = [
                    t for t in c_test["Train"]["dataset"]["transforms"]
                    if not (isinstance(t, dict) and ("RecConAug" in t or "RecAug" in t))
                ]
            ldr = build_dataloader(c_test, "Train", paddle.set_device("cpu"), logger)
            t0 = time.perf_counter()
            nb = 0
            for b in ldr():
                nb += 1
                if nb >= 10:
                    break
            dt = time.perf_counter() - t0
            print(f"LOADER_BENCH nw={nw} drop_aug={drop_aug}: 10 batches (80 imgs) in {dt:.2f}s ({dt/10:.3f} s/batch, {80/dt:.1f} samples/s)")

    # 4. Evaluate Handoff Baseline vs Epoch 1 on all 98 institutional validation crops (CPU)
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(VAL_LIST)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 16
    cfg["Eval"]["loader"]["drop_last"] = False
    cfg["Eval"]["loader"]["num_workers"] = 0
    val_ldr = build_dataloader(cfg, "Eval", paddle.set_device("cpu"), logger)

    eval_summary = {}
    for label, ckpt_p in [("handoff_v7_baseline", HANDOFF_CKPT), ("v4_ep01_run", EP1_CKPT)]:
        if not Path(str(ckpt_p) + ".pdparams").exists():
            continue
        sd_e = paddle.load(str(ckpt_p) + ".pdparams")
        model.set_state_dict(sd_e)
        model.eval()
        preds, gts = [], []
        with paddle.no_grad():
            for batch in val_ldr():
                out = model(batch[0])
                res = pp(out, batch[1].numpy())
                for (pt, _), (gt, _) in zip(res[0], res[1]):
                    preds.append(pt); gts.append(gt)
        eval_summary[label] = metrics_from_pairs(preds, gts)
    print("VAL_98_EVAL:", json.dumps(eval_summary, indent=2))


if __name__ == "__main__":
    main()
