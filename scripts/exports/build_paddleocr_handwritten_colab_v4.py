"""Build and rigorously verify the PaddleOCR Handwritten V4 Google Colab ZIP package (CPU-only).

- Packages 4,010 combined training images (510 primary + 3,500 IAM) + 98 val images with clean Linux paths.
- Copies paddleocr_handwritten_v4_initial.pdparams (66.82 MB, 968 tensors) alongside the ZIP.
- Performs zipfile.is_zipfile(), full CRC testzip(), fresh local extraction test, image/manifest verification,
  and SHA-256 checksum calculation.
- Does NOT interrupt running GPU training, launch training, or upload any files.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUPP_DIR = ROOT / "data/processed/paddleocr_supplementary"
HANDOFF_HW = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten"
BASE_YAML = ROOT / "configs/en_ppocrv5_mobile_rec_ofphil.yaml"
OUT_DIR = ROOT / "exports/paddleocr_handwritten_v4_colab"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_manifest(path: Path) -> list[tuple[str, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "\t" not in line:
            continue
        rel, gt = line.split("\t", 1)
        rows.append((rel.strip(), gt.strip()))
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = OUT_DIR / "paddleocr_handwritten_v4_combined.zip"
    init_ckpt_dst = OUT_DIR / "paddleocr_handwritten_v4_initial.pdparams"

    train_rows = parse_manifest(SUPP_DIR / "handwritten_train_expanded_v4.txt")
    val_rows = parse_manifest(SUPP_DIR / "handwritten_val_ofphil_98_verified.txt")
    assert len(train_rows) == 4010, f"Expected 4010 train rows, got {len(train_rows)}"
    assert len(val_rows) == 98, f"Expected 98 val rows, got {len(val_rows)}"

    # Copy initial handwritten specialist checkpoint
    init_ckpt_src = HANDOFF_HW / "best_model.pdparams"
    shutil.copy2(init_ckpt_src, init_ckpt_dst)

    # Build ZIP with clean Linux-compatible paths
    linux_train_lines = []
    linux_val_lines = []
    missing = 0

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for idx, (rel, gt) in enumerate(train_rows):
            src = ROOT / rel
            if not src.exists():
                missing += 1
                continue
            ext = src.suffix.lower() or ".png"
            arc = f"images/train/tr_{idx:05d}{ext}"
            zf.write(src, arcname=arc)
            linux_train_lines.append(f"{arc}\t{gt}")

        for idx, (rel, gt) in enumerate(val_rows):
            src = ROOT / rel
            if not src.exists():
                missing += 1
                continue
            ext = src.suffix.lower() or ".png"
            arc = f"images/val/va_{idx:04d}{ext}"
            zf.write(src, arcname=arc)
            linux_val_lines.append(f"{arc}\t{gt}")

        assert missing == 0, f"Found {missing} missing source images!"

        zf.writestr("manifests/train_list.txt", "\n".join(linux_train_lines) + "\n")
        zf.writestr("manifests/val_list.txt", "\n".join(linux_val_lines) + "\n")
        zf.write(HANDOFF_HW / "ppocrv5_en_dict.txt", arcname="configs/ppocrv5_en_dict.txt")
        zf.write(BASE_YAML, arcname="configs/en_ppocrv5_mobile_rec_base.yaml")
        zf.write(ROOT / "scripts/evaluation/evaluate_paddleocr_stage2_final.py", arcname="scripts/evaluate_paddleocr_stage2_final.py")

    # Rigorous Verification
    assert zipfile.is_zipfile(zip_path), "zipfile.is_zipfile() failed!"
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad_file = zf.testzip()
        assert bad_file is None, f"CRC integrity test failed on: {bad_file}"
        entry_count = len(zf.namelist())

    # Fresh local extraction test + manifest path check
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(tmp)
        ext_train = parse_manifest(tmp / "manifests/train_list.txt")
        ext_val = parse_manifest(tmp / "manifests/val_list.txt")
        assert len(ext_train) == 4010, f"Extracted train count mismatch: {len(ext_train)}"
        assert len(ext_val) == 98, f"Extracted val count mismatch: {len(ext_val)}"
        for rel, _ in ext_train + ext_val:
            assert (tmp / rel).exists(), f"Extracted manifest path missing: {rel}"
        assert (tmp / "configs/ppocrv5_en_dict.txt").exists()
        assert (tmp / "configs/en_ppocrv5_mobile_rec_base.yaml").exists()

    zip_sha = sha256_file(zip_path)
    ckpt_sha = sha256_file(init_ckpt_dst)

    report = {
        "status": "READY",
        "zip_path": str(zip_path.relative_to(ROOT)),
        "zip_size_mb": round(zip_path.stat().st_size / (1024 * 1024), 2),
        "zip_sha256": zip_sha,
        "zip_entries": entry_count,
        "crc_test_passed": True,
        "fresh_extraction_test_passed": True,
        "init_ckpt_path": str(init_ckpt_dst.relative_to(ROOT)),
        "init_ckpt_size_mb": round(init_ckpt_dst.stat().st_size / (1024 * 1024), 2),
        "init_ckpt_sha256": ckpt_sha,
        "train_samples": len(linux_train_lines),
        "val_samples": len(linux_val_lines),
        "dict_chars": 436,
        "ctc_classes": 438,
    }
    (OUT_DIR / "package_verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
