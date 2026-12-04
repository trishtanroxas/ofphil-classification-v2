import shutil
import sys
from datetime import datetime
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
from app.services import annotator_service as svc

gt_dir = PROJECT_ROOT / "data" / "interim" / "document_processing" / "ground_truth_annotations"
backup_dir = gt_dir / "backups"
snap_dir = backup_dir / f"snapshot_before_recovery_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
snap_dir.mkdir(parents=True, exist_ok=True)
for fn in ["text_detection_annotations.csv", "ocr_transcription_annotations.csv"]:
    shutil.copy2(gt_dir / fn, snap_dir / fn)
print("Snapshot created at:", snap_dir)

baks = sorted(backup_dir.glob("text_detection_annotations*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
print("\nRecent detection CSV backups:")
for b in baks[:12]:
    try:
        df = pd.read_csv(b)
        cnt24 = len(df[df["file_name"].astype(str) == "ind_p_024.jpeg"])
        ind_cnt = len(df[df["relative_path"].astype(str).str.lower().str.contains("authentic") & df["relative_path"].astype(str).str.lower().str.contains("certificate_of_indigency")])
        print(f"  {b.name}: total={len(df)}, indigency={ind_cnt}, ind_p_024.jpeg={cnt24}")
    except Exception as e:
        print(f"  {b.name}: ERROR {e}")

df_cur = pd.read_csv(gt_dir / "text_detection_annotations.csv")
df_ocr = pd.read_csv(gt_dir / "ocr_transcription_annotations.csv")
cur24 = df_cur[df_cur["file_name"].astype(str) == "ind_p_024.jpeg"]
ocr24 = df_ocr[df_ocr["file_name"].astype(str) == "ind_p_024.jpeg"]
print(f"\nCurrent DET CSV: total={len(df_cur)}, ind_p_024.jpeg={len(cur24)}")
print(f"Current OCR CSV: total={len(df_ocr)}, ind_p_024.jpeg={len(ocr24)}")

loaded24 = svc.get_boxes("ind_p_024.jpeg")
print(f"svc.get_boxes('ind_p_024.jpeg'): {len(loaded24['boxes'])} boxes")
for b in loaded24["boxes"][:10]:
    print(" ", b.get("label"), b.get("box_type"), (b.get("x"), b.get("y"), b.get("w"), b.get("h")), repr(b.get("text", "")[:35]))
