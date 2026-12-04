# EfficientNetV2-S GPU Feasibility Report (RTX 3050 4 GB VRAM)

**Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.0 GB` VRAM), PyTorch `2.5.1+cu121`, Torchvision `0.20.1+cu121`.

| Benchmark Configuration | Output Shape | Forward+Backward+Step Time | Peak VRAM | Result |
|---|---|---:|---:|---|
| `efficientnet_v2_s`, `BS=2`, `384x384`, `AMP=True`, `AdamW` | `[2, 2]` | `1,148.4 ms` | **`578.56 MB`** | **FEASIBLE** (>3.4 GB headroom) |

- Gradient accumulation (`grad_accum_steps=4` -> effective batch size 8) and OOM fallback (`BS=1`) are supported in both Stage 4A and Stage 4B training scripts.
