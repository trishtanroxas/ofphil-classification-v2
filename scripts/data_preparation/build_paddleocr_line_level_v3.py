"""Build versioned line-level PaddleOCR v3 dataset (CPU-only, zero training, zero test leakage).

- Audits train (7,428) and val (1,553) crops in data/processed/pipeline_1_paddleocr_unified_v1.
- Preserves locked test split (test_list.txt) completely untouched (no test-set optimization).
- Detects multi-line crops via OpenCV horizontal projection valleys + aspect ratio + newline GT.
- Handles printed and handwritten modalities separately (gentle Otsu/adaptive projection, no destructive binarization).
- Separates multi-line crops into individual single-line crops with parent-child provenance.
- Aligns ground truth ONLY when unambiguous (exact newline match); NEVER uses OCR predictions as GT.
- Flags all ambiguous multi-line transcriptions in human_review_multiline_queue.csv.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "data/processed/pipeline_1_paddleocr_unified_v1"
OUT_DIR = ROOT / "data/processed/pipeline_1_paddleocr_line_v3"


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


def detect_modality(rel_path: str) -> str:
    low = rel_path.lower()
    if "handwritten" in low or "/hw_" in low or "\\hw_" in low or "_hw_" in low:
        return "handwritten"
    return "printed"


def source_doc_id(rel_path: str) -> str:
    stem = Path(rel_path).stem.lower()
    m = re.match(r"^([a-z]+_[a-z]_\d+)", stem)
    return m.group(1) if m else stem.split("_b")[0]


def detect_line_bands(img_bgr: np.ndarray, is_handwritten: bool) -> list[tuple[int, int]]:
    """Detect horizontal text line bands (y1, y2) using CPU-only OpenCV projection."""
    h, w = img_bgr.shape[:2]
    if h < 24 or w < 24:
        return [(0, h)]

    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    # Gentle adaptive threshold for ink mask (preserves thin handwritten strokes)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    block = 15 if is_handwritten else 11
    c_val = 6 if is_handwritten else 8
    ink = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block, c_val)

    # Horizontal projection profile
    proj = ink.sum(axis=1) / 255.0
    max_p = float(proj.max()) if proj.size else 0.0
    if max_p <= 0:
        return [(0, h)]

    thresh = max(1.5, max_p * (0.04 if is_handwritten else 0.06))
    active = proj >= thresh

    bands = []
    in_band = False
    start = 0
    for y, flag in enumerate(active):
        if flag and not in_band:
            start = y
            in_band = True
        elif not flag and in_band:
            if y - start >= 8:
                bands.append((start, y))
            in_band = False
    if in_band and h - start >= 8:
        bands.append((start, h))

    # Merge tiny vertical gaps (< 4 px)
    merged = []
    for y1, y2 in bands:
        if merged and y1 - merged[-1][1] < 4:
            merged[-1] = (merged[-1][0], y2)
        else:
            merged.append((y1, y2))

    # Filter out tiny noise bands (< 10 px tall)
    valid = [(max(0, y1 - 2), min(h, y2 + 2)) for y1, y2 in merged if (y2 - y1) >= 10]
    return valid if valid else [(0, h)]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for sp in ["train", "val"]:
        (OUT_DIR / "crops" / sp).mkdir(parents=True, exist_ok=True)

    # Preserve locked test list untouched
    test_rows = parse_list(SRC_DIR / "test_list.txt")
    (OUT_DIR / "test_locked_unchanged.txt").write_text(
        "\n".join(f"{r}\t{t}" for r, t in test_rows) + "\n", encoding="utf-8"
    )

    stats = {
        "before_counts": {},
        "after_counts": {},
        "modality_before": {"train": Counter(), "val": Counter()},
        "modality_after": {"train": Counter(), "val": Counter()},
        "multiline_detected": {"train": 0, "val": 0},
        "multiline_auto_aligned_exact_newline": {"train": 0, "val": 0},
        "multiline_flagged_for_human_review": {"train": 0, "val": 0},
        "excessive_bg_or_clipped_flagged": {"train": 0, "val": 0},
    }

    parent_child_rows = []
    review_rows = []

    for sp in ["train", "val"]:
        rows = parse_list(SRC_DIR / f"{sp}_list.txt")
        stats["before_counts"][sp] = len(rows)
        out_lines = []

        for idx, (rel, gt) in enumerate(rows):
            mod = detect_modality(rel)
            stats["modality_before"][sp][mod] += 1
            doc_id = source_doc_id(rel)
            img_p = (SRC_DIR / rel) if (SRC_DIR / rel).exists() else (ROOT / rel)
            if not img_p.exists():
                continue

            img = cv2.imread(str(img_p))
            if img is None:
                continue
            h, w = img.shape[:2]
            aspect = h / float(max(w, 1))
            bands = detect_line_bands(img, is_handwritten=(mod == "handwritten"))
            has_newline = "\\n" in gt or "\n" in gt
            is_multiline = (len(bands) >= 2 and (h >= 56 or aspect >= 0.42)) or has_newline

            # Flag excessive background or clipped/tiny crops
            if h < 14 or w < 14 or (len(bands) == 1 and (bands[0][1] - bands[0][0]) / max(h, 1) < 0.35):
                stats["excessive_bg_or_clipped_flagged"][sp] += 1

            if not is_multiline:
                out_lines.append(f"{rel}\t{gt}")
                stats["modality_after"][sp][mod] += 1
                parent_child_rows.append({
                    "split": sp,
                    "source_document_id": doc_id,
                    "modality": mod,
                    "parent_crop": rel,
                    "child_crop": rel,
                    "line_index": 0,
                    "total_lines": 1,
                    "line_y1": 0,
                    "line_y2": h,
                    "status": "SINGLE_LINE_ORIGINAL",
                })
                continue

            stats["multiline_detected"][sp] += 1
            gt_lines = [s.strip() for s in re.split(r"\\n|\n", gt) if s.strip()]

            # Save individual line sub-crops
            stem = Path(rel).stem
            child_paths = []
            for li, (y1, y2) in enumerate(bands):
                sub = img[y1:y2, :]
                child_rel = f"crops/{sp}/{stem}_line{li+1}.png"
                cv2.imwrite(str(OUT_DIR / child_rel), sub)
                child_paths.append((child_rel, y1, y2))

            if len(gt_lines) == len(bands) and len(gt_lines) >= 2:
                # Unambiguous 1-to-1 line alignment from explicit newline GT
                stats["multiline_auto_aligned_exact_newline"][sp] += 1
                for li, ((child_rel, y1, y2), line_txt) in enumerate(zip(child_paths, gt_lines)):
                    out_lines.append(f"{child_rel}\t{line_txt}")
                    stats["modality_after"][sp][mod] += 1
                    parent_child_rows.append({
                        "split": sp,
                        "source_document_id": doc_id,
                        "modality": mod,
                        "parent_crop": rel,
                        "child_crop": child_rel,
                        "line_index": li,
                        "total_lines": len(bands),
                        "line_y1": y1,
                        "line_y2": y2,
                        "status": "MULTILINE_SPLIT_ALIGNED",
                    })
            else:
                # Ambiguous GT alignment: NEVER fabricate labels from OCR; keep original in review queue
                stats["multiline_flagged_for_human_review"][sp] += 1
                for li, (child_rel, y1, y2) in enumerate(child_paths):
                    parent_child_rows.append({
                        "split": sp,
                        "source_document_id": doc_id,
                        "modality": mod,
                        "parent_crop": rel,
                        "child_crop": child_rel,
                        "line_index": li,
                        "total_lines": len(bands),
                        "line_y1": y1,
                        "line_y2": y2,
                        "status": "MULTILINE_SPLIT_NEEDS_GT_REVIEW",
                    })
                review_rows.append({
                    "split": sp,
                    "source_document_id": doc_id,
                    "modality": mod,
                    "parent_crop": rel,
                    "detected_lines": len(bands),
                    "child_crops": "; ".join(c[0] for c in child_paths),
                    "original_gt_text": gt,
                    "reason": "multiline_ambiguous_gt_alignment",
                })

        stats["after_counts"][sp] = len(out_lines)
        (OUT_DIR / f"{sp}_line_v3.txt").write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    pd.DataFrame(parent_child_rows).to_csv(OUT_DIR / "parent_child_line_manifest.csv", index=False)
    pd.DataFrame(review_rows).to_csv(OUT_DIR / "human_review_multiline_queue.csv", index=False)

    summary = {
        "dataset_dir": str(OUT_DIR.relative_to(ROOT)),
        "before_counts": stats["before_counts"],
        "after_counts_clean_single_line": stats["after_counts"],
        "locked_test_count_unchanged": len(test_rows),
        "modality_before": {k: dict(v) for k, v in stats["modality_before"].items()},
        "modality_after": {k: dict(v) for k, v in stats["modality_after"].items()},
        "multiline_detected": stats["multiline_detected"],
        "multiline_auto_aligned_exact_newline": stats["multiline_auto_aligned_exact_newline"],
        "multiline_flagged_for_human_review": stats["multiline_flagged_for_human_review"],
        "excessive_bg_or_clipped_flagged": stats["excessive_bg_or_clipped_flagged"],
        "human_review_queue_rows": len(review_rows),
        "parent_child_manifest_rows": len(parent_child_rows),
    }
    (OUT_DIR / "line_v3_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
