# Pipeline 1 — Test Training Summary

**Date:** 2026-11-30

| Model | Dataset Status | Training Status | Epochs Completed | Best Validation Metric | Checkpoint |
|---|---|---|---:|---:|---|
| **ResNet-50** | READY (`570/123/132`) | COMPLETED (Experimental) | 8 | Val Macro-F1: `0.9724` (Acc: `0.9919`) | `experiments/checkpoints/pipeline_1/test_training/resnet50/best_model.pth` |
| **Mask R-CNN + ResNet-50-FPN** | READY (Detection Only) | SHORT EXPERIMENTAL RUN | 5 | Val Macro-F1@0.5: `0.5209` | `experiments/checkpoints/pipeline_1/test_training/maskrcnn/best_model.pth` |
| **PaddleOCR Detection** | BLOCKED (No det polygons / runner) | BLOCKED | 0 | N/A | N/A |
| **PaddleOCR Recognition** | BLOCKED (No standalone runner) | BLOCKED | 0 | N/A | N/A |
| **EdgeNeXt-XXS** | BLOCKED (`0` verified counterfeit IDs) | BLOCKED | 0 | N/A | N/A |
| **TruFor + NoisePrint++** | BLOCKED (`0` pixel masks / no decoder) | BLOCKED | 0 | N/A | N/A |
