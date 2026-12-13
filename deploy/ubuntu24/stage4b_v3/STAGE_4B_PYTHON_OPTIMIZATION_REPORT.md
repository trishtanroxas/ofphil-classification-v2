# Stage 4B V3 — Python-Based Inference Optimization Report

- **Pre-Inference Gates:** Invalid/degenerate bbox, `< 20px` tiny crop, blur `< 12.0`, blank/low-contrast `< 6.0`, unsupported category, and IoU `> 0.85` duplicate suppression.
- **Inference Optimizations:** Singleton model loading, `torch.inference_mode()`, `OMP_NUM_THREADS=2` CPU thread pinning, and **batched tensor inference** (`638.85 ms` sequential → **`512.55 ms`** batched for 4 elements on CPU).
- **Post-Inference Advisory Mapping:** `No manipulation detected`, `Potential manipulation detected`, `Inconclusive` (`|score - 0.31| <= 0.05` or `yolo_conf < 0.40`), `Unable to assess`.
- **Research Caveat Preserved:** Preliminary V3 metrics (`90.97%` EfficientNetV2-S, `90.62%` ResNet-50, `85.42%` InceptionV3) reflect known V3 dataset semantic contamination; Stage 4B outputs remain strictly advisory.
