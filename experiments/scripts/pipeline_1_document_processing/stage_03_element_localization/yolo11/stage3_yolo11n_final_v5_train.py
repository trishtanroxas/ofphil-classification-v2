"""
OFPHIL — Pipeline 1 Stage 3: train YOLO11n final V5 (3 classes: SIGNATURE, SEAL_OR_STAMP, LOGO).

Dataset: data/processed/pipeline1_final_v5/stage3_yolo11n (built by
dataset_preparation/prepare_yolo11n_final_v5.py: V4 split + train-only zoomed seal crops).
Output:  models/pipeline_1/stage_03_element_localization/yolo/yolo11n_final_v5  (exist_ok=False:
never overwrites an existing run, e.g. yolo11n_final_v3 / v4).

Run with venv_cuda (GTX 1050 Ti, 4 GB):  venv_cuda/Scripts/python.exe <this file> [imgsz]
Run it from a scratch directory: Ultralytics downloads yolo11n.pt into the cwd.
"""
import sys
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[5]


def main() -> None:
    imgsz = int(sys.argv[1]) if len(sys.argv) > 1 else 1280
    YOLO("yolo11n.pt").train(
        data=str(ROOT / "data/processed/pipeline1_final_v5/stage3_yolo11n/yolo11n_final_v5.yaml"),
        project=str(ROOT / "models/pipeline_1/stage_03_element_localization/yolo"), name="yolo11n_final_v5", exist_ok=False,
        imgsz=imgsz, batch=2, epochs=150, patience=20, device=0, workers=2, amp=True, seed=2027, deterministic=False,
        optimizer="AdamW", lr0=0.001, lrf=0.01, cos_lr=True, warmup_epochs=3, weight_decay=0.0005,
        # small signatures / faint seals: higher resolution + moderate mosaic and scale jitter,
        # stronger saturation/value jitter (faded ink, photocopies); no flips (text orientation).
        mosaic=0.5, close_mosaic=15, mixup=0.0, copy_paste=0.0,
        scale=0.3, translate=0.1, degrees=5.0, shear=0.0, perspective=0.0005,
        fliplr=0.0, flipud=0.0, hsv_h=0.015, hsv_s=0.3, hsv_v=0.3,
        erasing=0.0, plots=True, verbose=True,
    )


if __name__ == "__main__":
    main()
