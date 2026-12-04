from pathlib import Path
import cv2
import numpy as np
import pandas as pd

doc_dir = Path("data/raw/supporting document")
gt_dir = Path("data/interim/document_processing/ground_truth_annotations")
audit_dir = gt_dir / "audit_reports"
out_dir = audit_dir / "comparison_previews"
out_dir.mkdir(parents=True, exist_ok=True)

img_map = {
    p.name: p
    for p in sorted(doc_dir.rglob("*"))
    if p.is_file()
    and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    and "authentic" in str(p).lower()
    and "certificate_of_indigency" in str(p).lower()
}
df_det = pd.read_csv(gt_dir / "text_detection_annotations.csv")
det_map = {(str(r["file_name"]), int(r["box_id"])): r for _, r in df_det.iterrows()}
df_rev = pd.read_csv(audit_dir / "INDIGENCY_REMAINING_MANUAL_REVIEW.csv")
print("Total remaining review rows:", len(df_rev))

loaded = {}
items = []
for idx, r in df_rev.iterrows():
    fn = str(r["file_name"])
    bid = int(r["box_id"])
    drow = det_map.get((fn, bid))
    if drow is None or fn not in img_map:
        continue
    if fn not in loaded:
        loaded[fn] = cv2.imread(str(img_map[fn]))
    img = loaded[fn]
    ih, iw = img.shape[:2]
    x, y = max(0, int(drow["bbox_x"])), max(0, int(drow["bbox_y"]))
    x2, y2 = min(iw, x + max(1, int(drow["bbox_width"]))), min(ih, y + max(1, int(drow["bbox_height"])))
    crop = img[y:y2, x:x2]
    items.append({
        "num": idx + 1,
        "file_name": fn,
        "box_id": bid,
        "label": str(r["label_name"]),
        "issue": str(r["issue_type"]),
        "gt": "" if pd.isna(r["transcription"]) else str(r["transcription"]),
        "reason": str(r["reason"]),
        "crop": crop,
    })

for s_idx in range(0, len(items), 18):
    chunk = items[s_idx : s_idx + 18]
    row_h, sheet_w = 82, 1180
    sheet = np.full((row_h * len(chunk) + 10, sheet_w, 3), 248, dtype=np.uint8)
    for i, it in enumerate(chunk):
        y0 = i * row_h + 5
        crop = it["crop"]
        ch, cw = crop.shape[:2]
        scale = min(380.0 / max(1, cw), (row_h - 12) / max(1, ch))
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        sheet[y0 : y0 + nh, 10 : 10 + nw] = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
        cv2.rectangle(sheet, (10, y0), (10 + nw, y0 + nh), (170, 170, 170), 1)
        t1 = f"#{it['num']} {it['file_name']} [b{it['box_id']}] {it['label']} ({it['issue']})"
        t2 = f"GT: {it['gt'][:95]}"
        t3 = it["reason"][:105]
        cv2.putText(sheet, t1, (400, y0 + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (30, 30, 120), 1, cv2.LINE_AA)
        cv2.putText(sheet, t2, (400, y0 + 42), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 30, 30), 1, cv2.LINE_AA)
        cv2.putText(sheet, t3, (400, y0 + 65), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (20, 110, 20), 1, cv2.LINE_AA)
        cv2.line(sheet, (0, y0 + row_h - 3), (sheet_w, y0 + row_h - 3), (220, 220, 220), 1)
    out_p = out_dir / f"review_sheet_{s_idx // 18 + 1}.png"
    cv2.imwrite(str(out_p), sheet)
    print("Saved:", out_p)
