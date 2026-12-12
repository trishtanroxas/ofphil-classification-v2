"""CPU-Only Final Selection & Locked Test Evaluation for PaddleOCR Handwritten Specialist.

Zero training, zero checkpoint overwriting, identical preprocessing/decoding/metrics across all candidates.
Evaluates on all 98 institutional validation crops and locked 83 handwritten test crops.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import paddle
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))

from ppocr.data import build_dataloader
from ppocr.modeling.architectures import build_model
from ppocr.postprocess import build_post_process
from ppocr.utils.logging import get_logger

CFG_PATH = ROOT / "configs/paddleocr_handwritten_v4_optimized.yaml"
VAL_LIST = ROOT / "data/processed/paddleocr_supplementary/handwritten_val_ofphil_98_verified.txt"
TEST_LIST = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded/handwritten_test_locked.txt"
OUT_DIR = ROOT / "reports/pipeline_1/stage_02_text_recognition/paddleocr_handwritten_final"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CANDIDATES = {
    "official_pretrained": ROOT / "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained",
    "handoff_v7_baseline": ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model",
    "fp32_ofphil_only_best": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_ofphil_only_fp32/best_accuracy",
    "run3_best": ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_optimized_run3/best_accuracy",
}


def edit_dist(a: str, b: str) -> int:
    if a == b: return 0
    if not a: return len(b)
    if not b: return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1]


def word_ed(a: str, b: str) -> tuple[int, int]:
    wa, wb = a.split(), b.split()
    if not wb: return len(wa), 0
    prev = list(range(len(wb) + 1))
    for i, ca in enumerate(wa, 1):
        curr = [i] + [0] * len(wb)
        for j, cb in enumerate(wb, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = curr
    return prev[-1], len(wb)


def norm_t(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def compute_metrics(preds: list[str], gts: list[str]) -> dict:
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
        "raw_exact_match": round(rem / max(1, n), 4), "raw_ned": round(rned / max(1, n), 4),
        "norm_char_acc": round(1 - ncer, 4), "norm_cer": round(ncer, 4), "norm_wer": round(nwe / max(1, nwl), 4),
        "norm_exact_match": round(nem / max(1, n), 4), "norm_ned": round(nned / max(1, n), 4),
    }


def eval_one(cfg_base: dict, ckpt_prefix: Path, list_path: Path, pp, logger) -> dict:
    cfg = yaml.safe_load(yaml.safe_dump(cfg_base))
    cfg["Global"]["use_gpu"] = False
    cfg["Global"]["max_text_length"] = 80
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(list_path)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1
    cfg["Eval"]["loader"]["drop_last"] = False
    cfg["Eval"]["loader"]["num_workers"] = 0

    sd = paddle.load(str(ckpt_prefix) + ".pdparams")
    sd = {k: (v.astype("float32") if hasattr(v, "astype") else v) for k, v in sd.items()}
    ckpt_nrtr = int(sd["head.gtc_head.tgt_word_prj.weight"].shape[-1])
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": 438, "SARLabelDecode": 440, "NRTRLabelDecode": ckpt_nrtr - 1,
    }
    model = build_model(cfg["Architecture"])
    model.set_state_dict(sd)
    model.eval()
    ldr = build_dataloader(cfg, "Eval", paddle.set_device("cpu"), logger)
    preds, gts = [], []
    with paddle.no_grad():
        for b in ldr():
            out = model(b[0])
            r = pp(out, b[1].numpy())
            for (pt, _), (gt, _) in zip(r[0], r[1]):
                preds.append(pt); gts.append(gt)
    return compute_metrics(preds, gts)


def main() -> None:
    paddle.set_device("cpu")
    cfg_base = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))
    cfg_base["Global"]["use_gpu"] = False
    cfg_base["Global"]["max_text_length"] = 80
    pp = build_post_process(cfg_base["PostProcess"], cfg_base["Global"])
    logger = get_logger()

    avail = {k: v for k, v in CANDIDATES.items() if Path(str(v) + ".pdparams").exists()}
    print("AVAILABLE_CANDIDATES:", {k: Path(str(v) + ".pdparams").stat().st_mtime for k, v in avail.items()})

    val_res = {}
    for name, ckpt in avail.items():
        val_res[name] = eval_one(cfg_base, ckpt, VAL_LIST, pp, logger)
        print(f"[VAL-98] {name}: n={val_res[name]['n']} | raw_em={val_res[name]['raw_exact_match']:.4f} | raw_cer={val_res[name]['raw_cer']:.4f} | norm_ned={val_res[name]['norm_ned']:.4f}")

    # Select best strictly by validation exact match (tie-break lowest raw_cer)
    selected = max(val_res.keys(), key=lambda k: (val_res[k]["raw_exact_match"], -val_res[k]["raw_cer"]))
    print("SELECTED_BY_VAL:", selected)

    # Evaluate selected checkpoint (and official_pretrained + handoff_v7_baseline for fair comparison) on locked 83 test set
    test_keys = list(dict.fromkeys(["official_pretrained", "handoff_v7_baseline", selected]))
    test_res = {}
    for name in test_keys:
        if name in avail:
            test_res[name] = eval_one(cfg_base, avail[name], TEST_LIST, pp, logger)
            print(f"[TEST-83] {name}: n={test_res[name]['n']} | raw_em={test_res[name]['raw_exact_match']:.4f} | raw_cer={test_res[name]['raw_cer']:.4f} | norm_ned={test_res[name]['norm_ned']:.4f}")

    summary = {
        "selected_by_val_exact_match": selected,
        "selected_checkpoint_path": str(avail[selected].relative_to(ROOT).as_posix()) + ".pdparams",
        "validation_98": val_res,
        "locked_test_83": test_res,
    }
    (OUT_DIR / "paddleocr_handwritten_final_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("FINAL_SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
