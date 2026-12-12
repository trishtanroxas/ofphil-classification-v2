"""
Prepare Source-Document-Separated DBNet Evaluation Manifests:
  - 30 Validation full-page documents (from institutional val split)
  - 30 Independent Test full-page documents (from institutional test split)

Zero source-document overlap, zero detector-bootstrapped boxes (human annotation only).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VAL_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v6_institutional/images/val"
TEST_DIR = ROOT / "data/processed/yolo11s_seg_stage3_v6_institutional/images/test"
OUT_VAL = ROOT / "data/processed/stage2_dbnet_val_30_gt_template.json"
OUT_TEST = ROOT / "data/processed/stage2_dbnet_test_30_gt_template.json"


def build_slots(img_dir: Path, limit: int, split_name: str) -> list[dict]:
    imgs = sorted(img_dir.glob("*.jpg"))[:limit] if img_dir.exists() else []
    return [
        {
            "doc_id": p.stem,
            "split": split_name,
            "image_path": p.relative_to(ROOT).as_posix(),
            "annotator_status": "PENDING_HUMAN_ANNOTATION",
            "regions": [
                # Human annotator adds dicts:
                # {"polygon": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], "script_type": "printed"|"handwritten", "transcription": "..."}
            ],
        }
        for p in imgs
    ]


def main() -> None:
    val_slots = build_slots(VAL_DIR, 30, "val")
    test_slots = build_slots(TEST_DIR, 30, "test")
    val_ids = {s["doc_id"] for s in val_slots}
    test_ids = {s["doc_id"] for s in test_slots}
    assert len(val_ids & test_ids) == 0, "Source-document overlap detected between val and test!"

    OUT_VAL.write_text(json.dumps(val_slots, indent=2), encoding="utf-8")
    OUT_TEST.write_text(json.dumps(test_slots, indent=2), encoding="utf-8")
    print(f"VAL_30: {len(val_slots)} -> {OUT_VAL.relative_to(ROOT).as_posix()}")
    print(f"TEST_30: {len(test_slots)} -> {OUT_TEST.relative_to(ROOT).as_posix()}")
    print(f"CROSS_SPLIT_OVERLAP: {len(val_ids & test_ids)}")


if __name__ == "__main__":
    main()
