"""
OFPHIL — Unified PaddleOCR (Printed + Handwritten) CPU-Only Data Preparation & Audit
- Reads existing lossless PNG datasets (never modifies originals, never converts to JPEG)
- Builds data/processed/pipeline_1_paddleocr_unified_v1/ (unified_manifest.csv, train/val/test_list.txt, unified_dict.txt, dataset_summary.json)
- Audits exact SHA-256 & parent-document cross-split and cross-modality leakage
- Computes exact CTC minimum alignment length (len + consecutive repeats) for W=320, 640, 960
- Generates printed + handwritten augmentation preview sheet (no flips, no character-clipping crops)
"""
import csv
import hashlib
import json
import pathlib
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[2]
PRINTED_DIR = ROOT / "data/processed/pipeline_1_paddleocr_printed"
HAND_DIR = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_v1"
OUT_DIR = ROOT / "data/processed/pipeline_1_paddleocr_unified_v1"
REPORT_DIR = ROOT / "reports/pipeline_1/paddleocr_unified_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def ctc_min_steps(text: str) -> int:
    if not text:
        return 0
    repeats = sum(1 for i in range(1, len(text)) if text[i] == text[i - 1])
    return len(text) + repeats


def load_source(base_dir: pathlib.Path, text_type: str):
    records = []
    missing = corrupt = empty_txt = non_png = 0
    for sp, fname in [("train", "train_list.txt"), ("val", "val_list.txt"), ("test", "test_list.txt")]:
        lf = base_dir / fname
        if not lf.exists():
            continue
        for line in lf.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip() or "\t" not in line:
                continue
            rel_img, txt = line.split("\t", 1)
            rel_img = rel_img.strip()
            txt = txt.strip()
            if not txt:
                empty_txt += 1
                continue
            img_p = base_dir / rel_img
            if not img_p.is_file():
                img_p = ROOT / rel_img
            if not img_p.is_file():
                missing += 1
                continue
            try:
                raw = img_p.read_bytes()
                if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                    non_png += 1
                sha = hashlib.sha256(raw).hexdigest()
                with Image.open(img_p) as im:
                    w, h = im.size
            except Exception:
                corrupt += 1
                continue
            parent_doc = img_p.stem.split("_crop")[0].split("_line")[0].split("_box")[0]
            min_t = ctc_min_steps(txt)
            # Conservative stride-8 time steps at H=48: W=320->40, W=640->80, W=960->120
            # (PP-OCRv5 Mobile SVTR/PPLCNetV3 stride-4 gives 2x more steps: 80/160/240)
            records.append({
                "image_path": str(img_p.relative_to(ROOT)).replace("\\", "/"),
                "transcription": txt,
                "text_type": text_type,
                "parent_doc_id": parent_doc,
                "source_image_id": img_p.stem,
                "split": sp,
                "char_len": len(txt),
                "ctc_min_steps": min_t,
                "width": w,
                "height": h,
                "sha256": sha,
                "ctc_eligible_w320_s8": min_t <= 40,
                "ctc_eligible_w640_s8": min_t <= 80,
                "ctc_eligible_w960_s8": min_t <= 120,
            })
    return records, {"missing": missing, "corrupt": corrupt, "empty_txt": empty_txt, "non_png": non_png}


def main():
    p_recs, p_err = load_source(PRINTED_DIR, "printed")
    h_recs, h_err = load_source(HAND_DIR, "handwritten")
    all_recs = p_recs + h_recs
    print(f"LOADED: printed={len(p_recs)} (err={p_err}), handwritten={len(h_recs)} (err={h_err}), total={len(all_recs)}")

    # 1. Inventory by split & text_type
    inv = Counter((r["split"], r["text_type"]) for r in all_recs)
    print("INVENTORY:", dict(inv))

    # 2. Leakage audit (exact SHA-256 & parent_doc_id across splits & across printed/handwritten)
    sha_splits = defaultdict(set)
    sha_types = defaultdict(set)
    doc_splits = defaultdict(set)
    doc_types = defaultdict(set)
    for r in all_recs:
        sha_splits[r["sha256"]].add(r["split"])
        sha_types[r["sha256"]].add(r["text_type"])
        doc_splits[r["parent_doc_id"]].add(r["split"])
        doc_types[r["parent_doc_id"]].add(r["text_type"])

    cross_split_sha = sum(1 for v in sha_splits.values() if len(v) > 1)
    cross_type_sha = sum(1 for v in sha_types.values() if len(v) > 1)
    cross_split_doc = sum(1 for v in doc_splits.values() if len(v) > 1)
    cross_type_doc = sum(1 for v in doc_types.values() if len(v) > 1)
    print(f"LEAKAGE: cross_split_sha={cross_split_sha}, cross_type_sha={cross_type_sha}, cross_split_doc={cross_split_doc}, cross_type_doc={cross_type_doc}")

    # 3. Unified Character Dictionary
    chars = sorted({ch for r in all_recs for ch in r["transcription"]})
    dict_path = OUT_DIR / "unified_dict.txt"
    dict_path.write_text("\n".join(chars) + "\n", encoding="utf-8")
    non_ascii = [c for c in chars if ord(c) > 127]
    print(f"UNIFIED_DICT: unique_chars={len(chars)} (with_ctc_blank={len(chars)+1}), has_space={' ' in chars}, non_ascii={non_ascii}")

    # 4. CTC Eligibility (stride-8 conservative lower bound: W=320->40, W=640->80, W=960->120)
    max_ctc = max(r["ctc_min_steps"] for r in all_recs)
    max_len = max(r["char_len"] for r in all_recs)
    ctc_stats = {}
    for w_key in ("ctc_eligible_w320_s8", "ctc_eligible_w640_s8", "ctc_eligible_w960_s8"):
        elig = sum(1 for r in all_recs if r[w_key])
        elig_p = sum(1 for r in p_recs if r[w_key])
        elig_h = sum(1 for r in h_recs if r[w_key])
        ctc_stats[w_key] = {"total": elig, "excluded": len(all_recs) - elig, "printed": elig_p, "handwritten": elig_h}
    print(f"CTC_STATS (max_char_len={max_len}, max_ctc_min_steps={max_ctc}):", json.dumps(ctc_stats))

    # 5. Balanced sampling math (70:30 vs 80:20) on train split
    n_tr_p = sum(1 for r in p_recs if r["split"] == "train" and r["ctc_eligible_w960_s8"])
    n_tr_h = sum(1 for r in h_recs if r["split"] == "train" and r["ctc_eligible_w960_s8"])
    sampling = {}
    for ratio_name, p_frac, h_frac in [("70_30", 0.70, 0.30), ("80_20", 0.80, 0.20), ("85_15", 0.85, 0.15)]:
        target_h = round(n_tr_p * (h_frac / p_frac))
        rep_rate = round(target_h / max(1, n_tr_h), 2)
        sampling[ratio_name] = {"printed_per_epoch": n_tr_p, "handwritten_per_epoch": target_h, "effective_epoch_size": n_tr_p + target_h, "handwritten_repeat_factor": rep_rate}
    print("SAMPLING_ANALYSIS:", json.dumps(sampling))

    # 6. Write unified manifest & PaddleOCR train/val/test lists (W=960 eligible)
    fields = list(all_recs[0].keys())
    with (OUT_DIR / "unified_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_recs)

    for sp in ("train", "val", "test"):
        lines = [f"{r['image_path']}\t{r['transcription']}" for r in all_recs if r["split"] == sp and r["ctc_eligible_w960_s8"]]
        (OUT_DIR / f"{sp}_list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 7. Generate OCR Augmentation Preview Sheet (3 printed + 3 handwritten, Orig + 3 mild augs)
    samples = [r for r in p_recs if r["split"] == "train"][:3] + [r for r in h_recs if r["split"] == "train"][:3]
    cw, ch = 320, 48
    sheet = Image.new("RGB", (cw * 4 + 50, len(samples) * (ch + 28) + 20), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    for idx, r in enumerate(samples):
        orig = Image.open(ROOT / r["image_path"]).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        y0 = 10 + idx * (ch + 28)
        draw.text((10, y0), f"[{r['text_type'].upper()}] {r['transcription'][:45]} — Orig | Rot±2° | Bright/Contrast | Mild Blur", fill=(20, 20, 20))
        sheet.paste(orig, (10, y0 + 16))
        aug1 = orig.rotate(2.0, resample=Image.Resampling.BILINEAR, fillcolor=(255, 255, 255))
        aug2 = ImageEnhance.Contrast(ImageEnhance.Brightness(orig).enhance(1.15)).enhance(0.85)
        aug3 = orig.filter(ImageFilter.GaussianBlur(radius=0.6))
        sheet.paste(aug1, (10 + (cw + 10), y0 + 16))
        sheet.paste(aug2, (10 + 2 * (cw + 10), y0 + 16))
        sheet.paste(aug3, (10 + 3 * (cw + 10), y0 + 16))
    prev_p = REPORT_DIR / "ocr_augmentation_previews.jpg"
    sheet.save(prev_p, format="JPEG", quality=92)
    print("AUG_PREVIEW_SAVED:", prev_p)

    summary = {
        "inventory": {f"{k[0]}_{k[1]}": v for k, v in inv.items()},
        "errors": {"printed": p_err, "handwritten": h_err},
        "leakage": {"cross_split_sha256": cross_split_sha, "cross_type_sha256": cross_type_sha, "cross_split_parent_doc": cross_split_doc, "cross_type_parent_doc": cross_type_doc},
        "unified_dict": {"unique_chars": len(chars), "ctc_output_classes": len(chars) + 1, "has_space": " " in chars, "non_ascii": non_ascii},
        "ctc_stats": ctc_stats,
        "max_char_len": max_len,
        "max_ctc_min_steps": max_ctc,
        "sampling_analysis": sampling,
        "verdict": "GO" if (cross_split_sha == 0 and cross_split_doc == 0 and p_err["missing"] == 0 and h_err["missing"] == 0) else "NO GO",
    }
    (OUT_DIR / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("VERDICT:", summary["verdict"])


if __name__ == "__main__":
    main()
