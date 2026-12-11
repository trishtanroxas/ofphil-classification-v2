# Rollback script for OFPHIL repository cleanup (2026-12-11)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path (Split-Path 'mobile_sam.pt') | Out-Null
Move-Item -Path 'models/pretrained/mobile_sam.pt' -Destination 'mobile_sam.pt'
New-Item -ItemType Directory -Force -Path (Split-Path 'notebooks/ofphil_yolo11s_seg_v5_colab.ipynb') | Out-Null
Move-Item -Path 'notebooks/colab/ofphil_yolo11s_seg_v5_colab.ipynb' -Destination 'notebooks/ofphil_yolo11s_seg_v5_colab.ipynb'
New-Item -ItemType Directory -Force -Path (Split-Path 'runs/segment/runs/segment/cpu_val_check_v4') | Out-Null
Move-Item -Path 'reports/pipeline_1/stage_03_element_localization/cpu_val_check_v4' -Destination 'runs/segment/runs/segment/cpu_val_check_v4'
New-Item -ItemType Directory -Force -Path (Split-Path 'data/raw/yolo_supplementary') | Out-Null
Move-Item -Path 'data/raw/supplementary/yolo' -Destination 'data/raw/yolo_supplementary'
