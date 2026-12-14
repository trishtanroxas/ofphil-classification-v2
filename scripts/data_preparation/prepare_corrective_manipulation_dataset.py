"""Prepare Matched-Pair Corrective Manipulation Dataset (Development Only + Locked 66 Test Pairs).

- Reuses ONLY authorized Authentic development documents (train + val) from revised_dataset_manifest.csv.
- Generates matched Unaltered (0) and Intentionally Manipulated (1) pairs at identical JPEG-92 quality.
- Keeps original documents and manipulated counterparts strictly in the same partition (0 leakage).
- Preserves the existing 66 matched test pairs (132 images) exclusively for evaluation.
- ZERO model training executed.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REV_MANIFEST = ROOT / "experiments/efficientnetv2s_revised_dataset/revised_dataset_manifest.csv"
LOCKED_TEST_CSV = ROOT / "experiments/efficientnetv2s_revised_dataset/matched_pair_stress_test/matched_pair_predictions.csv"
LOCKED_TEST_DIR = ROOT / "experiments/efficientnetv2s_revised_dataset/matched_pair_stress_test/matched_pairs"
OUT_DIR = ROOT / "experiments/efficientnetv2s_corrective_manipulation"
PAIR_DIR = OUT_DIR / "dev_pairs"


def apply_controlled_manipulation(img_bgr: np.ndarray, mode: str, rng: random.Random) -> Tuple[np.ndarray, str]:
    out = img_bgr.copy()
    h, w = out.shape[:2]
    pw = max(32, int(w * rng.uniform(0.12, 0.22)))
    ph = max(24, int(h * rng.uniform(0.08, 0.16)))
    x1 = rng.randint(int(w * 0.20), max(int(w * 0.20) + 1, int(w * 0.78) - pw))
    y1 = rng.randint(int(h * 0.20), max(int(h * 0.20) + 1, int(h * 0.78) - ph))

    if mode == "copy_move_splice":
        sx = rng.randint(int(w * 0.15), max(int(w * 0.15) + 1, int(w * 0.80) - pw))
        sy = rng.randint(int(h * 0.15), max(int(h * 0.15) + 1, int(h * 0.80) - ph))
        out[y1:y1 + ph, x1:x1 + pw] = img_bgr[sy:sy + ph, sx:sx + pw]
        return out, f"copy_move_splice({pw}x{ph})"
    elif mode == "localized_field_erasure":
        patch = out[y1:y1 + ph, x1:x1 + pw]
        bg = np.percentile(patch.reshape(-1, 3), 85, axis=0).astype(np.uint8)
        out[y1:y1 + ph, x1:x1 + pw] = bg
        return out, f"localized_field_erasure({pw}x{ph})"
    elif mode == "localized_blur_tamper":
        out[y1:y1 + ph, x1:x1 + pw] = cv2.GaussianBlur(out[y1:y1 + ph, x1:x1 + pw], (15, 15), 0)
        return out, f"localized_blur_tamper({pw}x{ph})"
    else:
        patch = out[y1:y1 + ph, x1:x1 + pw]
        bg = np.percentile(patch.reshape(-1, 3), 85, axis=0).astype(np.uint8)
        out[y1:y1 + ph, x1:x1 + pw] = bg
        txt = rng.choice(["2026-01-15", "PHP 1,250.00", "APPROVED", "CERTIFIED"])
        cv2.putText(out, txt, (x1 + 6, y1 + int(ph * 0.65)), cv2.FONT_HERSHEY_SIMPLEX,
                    max(0.5, ph / 48.0), (25, 25, 25), 2, cv2.LINE_AA)
        return out, f"localized_text_overlay({pw}x{ph})"


def main() -> None:
    rng = random.Random(42)
    PAIR_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(REV_MANIFEST)

    # Strictly Authentic development records only (train + val)
    dev_auth = df[(df["label"] == 0) & (df["split"].isin(["train", "val"]))].reset_index(drop=True)
    modes = ["copy_move_splice", "localized_field_erasure", "localized_blur_tamper", "localized_text_overlay"]

    rows: List[Dict[str, Any]] = []
    for i, r in dev_auth.iterrows():
        src = ROOT / r["proc_rel_path"]
        img = cv2.imread(str(src))
        if img is None:
            continue
        split = r["split"]
        gid = r["template_cluster_id"]

        u_path = PAIR_DIR / f"{r['sample_id']}_unaltered.jpg"
        cv2.imwrite(str(u_path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append({
            "sample_id": f"{r['sample_id']}_unaltered",
            "source_doc_id": r["sample_id"],
            "template_cluster_id": gid,
            "category": r["category"],
            "split": split,
            "label": 0,
            "manipulation_type": "none_unaltered",
            "img_rel_path": u_path.relative_to(ROOT).as_posix(),
        })

        mode = modes[i % len(modes)]
        m_img, detail = apply_controlled_manipulation(img, mode, rng)
        m_path = PAIR_DIR / f"{r['sample_id']}_manipulated.jpg"
        cv2.imwrite(str(m_path), m_img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows.append({
            "sample_id": f"{r['sample_id']}_manipulated",
            "source_doc_id": r["sample_id"],
            "template_cluster_id": gid,
            "category": r["category"],
            "split": split,
            "label": 1,
            "manipulation_type": detail,
            "img_rel_path": m_path.relative_to(ROOT).as_posix(),
        })

    # Append the preserved 66 locked matched test pairs (132 images, untouched)
    lt_df = pd.read_csv(LOCKED_TEST_CSV)
    for _, r in lt_df.iterrows():
        p = LOCKED_TEST_DIR / f"{r['sample_id']}.jpg"
        src_id = r["sample_id"].replace("_unaltered", "").replace("_manipulated", "")
        rows.append({
            "sample_id": r["sample_id"],
            "source_doc_id": src_id,
            "template_cluster_id": f"LOCKED_{r['pair_id']}",
            "category": r["category"],
            "split": "test",
            "label": int(r["y_true"]),
            "manipulation_type": r["manipulation_type"],
            "img_rel_path": p.relative_to(ROOT).as_posix(),
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_DIR / "corrective_manifest.csv", index=False)

    tr_s = set(out_df[out_df["split"] == "train"]["source_doc_id"])
    va_s = set(out_df[out_df["split"] == "val"]["source_doc_id"])
    te_s = set(out_df[out_df["split"] == "test"]["source_doc_id"])
    overlap = len(tr_s & va_s) + len(tr_s & te_s) + len(va_s & te_s)

    summary = {
        "train_images": int((out_df["split"] == "train").sum()),
        "val_images": int((out_df["split"] == "val").sum()),
        "locked_test_images": int((out_df["split"] == "test").sum()),
        "cross_split_source_doc_overlap": overlap,
        "recommended_init": "IMAGENET1K_V1 (avoids synthetic-domain shortcut bias from authentic-vs-synthetic checkpoint)",
    }
    (OUT_DIR / "PREPARATION_SUMMARY.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("PREPARED:", json.dumps(summary))


if __name__ == "__main__":
    main()
