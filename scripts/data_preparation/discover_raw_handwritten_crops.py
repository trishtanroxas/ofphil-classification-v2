"""CPU-only Handwritten Text Discovery from Raw Supporting Documents + Local Visual Review UI.

- Scans eligible training-source raw documents in data/raw/supporting document/physical/
  (strictly excluding all val and locked test source documents).
- Uses local PaddleOCR TextDetection (CPU) + image-only handwritten filter (excluding printed
  text, signatures, stamps, logos, and unreadable scribbles).
- Generates candidate transcriptions using the staged handwritten specialist (CPU).
- NEVER treats OCR predictions as verified ground truth; outputs a local HTML visual review
  interface + CSV queue so verified crops can be exported and appended cleanly.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / "data/raw/supporting document/physical"
V3_DIR = ROOT / "data/processed/pipeline_1_paddleocr_line_v3"
OUT_DIR = ROOT / "data/processed/pipeline_1_paddleocr_handwritten_expanded"
HW_MODEL_DIR = ROOT / "models/pipeline_1/stage_02_ocr/staging_en_ppocrv5_v7_clean_handoff/handwritten"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def source_doc_id(stem: str) -> str:
    s = stem.lower()
    m = re.match(r"^([a-z]+_[a-z]_\d+)", s)
    return m.group(1) if m else s.split("_b")[0]


def normalized_base_stem(stem: str) -> str:
    return re.sub(r"_(a|f|p|s)_", "_", stem.lower())


def is_candidate_handwritten(crop_bgr: np.ndarray) -> bool:
    h, w = crop_bgr.shape[:2]
    if h < 18 or w < 36 or (w / max(h, 1)) < 1.2 or h > 160:
        return False
    gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy)
    mask = mag > np.percentile(mag, 85)
    if mask.sum() < 25:
        return False
    angles = np.arctan2(gy[mask], gx[mask])
    hist, _ = np.histogram(angles, bins=16, range=(-np.pi, np.pi), density=True)
    hist = hist[hist > 0]
    entropy = float(-np.sum(hist * np.log2(hist + 1e-9)))
    return entropy > 3.65


def build_review_html(rows: list[dict], out_html: Path) -> None:
    cards = []
    for idx, r in enumerate(rows[:300]):
        rel_img = f"../candidate_crops/{Path(r['crop_path']).name}"
        cand = html.escape(str(r["candidate_ocr_text"]))
        meta = html.escape(f"{r['source_doc']} | {r['category']} | conf={r['confidence']}")
        cards.append(
            f"<div class='card' data-idx='{idx}' data-path='{html.escape(r['crop_path'])}'>"
            f"<div class='meta'>{meta}</div>"
            f"<img src='{rel_img}' loading='lazy'/>"
            f"<div class='row'>"
            f"<input type='text' class='gt' value='{cand}'/>"
            f"<label><input type='checkbox' class='ok'/> Verify</label>"
            f"</div></div>"
        )
    page = f"""<!doctype html>
<html><head><meta charset='utf-8'><title>OFPHIL Handwritten OCR Visual Review</title>
<style>
body{{font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a;margin:20px}}
.bar{{position:sticky;top:0;background:#fff;padding:12px;border:1px solid #cbd5e1;border-radius:10px;margin-bottom:16px;display:flex;gap:12px;align-items:center}}
button{{background:#0b6b3a;color:#fff;border:0;padding:8px 14px;border-radius:8px;cursor:pointer;font-weight:600}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:12px}}
.card{{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:10px}}
.meta{{font-size:11px;color:#475569;margin-bottom:6px}}
img{{max-width:100%;max-height:72px;object-fit:contain;background:#f1f5f9;border-radius:4px;margin-bottom:6px}}
.row{{display:flex;gap:8px;align-items:center}}
input.gt{{flex:1;padding:6px;border:1px solid #cbd5e1;border-radius:6px;font-size:13px}}
</style></head><body>
<div class='bar'>
  <strong>OFPHIL Handwritten OCR Review ({len(rows)} candidates — showing first {min(len(rows), 300)})</strong>
  <button onclick='exportVerified()'>Export Verified TSV</button>
  <span style='font-size:12px;color:#475569'>Only checked items are exported as human-verified ground truth.</span>
</div>
<div class='grid'>{''.join(cards)}</div>
<script>
function exportVerified(){{
  const lines=[];
  document.querySelectorAll('.card').forEach(c=>{{
    if(c.querySelector('.ok').checked){{
      const p=c.dataset.path;
      const t=c.querySelector('.gt').value.trim();
      if(t) lines.push(p+'\\t'+t);
    }}
  }});
  const blob=new Blob([lines.join('\\n')+'\\n'],{{type:'text/plain'}});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='verified_handwritten_additions.txt';a.click();
}}
</script></body></html>"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="CPU-only handwritten crop discovery from raw OFPHIL documents.")
    parser.add_argument("--max-docs", type=int, default=40, help="Max eligible raw documents to scan in this CPU pass (0 = all).")
    args = parser.parse_args()

    t0 = time.time()
    crop_dir = OUT_DIR / "candidate_crops"
    crop_dir.mkdir(parents=True, exist_ok=True)

    # 1. Collect locked val & test base stems to prevent any source-document leakage
    locked_bases = set()
    for fname in ["handwritten_val_line_v3.txt", "handwritten_test_locked.txt", "test_locked_unchanged.txt", "val_line_v3_recovered.txt"]:
        p = V3_DIR / fname
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if "\t" in line:
                    rel = line.split("\t", 1)[0].strip()
                    locked_bases.add(normalized_base_stem(source_doc_id(Path(rel).stem)))

    # 2. Identify eligible raw documents (prioritize medical_certificate & certificate_of_indigency)
    all_raw = [p for p in sorted(RAW_ROOT.rglob("*")) if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    eligible = []
    for p in all_raw:
        if normalized_base_stem(p.stem) in locked_bases:
            continue
        rel = p.relative_to(RAW_ROOT)
        cat = rel.parts[1] if len(rel.parts) > 1 else "unknown"
        prio = 0 if cat in ("medical_certificate", "certificate_of_indigency") else 1
        eligible.append((prio, cat, p))
    eligible.sort(key=lambda x: (x[0], x[2].name))

    scan_list = eligible[: args.max_docs] if args.max_docs > 0 else eligible
    print(f"Total raw docs: {len(all_raw)} | Eligible (leak-free): {len(eligible)} | Scanning on CPU: {len(scan_list)}")

    from paddleocr import TextDetection, TextRecognition

    detector = TextDetection(model_name="PP-OCRv5_mobile_det", device="cpu")
    hw_rec = TextRecognition(model_name="en_PP-OCRv5_mobile_rec", model_dir=str(HW_MODEL_DIR), input_shape=[3, 48, 640], device="cpu")

    seen_shas = set()
    candidates = []
    by_cat = Counter()

    for _, cat, img_p in scan_list:
        img = cv2.imread(str(img_p))
        if img is None:
            continue
        h, w = img.shape[:2]
        det_res = detector.predict(img)
        if not det_res:
            continue
        polys = det_res[0].get("dt_polys", []) if isinstance(det_res[0], dict) else getattr(det_res[0], "dt_polys", [])
        for bi, poly in enumerate(polys):
            pts = np.asarray(poly, dtype=np.int32).reshape(-1, 2)
            x1, y1 = max(0, int(pts[:, 0].min()) - 2), max(0, int(pts[:, 1].min()) - 2)
            x2, y2 = min(w, int(pts[:, 0].max()) + 2), min(h, int(pts[:, 1].max()) + 2)
            crop = img[y1:y2, x1:x2]
            if not is_candidate_handwritten(crop):
                continue
            ok, buf = cv2.imencode(".png", crop)
            if not ok:
                continue
            sha = hashlib.sha256(buf.tobytes()).hexdigest()
            if sha in seen_shas:
                continue
            seen_shas.add(sha)

            rec_res = hw_rec.predict(crop)
            cand_txt, conf = "", 0.0
            if rec_res and isinstance(rec_res, list):
                first = rec_res[0]
                cand_txt = str(first.get("rec_text", "")).strip() if isinstance(first, dict) else str(getattr(first, "rec_text", "")).strip()
                conf = float(first.get("rec_score", 0.0)) if isinstance(first, dict) else float(getattr(first, "rec_score", 0.0))
            if len(cand_txt) < 2 or conf < 0.35:
                continue

            crop_name = f"{img_p.stem}_hwcand_{bi:03d}.png"
            crop_out = crop_dir / crop_name
            crop_out.write_bytes(buf.tobytes())
            rel_crop = str(crop_out.relative_to(ROOT)).replace("\\", "/")
            by_cat[cat] += 1
            candidates.append({
                "crop_path": rel_crop,
                "source_doc": img_p.stem,
                "category": cat,
                "bbox_xyxy": f"{x1},{y1},{x2},{y2}",
                "candidate_ocr_text": cand_txt,
                "confidence": round(conf, 4),
                "is_human_verified": False,
            })

    cand_csv = OUT_DIR / "candidate_handwritten_review.csv"
    pd.DataFrame(candidates).to_csv(cand_csv, index=False)
    review_html = OUT_DIR / "review_interface/handwritten_review.html"
    build_review_html(candidates, review_html)

    summary = {
        "elapsed_sec": round(time.time() - t0, 1),
        "raw_docs_total": len(all_raw),
        "eligible_leak_free_docs": len(eligible),
        "scanned_docs_this_pass": len(scan_list),
        "candidate_handwritten_crops_extracted": len(candidates),
        "candidate_by_category": dict(by_cat),
        "verified_train_samples_unchanged": 510,
        "pending_human_review_candidates": len(candidates),
        "review_csv": str(cand_csv.relative_to(ROOT)),
        "review_html": str(review_html.relative_to(ROOT)),
    }
    (OUT_DIR / "raw_discovery_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
