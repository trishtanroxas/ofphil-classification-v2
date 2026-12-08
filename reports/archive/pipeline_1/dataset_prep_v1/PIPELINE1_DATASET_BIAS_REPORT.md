# Pipeline 1 — Dataset Bias & Acquisition-Domain Report

- **Authentic vs. Synthetic Acquisition Gap**: Authentic documents are high-resolution smartphone/scanner captures (`EXIF present`), whereas `fake/*` specimens are software-rendered (`0% EXIF`, lower native resolution, higher HSV saturation).
- **Impact on Stage 1 (Document Classification)**: Acceptable when evaluated separately on Authentic-only (`PHYSICAL_OR_SCAN`) vs. Synthetic cohorts, with domain augmentations.
- **Impact on Stage 4A / 4B (Authenticity Detection)**: Causes global rendering shortcuts (`ROC-AUC=1.0000` on outer document rings). **Stage 4A and Stage 4B remain ON HOLD** as experimental synthetic-benchmark baselines until matched-acquisition paired manipulations are collected.
