# Pipeline 1 Training Configuration Audit

All configurations centralized in `experiments/configs/pipeline_1/pipeline_1_config.yaml`:

| Stage / Model | Optimizer | LR | Batch Size | Epochs | Checkpoint | Status |
|---|---|---:|---:|---:|---|---|
| **ResNet-50** | AdamW | 0.0002 | 16 | 8 | `models/phase_04/resnet50/best_model.pt` | `TRAINED_AND_EVALUATED` |
| **PaddleOCR Det/Rec** | Official PP-OCRv6 | Official (`5e-5` rec) | 2 det / 16 rec | 75 (target) | `models/phase_04/paddleocr_recognition/config.yaml` | `CONFIGURED` |
| **Mask R-CNN** | AdamW (existing) / SGD `0.0025` (target) | 0.0001 / 0.0025 | 2 / 1 | 30 (target) | `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` | `TRAINED_AND_EVALUATED` |
| **EdgeNeXt-XXS** | AdamW (`wd=0.05`) | 0.0001 | 8 | 40 | Pending verified data | `BLOCKED` |
| **TruFor (NoisePrint++)** | Official TruFor | Official TruFor | 1 | 20 (target) | `models/phase_04/trufor/trufor.pth.tar` (268.46 MB) | `CONFIGURED` / `BLOCKED` (0 masks) |
