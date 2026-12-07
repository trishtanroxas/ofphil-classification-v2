# TrOCR GPU Monitoring Report

- **Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (`4,096 MB` dedicated VRAM), Python `3.12.10`, PyTorch `2.5.1+cu121`.
- **Monitoring Implemented (`get_gpu_memory_snapshot()`):** Captures `dedicated_vram_total_mb`, `dedicated_vram_free_mb`, `pytorch_peak_allocated_mb`, `pytorch_peak_reserved_mb`, `exceeded_dedicated_vram`, `batch_size`, and `oom_events` (with safe `torch.cuda.OutOfMemoryError` catch + `empty_cache()` recovery).
- **Note:** Zero PyTorch memory counters during `--dry-run` reflect only that no model tensors were allocated yet, not lack of GPU availability.
