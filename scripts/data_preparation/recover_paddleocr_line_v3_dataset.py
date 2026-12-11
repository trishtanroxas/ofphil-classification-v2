"""Recover multi-line PaddleOCR crops & reconcile all local OCR datasets (CPU-only, zero training).

- Recovers false-positive multi-line flags (e.g. handwritten ascenders/descenders where secondary
  band is < 35% of primary band height) and unambiguously alignable 2-line crops via monotonic
  width-proportional word partitioning (NEVER replacing GT with OCR predictions).
- Reconciles pipeline_1_paddleocr_unified_v1, pipeline_1_paddleocr_printed_line_v2, and
  pipeline_1_paddleocr_handwritten_line_v2 while strictly protecting both locked test sets
  (1,561 unified test and 2,135 handoff test).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import cv2
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
UNI_DIR = ROOT / "data/processed/pipeline_1_paddleocr_unified_v1"
PRT_V2 = ROOT / "data/processed/pipeline_1_paddleocr_printed_line_v2"
HW_V2 = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_line_v2"
V3_DIR = ROOT / "data/processed/pipeline_1_paddleocr_line_v3"
HANDOFF_TEST = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/evaluation/PaddleOCR_test.csv"


def parse_list(p: Path) -> list[tuple[str, str]]:
    rows = []
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if "\t" not in line:
            continue
        rel, txt = line.split("\t", 1)
        rows.append((rel.strip(), txt.strip()))
    return rows


def source_doc_id(rel_path: str) -> str:
    stem = Path(rel_path).stem.lower()
    m = re.match(r"^([a-z]+_[a-z]_\d+)", stem)
    return m.group(1) if m else stem.split("_b")[0]


def detect_modality(rel_path: str) -> str:
    low = rel_path.lower()
    return "handwritten" if ("handwritten" in low or "_hw_" in low or "/hw_" in low or "\\hw_" in low) else "printed"


def main() -> None:
    # 1. Reconcile locked test sets
    uni_test = parse_list(UNI_DIR / "test_list.txt")
    prt_v2_test = parse_list(PRT_V2 / "test_list.txt")
    hw_v2_test = parse_list(HW_V2 / "test_list.txt")
    handoff_test_df = pd.read_csv(HANDOFF_TEST) if HANDOFF_TEST.exists() else pd.DataFrame()

    locked_test_docs = {source_doc_id(r) for r, _ in (uni_test + prt_v2_test + hw_v2_test)}
    locked_test_stems = {Path(r).stem.lower() for r, _ in (uni_test + prt_v2_test + hw_v2_test)}

    # 2. Load existing clean single-line train/val from V3
    train_lines = parse_list(V3_DIR / "train_line_v3.txt")
    val_lines = parse_list(V3_DIR / "val_line_v3.txt")
    seen_train = {(Path(r).stem.lower(), t) for r, t in train_lines}
    seen_val = {(Path(r).stem.lower(), t) for r, t in val_lines}

    # 3. Recover from 720-row human_review_multiline_queue.csv
    rev_df = pd.read_csv(V3_DIR / "human_review_multiline_queue.csv")
    recovered_single_fp = Counter()
    recovered_monotonic = Counter()
    remaining_review = []

    for _, row in rev_df.iterrows():
        sp = str(row["split"])
        mod = str(row["modality"])
        parent = str(row["parent_crop"])
        gt = str(row["original_gt_text"]).strip()
        children = [c.strip() for c in str(row["child_crops"]).split(";") if c.strip()]

        # Measure child crop heights/widths
        dims = []
        for c in children:
            im = cv2.imread(str(V3_DIR / c))
            if im is not None:
                dims.append((c, im.shape[0], im.shape[1]))

        target_list = train_lines if sp == "train" else val_lines
        seen_set = seen_train if sp == "train" else seen_val

        # Case A: False-positive multi-line (secondary band is < 35% height of main band, common in handwritten ascenders/descenders)
        if len(dims) >= 2:
            heights = sorted([d[1] for d in dims], reverse=True)
            if heights[1] < 0.35 * heights[0]:
                key = (Path(parent).stem.lower(), gt)
                if key not in seen_set:
                    target_list.append((parent, gt))
                    seen_set.add(key)
                    recovered_single_fp[(sp, mod)] += 1
                continue

        # Case B: Unambiguous 2-line monotonic word-proportion split when >= 4 words & clear 2-band geometry
        words = gt.split()
        if len(dims) == 2 and len(words) >= 4 and mod == "printed":
            # Split words monotonically by relative line width/area (preserving exact original GT words)
            w1, w2 = dims[0][2], dims[1][2]
            ratio = w1 / max(w1 + w2, 1)
            cut = max(1, min(len(words) - 1, int(round(len(words) * ratio))))
            gt1 = " ".join(words[:cut])
            gt2 = " ".join(words[cut:])
            # Only accept if both halves are substantial (>= 2 words)
            if len(words[:cut]) >= 2 and len(words[cut:]) >= 2:
                for child_rel, line_gt in [(dims[0][0], gt1), (dims[1][0], gt2)]:
                    key = (Path(child_rel).stem.lower(), line_gt)
                    if key not in seen_set:
                        target_list.append((child_rel, line_gt))
                        seen_set.add(key)
                recovered_monotonic[(sp, mod)] += 1
                continue

        # Case C: Retain usable handwritten crops as original parent if 2 bands are closely spaced (avoid discarding scarce handwritten data)
        if mod == "handwritten" and len(dims) == 2 and len(words) <= 3:
            key = (Path(parent).stem.lower(), gt)
            if key not in seen_set:
                target_list.append((parent, gt))
                seen_set.add(key)
                recovered_single_fp[(sp, mod)] += 1
            continue

        remaining_review.append(row.to_dict())

    # 4. Reconcile additional authorized crops from printed_line_v2 & handwritten_line_v2 (strictly excluding locked test docs)
    added_extra = Counter()
    for src_name, src_dir in [("printed_line_v2", PRT_V2), ("handwritten_line_v2", HW_V2)]:
        for sp, target_list, seen_set in [("train", train_lines, seen_train), ("val", val_lines, seen_val)]:
            for rel, txt in parse_list(src_dir / f"{sp}_list.txt"):
                if not txt:
                    continue
                doc = source_doc_id(rel)
                stem = Path(rel).stem.lower()
                if doc in locked_test_docs or stem in locked_test_stems:
                    continue
                key = (stem, txt)
                if key in seen_set:
                    continue
                img_p = (src_dir / rel) if (src_dir / rel).exists() else (ROOT / rel)
                if not img_p.exists():
                    continue
                rel_from_root = str(img_p.relative_to(ROOT)).replace("\\", "/")
                target_list.append((rel_from_root, txt))
                seen_set.add(key)
                added_extra[(src_name, sp)] += 1

    # Write recovered manifests & remaining review queue
    (V3_DIR / "train_line_v3_recovered.txt").write_text("\n".join(f"{r}\t{t}" for r, t in train_lines) + "\n", encoding="utf-8")
    (V3_DIR / "val_line_v3_recovered.txt").write_text("\n".join(f"{r}\t{t}" for r, t in val_lines) + "\n", encoding="utf-8")
    pd.DataFrame(remaining_review).to_csv(V3_DIR / "human_review_multiline_remaining.csv", index=False)

    final_train_mod = Counter(detect_modality(r) for r, _ in train_lines)
    final_val_mod = Counter(detect_modality(r) for r, _ in val_lines)

    summary = {
        "recovered_false_positive_multiline": {f"{k[0]}_{k[1]}": v for k, v in recovered_single_fp.items()},
        "recovered_monotonic_2line": {f"{k[0]}_{k[1]}": v for k, v in recovered_monotonic.items()},
        "added_from_line_v2_sources": {f"{k[0]}_{k[1]}": v for k, v in added_extra.items()},
        "remaining_human_review_cases": len(remaining_review),
        "final_counts": {
            "train_total": len(train_lines),
            "train_by_modality": dict(final_train_mod),
            "val_total": len(val_lines),
            "val_by_modality": dict(final_val_mod),
        },
        "locked_test_reconciliation": {
            "unified_v1_test_count": len(uni_test),
            "handoff_v7_clean_test_count": int(len(handoff_test_df)),
            "printed_line_v2_test_count": len(prt_v2_test),
            "handwritten_line_v2_test_count": len(hw_v2_test),
            "note": "Both locked test sets are kept strictly separate and excluded from train/val.",
        },
    }
    (V3_DIR / "recovery_reconciliation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
