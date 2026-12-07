# EfficientNetV2-S Runtime Verification
- Stage 4A & 4B loaded with `strict=True`, `nn.Linear(1280, 1)` + `sigmoid`, 384x384 ImageNet norm.
- Stage 4A: auth `0.2196` vs fake `0.8192`.
- Stage 4B: auth `0.3084` vs fake `0.9498`.
