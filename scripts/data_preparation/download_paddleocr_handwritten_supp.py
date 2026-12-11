"""
OFPHIL Pipeline 1 Stage 2 — Public Handwritten OCR Supplementary Acquisition (Teklia/IAM-line).

Downloads up to 3,500 real handwritten English text-line crops from the public
`Teklia/IAM-line` HuggingFace Parquet mirror (train split ONLY — zero test leakage,
no registration bypass). Validates against printable ASCII/PaddleOCR dictionary,
excludes clipped/corrupt/excessively long lines (>80 chars), and preserves provenance.
"""
from __future__ import annotations

import io
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "data/processed/paddleocr_supplementary/handwritten_iam_3500"
IMG_DIR = OUT_DIR / "images"

# Public Parquet train shard of Teklia/IAM-line on HuggingFace
HF_PARQUET_URL = "https://huggingface.co/datasets/Teklia/IAM-line/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"
ALLOWED_RE = re.compile(r"^[A-Za-z0-9 .,;:!?'\"()\-\/+#%&@]+$")


def main(target_n: int = 3500) -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    pq_path = OUT_DIR / "iam_line_train_0000.parquet"
    if not pq_path.exists():
        print(f"Downloading public Teklia/IAM-line train parquet shard to {pq_path}...")
        urllib.request.urlretrieve(HF_PARQUET_URL, pq_path)

    df = pd.read_parquet(pq_path)
    accepted, rejected = 0, 0
    manifest_lines = []
    prov_rows = []
    seen_texts = set()

    for idx, row in df.iterrows():
        if accepted >= target_n:
            break
        text = str(row.get("text") or "").strip()
        if not text or len(text) < 3 or len(text) > 80 or not ALLOWED_RE.match(text):
            rejected += 1
            continue
        if text in seen_texts:
            rejected += 1
            continue

        img_field = row.get("image")
        img_bytes = img_field.get("bytes") if isinstance(img_field, dict) else None
        if not img_bytes:
            rejected += 1
            continue

        try:
            with Image.open(io.BytesIO(img_bytes)) as im:
                im = im.convert("RGB")
                w, h = im.size
                if w < 24 or h < 16:
                    rejected += 1
                    continue
                img_name = f"iam_hw_{accepted:05d}.jpg"
                dst = IMG_DIR / img_name
                im.save(dst, format="JPEG", quality=92)
        except Exception:
            rejected += 1
            continue

        seen_texts.add(text)
        rel = dst.relative_to(PROJECT_ROOT).as_posix()
        manifest_lines.append(f"{rel}\t{text}")
        prov_rows.append({
            "image_path": rel,
            "label": text,
            "source_idx": int(idx),
            "source_dataset": "Teklia/IAM-line (train split)",
            "license": "IAM Handwriting Database (Academic Research)",
        })
        accepted += 1

    (OUT_DIR / "handwritten_supp_manifest.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    pd.DataFrame(prov_rows).to_csv(OUT_DIR / "handwritten_supp_provenance.csv", index=False)
    print(json.dumps({"accepted_handwritten": accepted, "rejected": rejected, "output_dir": str(OUT_DIR)}, indent=2))


if __name__ == "__main__":
    main()
