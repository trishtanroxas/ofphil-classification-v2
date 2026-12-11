"""Evaluate YOLO11s-Seg V4 (MobileSAM Expanded) on locked Stage 3 test set.

- Evaluates BOX detection against original ground-truth bounding boxes
  (data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml).
- Evaluates MASK segmentation against SAM-derived test reference masks
  (data/processed/yolo11s_seg_stage3_v4_sam_expanded/dataset.yaml) and explicitly
  marks mask metrics as PROVISIONAL until human-verified reference masks exist.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ultralytics import YOLO


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate YOLO11s-Seg V4 on locked test set.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v4_sam_expanded/weights/best.pt"),
    )
    parser.add_argument(
        "--gt-box-data",
        type=Path,
        default=Path("data/processed/pipeline1_final_v2/stage3_yolo11s_v1/dataset.yaml"),
    )
    parser.add_argument(
        "--seg-data",
        type=Path,
        default=Path("data/processed/yolo11s_seg_stage3_v4_sam_expanded/dataset.yaml"),
    )
    parser.add_argument(
        "--output-report",
        type=Path,
        default=Path("reports/pipeline_1/stage_03_element_localization/yolo11s_seg_v4_test_evaluation.json"),
    )
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--batch", type=int, default=2)
    args = parser.parse_args()

    model = YOLO(str(args.weights))

    # 1. Box detection against original ground-truth bounding boxes
    box_res = model.val(
        data=str(args.gt_box_data),
        split="test",
        imgsz=args.imgsz,
        batch=args.batch,
        workers=0,
        device=0,
        verbose=True,
    )

    # 2. Provisional mask evaluation against SAM-derived test masks
    seg_res = model.val(
        data=str(args.seg_data),
        split="test",
        imgsz=args.imgsz,
        batch=args.batch,
        workers=0,
        device=0,
        verbose=True,
    )

    report = {
        "weights": str(args.weights),
        "box_evaluation_original_gt": {
            "dataset": str(args.gt_box_data),
            "split": "test",
            "box_mAP50": round(float(box_res.box.map50), 4),
            "box_mAP50_95": round(float(box_res.box.map), 4),
            "box_precision": round(float(box_res.box.mp), 4),
            "box_recall": round(float(box_res.box.mr), 4),
        },
        "mask_evaluation_provisional": {
            "status": "PROVISIONAL (SAM-derived reference masks; human-verified reference masks required)",
            "dataset": str(args.seg_data),
            "split": "test",
            "mask_mAP50": round(float(seg_res.seg.map50), 4),
            "mask_mAP50_95": round(float(seg_res.seg.map), 4),
            "mask_precision": round(float(seg_res.seg.mp), 4),
            "mask_recall": round(float(seg_res.seg.mr), 4),
        },
    }

    args.output_report.parent.mkdir(parents=True, exist_ok=True)
    args.output_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved evaluation report: {args.output_report}")


if __name__ == "__main__":
    main()
