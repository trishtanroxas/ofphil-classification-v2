"""OFPHIL — Direct Raw-to-JPEG Q95 Regeneration, Modality Labeling, Shortcut & Leakage Audit
for EfficientNetV2-S Stage 4A (Option C2 Locked Splits).

Creates a new versioned dataset:
  data/processed/authenticity/efficientnetv2s_stage4a_direct_raw_jpeg95_v5_optionC2/
Preserves all original raw files and the approved Option C2 split counts:
  train=758, full val=184 (conservative val=158), locked test=380 (conservative test=262).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(".")
SRC_MANIFEST = ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_jpeg95_v4_optionC2/manifest_optionC2_locked.csv"
RAW_DIR = ROOT / "data/raw"
OUT_DIR = ROOT / "data/processed/authenticity/efficientnetv2s_stage4a_direct_raw_jpeg95_v5_optionC2"
OUT_IMG_DIR = OUT_DIR / "images"
OUT_MANIFEST = OUT_DIR / "manifest_optionC2_direct_raw_q95_v5.csv"
REPORT_DIR = ROOT / "reports/pipeline_1/efficientnetv2s_v5_direct_raw_audit"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash64(img: Image.Image) -> str:
    g = img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(g, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):016x}"


def index_raw_files() -> Tuple[Dict[str, List[Path]], Dict[str, List[Path]]]:
    by_name: Dict[str, List[Path]] = {}
    by_stem: Dict[str, List[Path]] = {}
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
    for p in RAW_DIR.rglob("*"):
        if p.is_file() and p.suffix.lower() in exts:
            by_name.setdefault(p.name.lower(), []).append(p)
            by_stem.setdefault(p.stem.lower(), []).append(p)
    return by_name, by_stem


def trace_raw_source(row: pd.Series, by_name: Dict[str, List[Path]], by_stem: Dict[str, List[Path]]) -> Optional[Path]:
    """Trace an Option C2 row back to its actual raw source file under data/raw/."""
    orig_p = Path(str(row["original_image_path"]))
    fname = orig_p.name.lower()
    stem = orig_p.stem.lower()
    is_manip = int(row["label"]) == 1
    cat = str(row.get("document_category", "")).lower()

    candidates: List[Path] = []
    # 1. Exact filename match
    if fname in by_name:
        candidates.extend(by_name[fname])
    # 2. Exact stem match
    if not candidates and stem in by_stem:
        candidates.extend(by_stem[stem])
    # 3. Strip leading NNNN_category_ prefix from stage4_standardized_v1 names (e.g. 0264_license_lic_f_001)
    if not candidates:
        m = re.match(r"^\d{4}_[a-z_]+?_([a-z]{2,6}_[a-z0-9_]+)$", stem)
        if m:
            sub = m.group(1)
            if sub in by_stem:
                candidates.extend(by_stem[sub])
        # Also try last 3 underscore tokens (e.g. lic_f_001, ind_a_001, med_p_012)
        parts = stem.split("_")
        if not candidates and len(parts) >= 3:
            tail3 = "_".join(parts[-3:])
            if tail3 in by_stem:
                candidates.extend(by_stem[tail3])
        if not candidates and len(parts) >= 2:
            tail2 = "_".join(parts[-2:])
            if tail2 in by_stem:
                candidates.extend(by_stem[tail2])

    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]

    # Disambiguate by authentic vs counterfeit/synthetic path and category
    def score(p: Path) -> int:
        s = str(p).lower().replace("\\", "/")
        sc = 0
        if is_manip and any(k in s for k in ("counterfeit", "fake", "forged", "manip", "synth")):
            sc += 5
        if (not is_manip) and ("authentic" in s) and not any(k in s for k in ("counterfeit", "fake", "forged", "manip")):
            sc += 5
        if cat and cat in s:
            sc += 3
        return sc

    candidates.sort(key=score, reverse=True)
    return candidates[0]


def classify_modality(raw_path: Optional[Path], img_pil: Image.Image, row: pd.Series) -> str:
    """Honest acquisition-modality classification from raw path, EXIF, and label provenance."""
    s = str(raw_path).lower().replace("\\", "/") if raw_path else str(row.get("original_image_path", "")).lower()
    old_cap = str(row.get("capture_type", "")).lower()
    is_manip = int(row["label"]) == 1

    # Check EXIF camera Make/Model
    has_camera_exif = False
    try:
        exif = img_pil.getexif()
        if exif and (exif.get(271) or exif.get(272)):  # Make / Model
            has_camera_exif = True
    except Exception:
        pass

    if "photocopy" in s or old_cap == "photocopy":
        return "photocopied_document"
    if any(k in s for k in ("scan", "scanned", "_s_")):
        return "scanned_document"
    if is_manip:
        if any(k in s for k in ("synthetic", "synth", "generated", "render", "digital")):
            return "fully_synthetic_document"
        if has_camera_exif:
            return "physical_camera_photo"
        if any(k in s for k in ("counterfeit", "fake", "forged", "manip", "_f_")):
            return "edited_authentic_document"
        return "digital_render"
    else:
        if has_camera_exif or any(k in s for k in ("photo", "camera", "capture", "_p_", "_a_")):
            return "physical_camera_photo"
        return "unknown_modality"


def extract_shortcut_features(img_path: Path, preprocess_384: bool) -> List[float]:
    fsize = float(img_path.stat().st_size)
    im = cv2.imread(str(img_path))
    if im is None:
        return [0.0] * 11
    h, w = im.shape[:2]
    if preprocess_384:
        im = cv2.resize(im, (384, 384), interpolation=cv2.INTER_LINEAR)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    b_mean, g_mean, r_mean = [float(x) for x in im.mean(axis=(0, 1))]
    b_std, g_std, r_std = [float(x) for x in im.std(axis=(0, 1))]
    border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
    border_mean = float(border.mean())
    if preprocess_384:
        # Model only sees 384x384 RGB tensor (no raw width/height/filesize)
        return [lap_var, b_mean, g_mean, r_mean, b_std, g_std, r_std, border_mean]
    return [float(w), float(h), float(w) / max(1.0, float(h)), fsize, lap_var, b_mean, g_mean, r_mean, b_std, g_std, border_mean]


def run_shortcut_cv(X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42))
    rf = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42, n_jobs=2)
    return {
        "logreg_auc": round(float(cross_val_score(lr, X, y, cv=cv, scoring="roc_auc").mean()), 4),
        "rf_auc": round(float(cross_val_score(rf, X, y, cv=cv, scoring="roc_auc").mean()), 4),
    }


def main() -> None:
    df = pd.read_csv(SRC_MANIFEST)
    by_name, by_stem = index_raw_files()

    out_rows: List[Dict[str, Any]] = []
    traced_count = 0
    unverified_raw: List[str] = []

    X_before_meta, X_before_384 = [], []
    X_after_meta, X_after_384 = [], []
    y_all = []

    for idx, row in df.iterrows():
        split = str(row["optC2_split"])
        raw_p = trace_raw_source(row, by_name, by_stem)
        if raw_p is not None and raw_p.exists():
            src_p = raw_p
            raw_verified = True
            traced_count += 1
        else:
            src_p = ROOT / str(row["original_image_path"])
            raw_verified = False
            unverified_raw.append(str(row["file_name"]))

        out_sub = OUT_IMG_DIR / split
        out_sub.mkdir(parents=True, exist_ok=True)
        out_name = f"s4a_v5_{idx:04d}.jpg"
        out_p = out_sub / out_name

        # Direct raw-to-JPEG Q95 (EXIF transpose, RGB, 4:4:4 subsampling=0, strip metadata, NO boundary warp)
        with Image.open(src_p) as im_raw:
            modality = classify_modality(raw_p if raw_verified else None, im_raw, row)
            im_rgb = ImageOps.exif_transpose(im_raw).convert("RGB")
            w_px, h_px = im_rgb.size
            dhash_new = compute_dhash64(im_rgb)
            im_rgb.save(out_p, format="JPEG", quality=95, subsampling=0, optimize=True)

        raw_sha = sha256_file(src_p)
        proc_sha = sha256_file(out_p)

        # Shortcut features (before = previous v1 image_path; after = new direct raw Q95)
        old_p = ROOT / str(row["image_path"])
        X_before_meta.append(extract_shortcut_features(old_p, preprocess_384=False))
        X_before_384.append(extract_shortcut_features(old_p, preprocess_384=True))
        X_after_meta.append(extract_shortcut_features(out_p, preprocess_384=False))
        X_after_384.append(extract_shortcut_features(out_p, preprocess_384=True))
        y_all.append(int(row["label"]))

        rec = row.to_dict()
        rec["raw_source_path"] = str(src_p.relative_to(ROOT)).replace("\\", "/") if src_p.is_relative_to(ROOT) else str(src_p)
        rec["raw_source_verified"] = raw_verified
        rec["raw_sha256"] = raw_sha
        rec["image_path"] = str(out_p.relative_to(ROOT)).replace("\\", "/")
        rec["processed_sha256"] = proc_sha
        rec["dhash64_direct_q95"] = dhash_new
        rec["width_px"] = w_px
        rec["height_px"] = h_px
        rec["boundary_warped"] = False
        rec["acquisition_modality"] = modality
        out_rows.append(rec)

    out_df = pd.DataFrame(out_rows)
    out_df.to_csv(OUT_MANIFEST, index=False)

    # Leakage verification
    def overlap(col: str) -> Dict[str, int]:
        tr = set(out_df.loc[out_df["optC2_split"] == "train", col].dropna())
        va = set(out_df.loc[out_df["optC2_split"] == "val", col].dropna())
        te = set(out_df.loc[out_df["optC2_split"] == "test", col].dropna())
        return {"train_val": len(tr & va), "train_test": len(tr & te), "val_test": len(va & te)}

    y_np = np.array(y_all)
    shortcut_res = {
        "before_raw_stats": run_shortcut_cv(np.array(X_before_meta), y_np),
        "before_384_model_stats": run_shortcut_cv(np.array(X_before_384), y_np),
        "after_direct_q95_stats": run_shortcut_cv(np.array(X_after_meta), y_np),
        "after_384_model_stats": run_shortcut_cv(np.array(X_after_384), y_np),
    }

    summary = {
        "total_images": len(out_df),
        "raw_source_verified_count": traced_count,
        "raw_source_unverified_count": len(unverified_raw),
        "split_counts": out_df["optC2_split"].value_counts().to_dict(),
        "conservative_val_eligible": int(((out_df["optC2_split"] == "val") & (out_df["conservative_val_eligible"] == True)).sum()),
        "conservative_test_eligible": int(((out_df["optC2_split"] == "test") & (out_df["conservative_eval_eligible"] == True)).sum()),
        "modality_by_class": pd.crosstab(out_df["acquisition_modality"], out_df["label"]).to_dict(),
        "modality_by_split": pd.crosstab(out_df["acquisition_modality"], out_df["optC2_split"]).to_dict(),
        "leakage": {
            "verified_group_id": overlap("verified_group_id"),
            "raw_sha256": overlap("raw_sha256"),
            "processed_sha256": overlap("processed_sha256"),
            "dhash64_direct_q95": overlap("dhash64_direct_q95"),
        },
        "shortcut_diagnostics": shortcut_res,
        "out_manifest": str(OUT_MANIFEST).replace("\\", "/"),
    }
    (REPORT_DIR / "v5_direct_raw_audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("V5_PREP_COMPLETE:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
