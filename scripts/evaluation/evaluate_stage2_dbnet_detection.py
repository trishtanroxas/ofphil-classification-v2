"""
Standalone DBNet Text Detection Evaluation Script (PP-OCRv5_mobile_det).

Supports evaluating baseline_960, optimized_960_faint_hw, and optimized_1280_highres_faint_hw
from configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml on human-annotated full-document
manifests (30 val for selection; 30 independent test for final reporting only).

Reports: Precision, Recall, Hmean, Handwritten Recall, Mean Matched Polygon IoU, and Latency.
Never uses detector-generated boxes as ground truth.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CFG = ROOT / "configs/stage2_dbnet_ppocrv5_mobile_det_optimized.yaml"


def polygon_iou(poly_a: list, poly_b: list, shape: tuple[int, int]) -> float:
    pa = np.asarray(poly_a, dtype=np.int32).reshape(-1, 2)
    pb = np.asarray(poly_b, dtype=np.int32).reshape(-1, 2)
    x_min = max(0, int(min(pa[:, 0].min(), pb[:, 0].min())))
    y_min = max(0, int(min(pa[:, 1].min(), pb[:, 1].min())))
    x_max = min(shape[1], int(max(pa[:, 0].max(), pb[:, 0].max())) + 1)
    y_max = min(shape[0], int(max(pa[:, 1].max(), pb[:, 1].max())) + 1)
    if x_max <= x_min or y_max <= y_min:
        return 0.0
    ma = np.zeros((y_max - y_min, x_max - x_min), dtype=np.uint8)
    mb = np.zeros_like(ma)
    cv2.fillPoly(ma, [pa - np.array([x_min, y_min])], 1)
    cv2.fillPoly(mb, [pb - np.array([x_min, y_min])], 1)
    inter = int(np.logical_and(ma, mb).sum())
    union = int(np.logical_or(ma, mb).sum())
    return float(inter / union) if union > 0 else 0.0


def apply_conditional_clahe(img_bgr: np.ndarray, clahe_cfg: dict) -> np.ndarray:
    if not clahe_cfg.get("enabled", False):
        return img_bgr
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    if float(np.std(l_ch)) < float(clahe_cfg.get("trigger_l_std_below", 42.0)):
        clahe = cv2.createCLAHE(
            clipLimit=float(clahe_cfg.get("clip_limit", 1.8)),
            tileGridSize=tuple(clahe_cfg.get("tile_grid_size", [8, 8])),
        )
        l_ch = clahe.apply(l_ch)
        return cv2.cvtColor(cv2.merge((l_ch, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    return img_bgr


def eval_profile(gt_docs: list[dict], profile_name: str, pcfg: dict, iou_thresh: float) -> dict:
    from paddleocr import PaddleOCR

    det = PaddleOCR(
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        text_det_limit_side_len=int(pcfg["text_det_limit_side_len"]),
        text_det_limit_type=str(pcfg.get("text_det_limit_type", "max")),
        text_det_thresh=float(pcfg["text_det_thresh"]),
        text_det_box_thresh=float(pcfg["text_det_box_thresh"]),
        text_det_unclip_ratio=float(pcfg["text_det_unclip_ratio"]),
        enable_mkldnn=False,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    tp = fp = fn = hw_total = hw_tp = 0
    matched_ious, latencies_ms = [], []
    annotated_docs = 0

    for doc in gt_docs:
        regions = doc.get("regions") or []
        if not regions:
            continue
        annotated_docs += 1
        img_path = ROOT / doc["image_path"]
        img = cv2.imread(str(img_path))
        img_proc = apply_conditional_clahe(img, pcfg.get("conditional_clahe", {}))
        t0 = time.perf_counter()
        res = det.predict(img_proc)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        pred_polys = []
        if res and (isinstance(res[0], dict) or hasattr(res[0], "get")):
            pred_polys = [p.tolist() if hasattr(p, "tolist") else p for p in (res[0].get("dt_polys") or [])]

        matched_gt = set()
        for pp in pred_polys:
            best_iou, best_j = 0.0, -1
            for j, reg in enumerate(regions):
                if j in matched_gt:
                    continue
                iou = polygon_iou(pp, reg["polygon"], img.shape[:2])
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_iou >= iou_thresh and best_j >= 0:
                tp += 1
                matched_gt.add(best_j)
                matched_ious.append(best_iou)
            else:
                fp += 1

        for j, reg in enumerate(regions):
            is_hw = str(reg.get("script_type", "")).lower() == "handwritten"
            if is_hw:
                hw_total += 1
                if j in matched_gt:
                    hw_tp += 1
            if j not in matched_gt:
                fn += 1

    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    hmean = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    hw_rec = hw_tp / max(1, hw_total) if hw_total > 0 else None

    return {
        "profile": profile_name,
        "annotated_docs_evaluated": annotated_docs,
        "iou_threshold": iou_thresh,
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "hmean": round(hmean, 4),
        "handwritten_recall": round(hw_rec, 4) if hw_rec is not None else None,
        "mean_matched_polygon_iou": round(float(np.mean(matched_ious)) if matched_ious else 0.0, 4),
        "mean_latency_ms": round(float(np.mean(latencies_ms)) if latencies_ms else 0.0, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="DBNet (PP-OCRv5_mobile_det) Profile Evaluation")
    parser.add_argument("--config", type=Path, default=DEFAULT_CFG)
    parser.add_argument("--gt-json", type=Path, required=True)
    parser.add_argument("--profile", type=str, default="all_val",
                        choices=["all_val", "baseline_960", "optimized_960_faint_hw", "optimized_1280_highres_faint_hw"])
    parser.add_argument("--iou-thresh", type=float, default=0.50)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    gt_docs = json.loads(args.gt_json.read_text(encoding="utf-8"))
    profiles = list(cfg["profiles"].keys()) if args.profile == "all_val" else [args.profile]

    results = {p: eval_profile(gt_docs, p, cfg["profiles"][p], args.iou_thresh) for p in profiles}
    print(json.dumps(results, indent=2))
    if args.out_json:
        args.out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
