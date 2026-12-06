import json
import time
from pathlib import Path
import torch
from ultralytics import YOLO

ROOT = Path(r"c:\Users\ASUS TUF\Desktop\Project in Program\Thesis Project\ofphil-classification-v2")
DATA_YAML = ROOT / "data/processed/pipeline1_final_v2/stage3_yolov8s_seg/yolov8s_seg.yaml"
PROJECT_DIR = ROOT / "models/pipeline_1/stage_03_element_localization/yolo"
RUN_NAME = "yolov8s_seg_v1"

torch.cuda.reset_peak_memory_stats()
t0 = time.perf_counter()

model = YOLO("yolov8s-seg.pt")
results = model.train(
    data=str(DATA_YAML),
    epochs=80,
    imgsz=640,
    batch=2,
    optimizer="AdamW",
    lr0=0.001,
    weight_decay=0.0005,
    patience=15,
    cos_lr=True,
    amp=True,
    seed=42,
    workers=0,
    mosaic=0.0,
    mixup=0.0,
    fliplr=0.0,
    flipud=0.0,
    degrees=5.0,
    translate=0.05,
    scale=0.15,
    project=str(PROJECT_DIR),
    name=RUN_NAME,
    exist_ok=True,
    plots=True,
)

elapsed_s = round(time.perf_counter() - t0, 2)
peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
summary = {
    "elapsed_s": elapsed_s,
    "peak_vram_mb": peak_mb,
    "save_dir": str(PROJECT_DIR / RUN_NAME),
}
(PROJECT_DIR / RUN_NAME / "training_runtime_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("TRAINING_COMPLETE:", json.dumps(summary))
