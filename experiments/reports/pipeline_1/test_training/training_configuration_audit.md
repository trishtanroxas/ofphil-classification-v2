# Pipeline 1 — Training Configuration Audit

**Date:** 2026-11-30

- **ResNet-50 (`experiments/checkpoints/pipeline_1/test_training/resnet50/training_config.yaml`):**
  - Epochs: `8` · Batch size: `16` · Optimizer: `AdamW` · LR: `0.0002` · WD: `0.0001` · Loss: Class-weighted CrossEntropy · Early stopping patience: `3` · Best metric: `val_macro_f1` · Seed: `42` · AMP: `True`.
- **Mask R-CNN + ResNet-50-FPN (`experiments/checkpoints/pipeline_1/test_training/maskrcnn/training_config.yaml`):**
  - Short Experimental Run Epochs: `5` (Reference full config: `30`) · Batch size: `1` · Optimizer: `SGD` · LR: `0.0025` · Momentum: `0.9` · WD: `0.0001` · Max dim: `800` · Seed: `42` · EXIF-aware loading: `PIL.ImageOps.exif_transpose()`.
