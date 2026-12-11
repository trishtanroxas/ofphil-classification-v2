"""Download publicly accessible supplementary document-element datasets for OFPHIL YOLO11s-Seg V5.

Downloads without bypassing any authentication:
1. Ultralytics Signature (GitHub release ZIP - AGPL-3.0 / Ultralytics public dataset)
2. SignverOD (HuggingFace: ondrs/signverod - public Parquet train split)
3. Reconciles the 111 vs 113 validation image discrepancy between v3_corrected and v4_sam_expanded.
"""
from __future__ import annotations

import json
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data/raw/supplementary/yolo"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    # 1. Reconcile 111 vs 113 validation images
    v3_val = {p.name for p in (ROOT / "data/processed/yolo11s_seg_stage3_v3_corrected/images/val").glob("*")}
    v4_val_dir = ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded/images/val"
    v4_val = {p.name for p in v4_val_dir.glob("*")} if v4_val_dir.exists() else set()
    print(f"VAL_RECONCILIATION: v3_corrected={len(v3_val)}, v4_sam_expanded={len(v4_val)}, missing_in_v4={sorted(v3_val - v4_val)}")

    # 2. Download Ultralytics Signature ZIP
    sig_zip = RAW_DIR / "ultralytics_signature.zip"
    sig_dir = RAW_DIR / "ultralytics_signature"
    if not sig_dir.exists():
        print("Downloading Ultralytics Signature ZIP...")
        urllib.request.urlretrieve(
            "https://github.com/ultralytics/assets/releases/download/v0.0.0/signature.zip",
            sig_zip,
        )
        with zipfile.ZipFile(sig_zip, "r") as zf:
            zf.extractall(sig_dir)
    sig_imgs = list(sig_dir.rglob("*.jpg")) + list(sig_dir.rglob("*.png"))
    print(f"Ultralytics Signature images: {len(sig_imgs)}")

    # 3. Inspect & Download SignverOD (ondrs/signverod) from HuggingFace
    with urllib.request.urlopen("https://huggingface.co/api/datasets/ondrs/signverod", timeout=20) as r:
        meta = json.loads(r.read().decode("utf-8"))
    print("SignverOD tags:", [t for t in meta.get("tags", []) if "license" in t or "size" in t])
    parquet_files = [s["rfilename"] for s in meta.get("siblings", []) if s["rfilename"].endswith(".parquet")]
    print("SignverOD parquet files:", parquet_files)

    sv_dir = RAW_DIR / "signverod"
    sv_dir.mkdir(parents=True, exist_ok=True)
    # Download train parquet shard(s) only (keep val/test separate)
    train_parquets = [f for f in parquet_files if "train" in f.lower()]
    for pf in train_parquets[:2]:  # cap at first 2 shards for speed & storage
        dst = sv_dir / Path(pf).name
        if not dst.exists():
            url = f"https://huggingface.co/datasets/ondrs/signverod/resolve/main/{pf}"
            print(f"Downloading {pf}...")
            urllib.request.urlretrieve(url, dst)
        print(f"Saved {dst.name} ({dst.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
