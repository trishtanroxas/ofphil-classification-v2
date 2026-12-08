# Pipeline 1 — Test Training Execution Report

**Date:** 2026-11-30 · **GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM) · **Framework:** `torch==2.5.1+cu121, torchvision==0.20.1+cu121`

## Executed Models (Sequential GPU Runs — Zero OOM)
1. **ResNet-50 (5-Class Document Classification):** `COMPLETED_CONFIGURED_TRAINING` (`8/8` epochs, early stopping at epoch 8, best epoch `5`, runtime `368.72s`, peak VRAM `1040.22 MB`).
2. **Mask R-CNN + ResNet-50-FPN (Signature & Stamp Detection):** `SHORT_EXPERIMENTAL_DETECTION_RUN` (`5/5` epochs vs 30-epoch full reference, best epoch `3`, runtime `557.2s`, peak VRAM `1663.61 MB`). Weak rectangular box-derived masks disclosed; pixel-accurate Mask AP not claimed.

## Blocked Models (Not Trained)
3. **PaddleOCR Detection:** `BLOCKED` — no official standalone PaddleOCR detection training script present in repo; existing 15,043/3,536/2,778 manifests are recognition text crops, not detection polygon manifests.
4. **PaddleOCR Recognition:** `BLOCKED` — no official standalone PaddleOCR recognition training runner configured in repo.
5. **EdgeNeXt-XXS:** `BLOCKED — INSUFFICIENT VERIFIED COUNTERFEIT DATA` (`train_edgenext.py` safety gate: `verified_authentic_count=230`, `verified_counterfeit_count=0`, min required `>= 10` per class).
6. **TruFor + NoisePrint++:** `BLOCKED — FULL DECODER OR REQUIRED ANNOTATIONS UNAVAILABLE` (`0` pixel-level manipulation masks on disk; full GRIP-UNINA decoder not integrated).
