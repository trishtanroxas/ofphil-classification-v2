import pandas as pd
from pathlib import Path

gt_dir = Path("data/interim/document_processing/ground_truth_annotations")
df_det = pd.read_csv(gt_dir / "text_detection_annotations.csv")
df_ocr = pd.read_csv(gt_dir / "ocr_transcription_annotations.csv")

for kw in ["October", "April", "Quezon City", "alapan"]:
    m = df_ocr[df_ocr["ground_truth_transcription"].astype(str).str.contains(kw, case=False, na=False)]
    ind_m = m[m["relative_path"].astype(str).str.lower().str.contains("certificate_of_indigency")]
    print(f"\n--- Keyword: {kw} ({len(ind_m)} indigency rows) ---")
    for _, r in ind_m.head(12).iterrows():
        print(f"  {r['file_name']} box={r['box_id']} {r['label_name']}: {repr(r['ground_truth_transcription'])}")

# Check DET vs OCR join integrity on authentic/certificate_of_indigency
ind_det = df_det[df_det["relative_path"].astype(str).str.lower().str.contains("authentic") & df_det["relative_path"].astype(str).str.lower().str.contains("certificate_of_indigency")]
ind_ocr = df_ocr[df_ocr["relative_path"].astype(str).str.lower().str.contains("authentic") & df_ocr["relative_path"].astype(str).str.lower().str.contains("certificate_of_indigency")]

det_keys = set(zip(ind_det["file_name"].astype(str), ind_det["box_id"].astype(int)))
ocr_keys = set(zip(ind_ocr["file_name"].astype(str), ind_ocr["box_id"].astype(int)))
print(f"\nDET indigency rows: {len(ind_det)}, unique (file,box_id): {len(det_keys)}")
print(f"OCR indigency rows: {len(ind_ocr)}, unique (file,box_id): {len(ocr_keys)}")
print(f"In DET but not OCR: {len(det_keys - ocr_keys)}")
print(f"In OCR but not DET: {len(ocr_keys - det_keys)}")

# Check label_name mismatches between DET and OCR for same (file_name, box_id)
m_join = ind_det.merge(ind_ocr, on=["file_name", "box_id"], suffixes=("_det", "_ocr"))
lbl_diff = m_join[m_join["label_name_det"].astype(str) != m_join["label_name_ocr"].astype(str)]
print(f"Label mismatches between DET and OCR on same (file,box_id): {len(lbl_diff)}")
for _, r in lbl_diff.head(10).iterrows():
    print(f"  {r['file_name']} box={r['box_id']} DET={r['label_name_det']} vs OCR={r['label_name_ocr']} GT={repr(r['ground_truth_transcription'])}")
