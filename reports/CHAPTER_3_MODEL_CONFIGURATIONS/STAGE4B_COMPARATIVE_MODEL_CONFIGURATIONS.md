# Stage 4B V3 — Comparative Model Configurations (ResNet-50 & InceptionV3)

Both comparative architectures were trained on the **exact same** unified grouped split (`n_test=288`, `0` group overlap), `epochs=30`, `batch_size=12`, `lr=0.00015`, `freeze_epochs=2`, `warmup_epochs=2`, `patience=30`, class-weighted `CrossEntropyLoss(label_smoothing=0.05)`, `AMP=True`, `seed=42`.

| Architecture | Input Size | Best Epoch | Val F1 | Val Thr | Locked Test Acc | Locked Test F1 | Locked Test ROC-AUC |
|---|---|---|---|---|---|---|---|
| **EfficientNetV2-S** *(Primary)* | `288 × 288` | `14` | `0.8932` | `0.31` | `90.97%` | `90.71%` | `0.9620` |
| **ResNet-50** *(Comparator)* | `288 × 288` | `18` | `0.8581` | `0.33` | `90.62%` | `90.78%` | `0.9581` |
| **InceptionV3** *(Comparator)* | `299 × 299` | `10` | `0.8435` | `0.46` | `85.42%` | `84.67%` | `0.9311` |

> **Mandatory Disclosure:** All three models were evaluated on the V3 dataset containing `20.15%` non-element printed-text crops; results are preliminary experimental benchmarks only.
