"""Non-destructive OFPHIL repository cleanup, rollback generator, and CPU path validator."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT_DIR = ROOT / "reports/system_audit"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    relocations = [
        (ROOT / "mobile_sam.pt", ROOT / "models/pretrained/mobile_sam.pt", "Pretrained MobileSAM weights moved from root to canonical models/pretrained/"),
        (ROOT / "notebooks/ofphil_yolo11s_seg_v5_colab.ipynb", ROOT / "notebooks/colab/ofphil_yolo11s_seg_v5_colab.ipynb", "Cloud training notebook moved to canonical notebooks/colab/"),
        (ROOT / "runs/segment/runs/segment/cpu_val_check_v4", ROOT / "reports/pipeline_1/stage_03_element_localization/cpu_val_check_v4", "Flattened nested CPU val check output into reports/pipeline_1/"),
        (ROOT / "data/raw/yolo_supplementary", ROOT / "data/raw/supplementary/yolo", "Raw supplementary YOLO archives moved to canonical data/raw/supplementary/"),
    ]

    migration_rows = []
    rollback_lines = [
        "# Rollback script for OFPHIL repository cleanup (2026-12-11)",
        "$ErrorActionPreference = 'Stop'",
    ]

    for src, dst, reason in relocations:
        if not src.exists():
            continue
        if dst.exists():
            print(f"[SKIP] Destination already exists: {dst}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        pre_hash = sha256_file(src) if src.is_file() else "directory"
        shutil.move(str(src), str(dst))
        post_hash = sha256_file(dst) if dst.is_file() else "directory"
        assert pre_hash == post_hash, f"Hash mismatch on {dst}"
        rel_src = src.relative_to(ROOT).as_posix()
        rel_dst = dst.relative_to(ROOT).as_posix()
        migration_rows.append({
            "old_path": rel_src,
            "new_path": rel_dst,
            "type": "file" if dst.is_file() else "directory",
            "sha256_verified": post_hash[:16] if post_hash != "directory" else "dir_preserved",
            "reason": reason,
        })
        rollback_lines.append(f"New-Item -ItemType Directory -Force -Path (Split-Path '{rel_src}') | Out-Null")
        rollback_lines.append(f"Move-Item -Path '{rel_dst}' -Destination '{rel_src}'")

    # Clean empty nested runs/segment/runs if empty
    nested = ROOT / "runs/segment/runs"
    if nested.exists() and not any(nested.rglob("*")):
        shutil.rmtree(nested)

    # Write rollback script
    rb_path = ROOT / "scripts/maintenance/rollback_repo_cleanup_20261211.ps1"
    rb_path.parent.mkdir(parents=True, exist_ok=True)
    rb_path.write_text("\n".join(rollback_lines) + "\n", encoding="utf-8")

    # Write migration CSV
    mig_csv = AUDIT_DIR / "REPOSITORY_PATH_MIGRATION.csv"
    with mig_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["old_path", "new_path", "type", "sha256_verified", "reason"])
        w.writeheader()
        w.writerows(migration_rows)

    # Update dependent script references
    replacements = {
        'ROOT / "mobile_sam.pt"': 'ROOT / "models/pretrained/mobile_sam.pt"',
        'ROOT / "data/raw/yolo_supplementary"': 'ROOT / "data/raw/supplementary/yolo"',
        'ROOT / "data/raw/yolo_supplementary/manual_drop"': 'ROOT / "data/raw/supplementary/yolo/manual_drop"',
        'ROOT / "data/raw/yolo_supplementary/staver_hf"': 'ROOT / "data/raw/supplementary/yolo/staver_hf"',
    }
    updated_scripts = []
    for sp in [
        ROOT / "scripts/data_preparation/download_yolo_supplementary.py",
        ROOT / "scripts/data_preparation/prepare_yolo11s_seg_v5_supp.py",
        ROOT / "scripts/data_preparation/add_staver_masks_to_v5.py",
        ROOT / "scripts/data_preparation/ingest_auth_gated_stamps_logos.py",
    ]:
        if sp.exists():
            txt = sp.read_text(encoding="utf-8")
            new_txt = txt
            for old, new in replacements.items():
                new_txt = new_txt.replace(old, new)
            if new_txt != txt:
                sp.write_text(new_txt, encoding="utf-8")
                updated_scripts.append(sp.relative_to(ROOT).as_posix())

    # Write REPOSITORY_FINAL_STRUCTURE.txt (depth 2, excluding venvs/.git/node_modules)
    skip = {"venv312", "venv_paddle", ".git", "node_modules", ".next", "__pycache__", ".pytest_cache"}
    lines = ["OFPHIL-CLASSIFICATION-V2 FINAL STRUCTURE (Depth 2)", "=" * 50]
    for p in sorted(ROOT.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if p.name in skip:
            lines.append(f"{p.name}/ [preserved env/cache]")
            continue
        if p.is_dir():
            lines.append(f"{p.name}/")
            for c in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:25]:
                if c.name in skip:
                    continue
                suffix = "/" if c.is_dir() else ""
                lines.append(f"  ├── {c.name}{suffix}")
        else:
            lines.append(f"{p.name}")
    (AUDIT_DIR / "REPOSITORY_FINAL_STRUCTURE.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Post-cleanup CPU validation
    checks = {
        "mobile_sam_pretrained": (ROOT / "models/pretrained/mobile_sam.pt").exists(),
        "yolo11s_seg_pretrained": (ROOT / "models/pretrained/yolo11s-seg.pt").exists(),
        "yolo11s_seg_v4_best": (ROOT / "runs/segment/models/pipeline_1/stage_03_element_localization/staging/yolo11s_seg_v4_sam_expanded/weights/best.pt").exists(),
        "yolo11s_seg_v4_yaml": (ROOT / "data/processed/yolo11s_seg_stage3_v4_sam_expanded/dataset.yaml").exists(),
        "yolo11s_seg_v5_public_yaml": (ROOT / "data/processed/yolo11s_seg_stage3_v5_public_supp/dataset.yaml").exists(),
        "colab_notebook": (ROOT / "notebooks/colab/ofphil_yolo11s_seg_v5_colab.ipynb").exists(),
        "paddleocr_printed_ckpt": (ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/printed/best_model.pdparams").exists(),
        "paddleocr_handwritten_ckpt": (ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten/best_model.pdparams").exists(),
        "paddleocr_printed_v4_manifest": (ROOT / "data/processed/paddleocr_supplementary/printed_train_expanded_v4.txt").exists(),
        "paddleocr_handwritten_v4_manifest": (ROOT / "data/processed/paddleocr_supplementary/handwritten_train_expanded_v4.txt").exists(),
        "paddleocr_launcher": (ROOT / "scripts/training/train_paddleocr_specialist_line_v3.py").exists(),
        "backend_main": (ROOT / "backend/app/main.py").exists(),
        "frontend_pkg": (ROOT / "frontend/package.json").exists(),
    }
    val_report = {
        "all_passed": all(checks.values()),
        "relocations_executed": len(migration_rows),
        "scripts_updated": updated_scripts,
        "rollback_script": rb_path.relative_to(ROOT).as_posix(),
        "checks": checks,
    }
    (AUDIT_DIR / "REPOSITORY_PATH_VALIDATION.json").write_text(json.dumps(val_report, indent=2), encoding="utf-8")
    print(json.dumps(val_report, indent=2))


if __name__ == "__main__":
    main()
