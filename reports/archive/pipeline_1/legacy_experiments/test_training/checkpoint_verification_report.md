# Pipeline 1 — Checkpoint Verification Report

**Date:** 2026-11-30

## 1. ResNet-50 (`experiments/checkpoints/pipeline_1/test_training/resnet50/best_model.pth`)
- **Size:** `94,391,934` bytes
- **SHA-256:** `401e0f5d3e5a84ac2ea165ce688dae6a09ec6d9972d8b00d20bde1cb2ef64c5b`
- **Missing / Unexpected Keys:** `[]` / `[]`
- **CUDA Verified:** `True` · **Peak VRAM:** `1040.22 MB`
- **Validation Sample Inference:** predicted `certificate_of_indigency` (`conf=0.9986`), true `certificate_of_indigency`

## 2. Mask R-CNN (`experiments/checkpoints/pipeline_1/test_training/maskrcnn/best_model.pth`)
- **Size:** `176,247,857` bytes
- **SHA-256:** `49e83018b1c26bf065dc21ebfc90d2cb4ef35bce9f2ebe30d860889741ff8449`
- **Missing / Unexpected Keys:** `[]` / `[]`
- **CUDA Verified:** `True` · **Peak VRAM:** `1663.61 MB`
- **Validation Sample Inference:** `3` detection(s) with score `>= 0.50`
