"""CPU-Only Final Model Selection & Locked Test Evaluation for PaddleOCR Handwritten (Stage 2B).

Evaluates all valid handwritten checkpoints under identical CPU conditions (max_text_length=80,
batch_size=1, drop_last=False) on all 98 validation samples, selects the best strictly by
validation Exact Match, and evaluates on the locked 83-sample handwritten test set.
Zero training, zero checkpoint overwriting, zero dataset modification.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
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

CANDIDATE_SPECS = [
    ("official_pretrained", ROOT / "models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained.pdparams"),
    ("handoff_v7_baseline", ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model.pdparams"),
    ("v4_ofphil_fp32_best", ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_ofphil_only_fp32/best_accuracy.pdparams"),
    ("v4_run3_best", ROOT / "models/pipeline_1/stage_02_ocr/staging_v4_handwritten_optimized_run3/best_accuracy.pdparams"),
]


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


def eval_ckpt(cfg_base: dict, ckpt_path: Path, label_file: Path, tag: str) -> dict:
    cfg = yaml.safe_load(yaml.safe_dump(cfg_base))
    cfg["Global"]["use_gpu"] = False
    cfg["Global"]["max_text_length"] = 80
    cfg["Eval"]["dataset"]["data_dir"] = str(ROOT)
    cfg["Eval"]["dataset"]["label_file_list"] = [str(label_file)]
    cfg["Eval"]["loader"]["batch_size_per_card"] = 1
    cfg["Eval"]["loader"]["drop_last"] = False
    cfg["Eval"]["loader"]["num_workers"] = 0

    sd = paddle.load(str(ckpt_path))
    nrtr_dim = int(sd["head.gtc_head.tgt_word_prj.weight"].shape[-1])
    cfg["Architecture"]["Head"]["out_channels_list"] = {
        "CTCLabelDecode": 438,
        "SARLabelDecode": 440,
        "NRTRLabelDecode": nrtr_dim - 1,
    }
    pp = build_post_process(cfg["PostProcess"], cfg["Global"])
    model = build_model(cfg["Architecture"])
    sd_f32 = {k: (v.astype("float32") if hasattr(v, "astype") else v) for k, v in sd.items()}
    model.set_state_dict(sd_f32)
    model.eval()
    ldr = build_dataloader(cfg, "Eval", paddle.set_device("cpu"), get_logger())

    preds, gts = [], []
    with paddle.no_grad():
        for b in ldr():
            out = model(b[0])
            r = pp(out, b[1].numpy())
            for (pt, _), (gt, _) in zip(r[0], r[1]):
                preds.append(pt); gts.append(gt)
    m = compute_metrics(preds, gts)
    print(f"[{tag}] {ckpt_path.parent.name}/{ckpt_path.name}: n={m['n']} | raw_em={m['raw_exact_match']:.4f} | raw_char_acc={m['raw_char_acc']:.4f} | raw_ned={m['raw_ned']:.4f}", flush=True)
    return m


def main() -> None:
    paddle.set_device("cpu")
    cfg_base = yaml.safe_load(CFG_PATH.read_text(encoding="utf-8"))

    inventory = []
    valid_candidates = []
    for name, p in CANDIDATE_SPECS:
        if p.exists():
            mt = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            inventory.append({"name": name, "path": p.relative_to(ROOT).as_posix(), "size_mb": round(p.stat().st_size / 1e6, 2), "last_modified": mt})
            valid_candidates.append((name, p))

    # 1. Evaluate all valid candidates on all 98 validation samples
    val_res = {}
    for name, p in valid_candidates:
        val_res[name] = eval_ckpt(cfg_base, p, VAL_LIST, "VAL_98")

    # 2. Select best strictly by validation Exact Match (tie-break raw_char_acc)
    selected_name = max(val_res.keys(), key=lambda k: (val_res[k]["raw_exact_match"], val_res[k]["raw_char_acc"]))
    selected_path = dict(valid_candidates)[selected_name]
    print(f"SELECTED_BY_VAL_EXACT_MATCH: {selected_name} ({selected_path.relative_to(ROOT).as_posix()})", flush=True)

    # 3. Evaluate selected checkpoint (plus official_pretrained & handoff_v7_baseline) on locked 83-sample test set
    test_targets = []
    for k in ["official_pretrained", "handoff_v7_baseline", selected_name]:
        if k not in test_targets and k in dict(valid_candidates):
            test_targets.append(k)
    test_res = {}
    for k in test_targets:
        test_res[k] = eval_ckpt(cfg_base, dict(valid_candidates)[k], TEST_LIST, "LOCKED_TEST_83")

    summary = {
        "inventory": inventory,
        "selected_by_val_exact_match": selected_name,
        "selected_checkpoint_path": selected_path.relative_to(ROOT).as_posix(),
        "validation_98": val_res,
        "locked_test_83": test_res,
    }
    (OUT_DIR / "paddleocr_handwritten_final_selection.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("FINAL_SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
