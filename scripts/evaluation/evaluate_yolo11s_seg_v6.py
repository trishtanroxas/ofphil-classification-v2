"""Standardized Evaluation Script for YOLO11s-Seg V5/V6 (Box & Mask P/R/F1/mAP, Per-Class AP, Latency)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from ultralytics import YOLO


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", default="data/processed/yolo11s_seg_stage3_v6_institutional/dataset.yaml")
    ap.add_argument("--split", choices=["val", "test"], default="val")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    model = YOLO(args.weights)
    m = model.val(data=args.data, split=args.split, imgsz=args.imgsz, batch=args.batch, device=args.device, plots=True)
    names = m.names
    per_class = {}
    for i, name in names.items():
        bp, br = float(m.box.p[i]), float(m.box.r[i])
        mp, mr = float(m.seg.p[i]), float(m.seg.r[i])
        per_class[name] = {
            "box_p": round(bp, 4), "box_r": round(br, 4),
            "box_f1": round(2 * bp * br / max(1e-9, bp + br), 4),
            "box_ap50": round(float(m.box.ap50[i]), 4), "box_ap50_95": round(float(m.box.ap[i]), 4),
            "mask_p": round(mp, 4), "mask_r": round(mr, 4),
            "mask_f1": round(2 * mp * mr / max(1e-9, mp + mr), 4),
            "mask_ap50": round(float(m.seg.ap50[i]), 4), "mask_ap50_95": round(float(m.seg.ap[i]), 4),
        }
    out = {
        "weights": args.weights, "split": args.split, "imgsz": args.imgsz,
        "box_macro_p": round(float(m.box.mp), 4), "box_macro_r": round(float(m.box.mr), 4),
        "box_map50": round(float(m.box.map50), 4), "box_map50_95": round(float(m.box.map), 4),
        "mask_macro_p": round(float(m.seg.mp), 4), "mask_macro_r": round(float(m.seg.mr), 4),
        "mask_map50": round(float(m.seg.map50), 4), "mask_map50_95": round(float(m.seg.map), 4),
        "speed_ms": {k: round(float(v), 2) for k, v in m.speed.items()},
        "per_class": per_class,
        "save_dir": str(m.save_dir),
    }
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
