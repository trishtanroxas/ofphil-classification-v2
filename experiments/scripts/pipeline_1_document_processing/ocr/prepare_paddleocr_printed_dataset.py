"""
Prepare leakage-audited printed text-line crops and PaddleOCR manifests
for Pipeline 1 Stage 2 (Printed Text Recognition Only — Excludes Handwritten).
Pure PIL/NumPy/Pandas (no torch import, avoiding Windows Paddle+Torch cuDNN conflict).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from PIL import Image, ImageFile, ImageOps

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
ANN_DIR = ROOT / "data/interim/document_processing/ground_truth_annotations"
OUT_DIR = ROOT / "data/processed/pipeline_1_paddleocr_printed"
REPORT_DIR = ROOT / "experiments/reports/pipeline_1_document_processing/paddleocr_printed"
TROCR_BENCH_CSV = ROOT / "experiments/reports/pipeline_1_document_processing/trocr_printed_final_opt/printed_final_opt_predictions.csv"

OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_ocr_text(s: str) -> str:
    return " ".join(str(s or "").strip().split())


def _parent_document_stem(file_name: str) -> str:
    return re.sub(r"_[ps]_", "_", Path(str(file_name)).stem.lower())


def _doc_category(file_name: str) -> str:
    fn = file_name.lower()
    if fn.startswith(("id_", "gov_")) or "government_id" in fn:
        return "government_id"
    if fn.startswith("ind_") or "indigency" in fn:
        return "certificate_of_indigency"
    if fn.startswith(("elec_", "meralco")) or "electricity" in fn:
        return "electricity_bill"
    if fn.startswith(("water_", "maynilad")) or "water" in fn:
        return "water_bill"
    if fn.startswith("med_") or "medical" in fn:
        return "medical_certificate"
    return "other_supporting_doc"


def _authenticity_tag(file_name: str, img_path: Path) -> str:
    s = f"{img_path.as_posix().lower()} {file_name.lower()}"
    if "_f_" in file_name.lower() or "/fake/" in s or "synth" in s:
        return "SYNTHETIC"
    return "AUTHENTIC"


def _compute_exif_dhash(img_path: Path, hash_size: int = 8) -> int:
    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im).convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.int16)
        diff = arr[:, 1:] > arr[:, :-1]
        bits = 0
        for b in diff.flatten():
            bits = (bits << 1) | int(b)
        return bits


def load_verified_printed_rows() -> List[Dict[str, object]]:
    df_ocr = pd.read_csv(ANN_DIR / "ocr_transcription_annotations.csv", dtype=str).fillna("")
    df_det = pd.read_csv(ANN_DIR / "text_detection_annotations.csv", dtype=str).fillna("")
    det_map: Dict[Tuple[str, str], Tuple[float, float, float, float]] = {}
    for _, r in df_det.iterrows():
        try:
            bid = str(int(float(r["box_id"])))
            bx, by, bw, bh = float(r["bbox_x"]), float(r["bbox_y"]), float(r["bbox_width"]), float(r["bbox_height"])
            det_map[(r["file_name"].strip(), bid)] = (bx, by, bx + bw, by + bh)
        except Exception:
            pass

    img_index = {
        p.name: p
        for p in (ROOT / "data").rglob("*")
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
    }

    rows = []
    for _, r in df_ocr.iterrows():
        if r.get("is_ground_truth_verified") != "True" or r.get("annotation_status") != "completed":
            continue
        mod = r.get("text_modality", "").strip().lower()
        bt = r.get("box_type", "").strip().upper()
        if not (mod == "printed" and bt in ("FORM_SECTION", "TABLE_CELL")):
            continue
        fn = r.get("file_name", "").strip()
        try:
            bid = str(int(float(r["box_id"])))
        except Exception:
            bid = r.get("box_id", "").strip()
        txt = normalize_ocr_text(r.get("ground_truth_transcription", ""))
        if not txt or txt.startswith("[") or fn not in img_index or (fn, bid) not in det_map:
            continue
        x1, y1, x2, y2 = det_map[(fn, bid)]
        if x2 <= x1 + 4 or y2 <= y1 + 4:
            continue
        rows.append({
            "file_name": fn,
            "box_id": bid,
            "img_path": img_index[fn],
            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "text": txt,
            "doc_category": _doc_category(fn),
            "authenticity": _authenticity_tag(fn, img_index[fn]),
        })
    return rows


def split_by_document(rows: List[Dict[str, object]], seed: int = 42, dhash_threshold: int = 2):
    doc_to_path: Dict[str, Path] = {}
    for r in rows:
        fn = str(r["file_name"])
        if fn not in doc_to_path:
            doc_to_path[fn] = Path(r["img_path"])
    docs = sorted(doc_to_path.keys())

    parent = {d: d for d in docs}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    by_stem: Dict[str, str] = {}
    for d in docs:
        st = _parent_document_stem(d)
        if st in by_stem:
            union(d, by_stem[st])
        else:
            by_stem[st] = d

    by_sha: Dict[str, str] = {}
    dhashes: Dict[str, int] = {}
    for d in docs:
        p = doc_to_path[d]
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        if sha in by_sha:
            union(d, by_sha[sha])
        else:
            by_sha[sha] = d
        try:
            dhashes[d] = _compute_exif_dhash(p)
        except Exception:
            dhashes[d] = -1

    for i in range(len(docs)):
        hi = dhashes[docs[i]]
        if hi < 0:
            continue
        for j in range(i + 1, len(docs)):
            hj = dhashes[docs[j]]
            if hj >= 0 and (hi ^ hj).bit_count() <= dhash_threshold:
                union(docs[i], docs[j])

    groups: Dict[str, List[str]] = {}
    for d in docs:
        groups.setdefault(find(d), []).append(d)

    # Deterministic 70 / 15 / 15 split by connected component groups (matching trocr_common.py)
    import random
    rng = random.Random(seed)
    g_keys = sorted(groups.keys())
    rng.shuffle(g_keys)
    n_g = len(g_keys)
    n_tr = int(round(0.70 * n_g))
    n_va = int(round(0.15 * n_g))

    doc_split: Dict[str, str] = {}
    for idx, gk in enumerate(g_keys):
        sp = "train" if idx < n_tr else ("val" if idx < n_tr + n_va else "test")
        for d in groups[gk]:
            doc_split[d] = sp

    splits = {"train": [], "val": [], "test": []}
    for r in rows:
        sp = doc_split[str(r["file_name"])]
        r_copy = dict(r)
        r_copy["split"] = sp
        r_copy["group_id"] = find(str(r["file_name"]))
        splits[sp].append(r_copy)

    return splits, groups, doc_split


def main() -> None:
    print("Loading verified printed OCR rows...")
    rows = load_verified_printed_rows()
    splits, groups, doc_split = split_by_document(rows, seed=42, dhash_threshold=2)

    # Verify zero group leakage across splits
    split_groups = {sp: {r["group_id"] for r in splits[sp]} for sp in ("train", "val", "test")}
    leak_tr_va = len(split_groups["train"] & split_groups["val"])
    leak_tr_te = len(split_groups["train"] & split_groups["test"])
    leak_va_te = len(split_groups["val"] & split_groups["test"])

    # Check overlap with existing 200-sample TrOCR benchmark
    bench_docs = set()
    if TROCR_BENCH_CSV.exists():
        df_b = pd.read_csv(TROCR_BENCH_CSV)
        bench_docs = set(df_b["file_name"].astype(str).str.strip())
    train_docs = {str(r["file_name"]) for r in splits["train"]}
    bench_train_overlap = len(bench_docs & train_docs)

    # Export cropped text-line images (caching open full images per file_name for speed)
    manifest_rows = []
    for sp in ("train", "val", "test"):
        crop_dir = OUT_DIR / "crops" / sp
        crop_dir.mkdir(parents=True, exist_ok=True)
        gt_lines = []

        # Group by file_name to open each document image only once
        by_doc: Dict[str, List[dict]] = {}
        for r in splits[sp]:
            by_doc.setdefault(str(r["file_name"]), []).append(r)

        saved_idx = 0
        for fn, doc_rows in by_doc.items():
            img_path = Path(doc_rows[0]["img_path"])
            try:
                with Image.open(img_path) as full_im:
                    full_im = ImageOps.exif_transpose(full_im).convert("RGB")
                    W, H = full_im.size
                    for r in doc_rows:
                        x1 = max(0, int(round(r["x1"])))
                        y1 = max(0, int(round(r["y1"])))
                        x2 = min(W, int(round(r["x2"])))
                        y2 = min(H, int(round(r["y2"])))
                        if x2 - x1 < 8 or y2 - y1 < 8:
                            continue
                        crop = full_im.crop((x1, y1, x2, y2))
                        crop_name = f"{sp}_{saved_idx:05d}.png"
                        crop_path = crop_dir / crop_name
                        crop.save(crop_path)
                        rel_path = f"crops/{sp}/{crop_name}"
                        gt_lines.append(f"{rel_path}\t{r['text']}")
                        manifest_rows.append({
                            "split": sp,
                            "crop_rel_path": rel_path,
                            "file_name": fn,
                            "box_id": r["box_id"],
                            "group_id": r["group_id"],
                            "doc_category": r["doc_category"],
                            "authenticity": r["authenticity"],
                            "text": r["text"],
                            "width": x2 - x1,
                            "height": y2 - y1,
                        })
                        saved_idx += 1
            except Exception:
                continue

        (OUT_DIR / f"{sp}_list.txt").write_text("\n".join(gt_lines), encoding="utf-8")
        print(f"Exported {sp}: {len(gt_lines)} printed crops")

    df_man = pd.DataFrame(manifest_rows)
    df_man.to_csv(OUT_DIR / "dataset_split_manifest.csv", index=False)

    # Character dictionary coverage
    all_chars = sorted({ch for t in df_man["text"] for ch in str(t)})
    (OUT_DIR / "ofphil_printed_dict.txt").write_text("\n".join(all_chars) + "\n", encoding="utf-8")

    audit = {
        "total_printed_crops": len(df_man),
        "unique_source_documents": int(df_man["file_name"].nunique()),
        "unique_connected_component_groups": len(groups),
        "split_counts": df_man["split"].value_counts().to_dict(),
        "doc_category_counts": df_man["doc_category"].value_counts().to_dict(),
        "authenticity_counts": df_man["authenticity"].value_counts().to_dict(),
        "unique_chars_count": len(all_chars),
        "cross_split_group_leakage": {"train_val": leak_tr_va, "train_test": leak_tr_te, "val_test": leak_va_te},
        "trocr_200_benchmark_train_overlap": bench_train_overlap,
        "status": "PASS" if (leak_tr_va == 0 and leak_tr_te == 0 and leak_va_te == 0 and bench_train_overlap == 0) else "CHECK",
    }
    (REPORT_DIR / "leakage_audit_report.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
