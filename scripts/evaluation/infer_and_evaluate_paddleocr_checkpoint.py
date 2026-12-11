"""Fresh checkpoint-to-prediction inference, image-only routing & multi-line reconstruction evaluator.

- Evaluates newly trained exported specialist PIR models (staging_line_v3_printed_export and
  staging_line_v3_handwritten_export) via PaddleOCR 3.x TextRecognition.
- Implements inference-time printed/handwritten routing using image-only visual heuristics
  (stroke-width variance + edge-angle entropy; NEVER uses ground-truth modality labels).
- Reconstructs multi-line fields via parent_child_line_manifest.csv before computing
  field-level Raw/Normalized CER, WER, Character Accuracy, and Exact Match.
- Note: The 2,135-sample handoff test set cannot be freshly re-evaluated without its original
  crop images (omitted from paddleocr_v7_clean_handoff.zip).
"""

from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import pandas as pd


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFC", str(s or "")).lower().strip()
    return re.sub(r"\s+", " ", s)


def edit_dist(a, b) -> int:
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * m
        for j, cb in enumerate(b, 1):
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (0 if ca == cb else 1))
        prev = curr
    return prev[m]


def route_modality_from_image(img_bgr: np.ndarray) -> str:
    """Image-only printed vs handwritten router (zero ground-truth modality usage)."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy)
    mask = mag > np.percentile(mag, 85)
    if mask.sum() < 20:
        return "printed"
    angles = np.arctan2(gy[mask], gx[mask])
    hist, _ = np.histogram(angles, bins=16, range=(-np.pi, np.pi), density=True)
    hist = hist[hist > 0]
    entropy = float(-np.sum(hist * np.log2(hist + 1e-9)))
    # Printed text has strong horizontal/vertical stroke peaks (lower angular entropy);
    # cursive/handwritten text has more dispersed stroke angles (higher entropy).
    return "handwritten" if entropy > 3.65 else "printed"


def score_pairs(pairs: list[tuple[str, str]]) -> dict:
    rc_e = rc_n = rw_e = rw_n = nc_e = nc_n = nw_e = nw_n = rem = nem = 0
    for gt, pr in pairs:
        r_gt = re.sub(r"\s+", " ", str(gt or "").strip())
        r_pr = re.sub(r"\s+", " ", str(pr or "").strip())
        rc_e += edit_dist(r_gt, r_pr)
        rc_n += max(len(r_gt), 1)
        rw_e += edit_dist(r_gt.split(), r_pr.split())
        rw_n += max(len(r_gt.split()), 1)
        if r_gt == r_pr:
            rem += 1
        n_gt, n_pr = normalize_text(r_gt), normalize_text(r_pr)
        nc_e += edit_dist(n_gt, n_pr)
        nc_n += max(len(n_gt), 1)
        nw_e += edit_dist(n_gt.split(), n_pr.split())
        nw_n += max(len(n_gt.split()), 1)
        if n_gt == n_pr:
            nem += 1
    n = max(len(pairs), 1)
    r_cer, n_cer = rc_e / max(rc_n, 1), nc_e / max(nc_n, 1)
    return {
        "n": len(pairs),
        "raw_cer": round(r_cer, 4),
        "norm_cer": round(n_cer, 4),
        "raw_char_accuracy": round(1.0 - r_cer, 4),
        "norm_char_accuracy": round(1.0 - n_cer, 4),
        "raw_wer": round(rw_e / max(rw_n, 1), 4),
        "norm_wer": round(nw_e / max(nw_n, 1), 4),
        "raw_exact_match": round(rem / n, 4),
        "norm_exact_match": round(nem / n, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fresh specialist PaddleOCR inference, routing & multi-line evaluation.")
    parser.add_argument("--printed-model-dir", type=Path, default=Path("models/pipeline_1/stage_02_ocr/staging_line_v3_printed_export"))
    parser.add_argument("--handwritten-model-dir", type=Path, default=Path("models/pipeline_1/stage_02_ocr/staging_line_v3_handwritten_export"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root-dir", type=Path, default=Path("data/processed/pipeline_1_paddleocr_line_v3"))
    parser.add_argument("--parent-child-manifest", type=Path, default=Path("data/processed/pipeline_1_paddleocr_line_v3/parent_child_line_manifest.csv"))
    parser.add_argument("--device", type=str, default="cpu", choices=["cpu", "gpu:0"])
    parser.add_argument("--output-dir", type=Path, default=Path("reports/pipeline_1/stage_02_text_recognition/fresh_specialist_eval"))
    args = parser.parse_args()

    from paddleocr import TextRecognition

    prt_reader = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", model_dir=str(args.printed_model_dir), input_shape=[3, 48, 640], device=args.device)
    hw_reader = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", model_dir=str(args.handwritten_model_dir), input_shape=[3, 48, 640], device=args.device)

    # Optional parent-child map for reconstructing multi-line fields
    child_to_parent = {}
    if args.parent_child_manifest.exists():
        pc_df = pd.read_csv(args.parent_child_manifest)
        for _, r in pc_df.iterrows():
            child_to_parent[str(r["child_crop"])] = (str(r["parent_crop"]), int(r["line_index"]))

    rows = [tuple(l.split("\t", 1)) for l in args.manifest.read_text(encoding="utf-8", errors="replace").splitlines() if "\t" in l]
    preds = []
    t0 = time.time()
    for rel, gt in rows:
        rel, gt = rel.strip(), gt.strip()
        img_p = (args.root_dir / rel) if (args.root_dir / rel).exists() else Path(rel)
        img = cv2.imread(str(img_p))
        pred_txt, conf, routed = "", 0.0, "printed"
        if img is not None:
            routed = route_modality_from_image(img)
            reader = hw_reader if routed == "handwritten" else prt_reader
            res = reader.predict(img)
            if res and isinstance(res, list):
                first = res[0]
                pred_txt = str(first.get("rec_text", "")) if isinstance(first, dict) else str(getattr(first, "rec_text", ""))
                conf = float(first.get("rec_score", 0.0)) if isinstance(first, dict) else float(getattr(first, "rec_score", 0.0))
        parent_id, line_idx = child_to_parent.get(rel, (rel, 0))
        preds.append({"rel_path": rel, "parent_crop": parent_id, "line_index": line_idx, "routed_modality": routed, "ground_truth": gt, "prediction": pred_txt, "confidence": round(conf, 4)})
    elapsed = time.time() - t0

    # Reconstruct multi-line fields in reading order before scoring
    grouped = defaultdict(list)
    for p in preds:
        grouped[p["parent_crop"]].append(p)
    field_pairs = []
    for parent_id, items in grouped.items():
        items_sorted = sorted(items, key=lambda x: x["line_index"])
        gt_full = " ".join(x["ground_truth"] for x in items_sorted).strip()
        pr_full = " ".join(x["prediction"] for x in items_sorted).strip()
        field_pairs.append((gt_full, pr_full))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(preds).to_csv(args.output_dir / "fresh_predictions.csv", index=False)
    report = {
        "printed_model_dir": str(args.printed_model_dir),
        "handwritten_model_dir": str(args.handwritten_model_dir),
        "routing_mode": "image_only_heuristic (zero ground-truth modality labels used)",
        "line_level_metrics": score_pairs([(p["ground_truth"], p["prediction"]) for p in preds]),
        "reconstructed_field_metrics": score_pairs(field_pairs),
        "avg_latency_ms": round(1000.0 * elapsed / max(len(preds), 1), 2),
        "handoff_test_provenance_note": (
            "The 2,135-sample handoff test set (paddleocr_v7_clean_handoff.zip) omits raw crop images "
            "and cannot be freshly re-evaluated without its original crop images."
        ),
    }
    (args.output_dir / "fresh_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
