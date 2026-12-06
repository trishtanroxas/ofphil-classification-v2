# Pipeline 2 — GPU Training Feasibility Report (Qwen3-4B-Instruct-2507 SFT + LoRA/QLoRA)

**Date:** 2026-12-01  
**Local Hardware Inspected:** NVIDIA GeForce RTX 3050 Laptop GPU (`4.00 GB` dedicated VRAM), `139.95 GB` free disk, `torch 2.5.1+cu121`, `transformers 4.57.6`.  
**Missing Local SFT Packages:** `peft`, `trl`, `bitsandbytes`, `accelerate`, `datasets` are **not installed** in `venv312`.

---

## 1. Memory Feasibility Analysis (`Qwen3-4B-Instruct-2507`, ~4.0B params)

| Mode | Base Weights | LoRA + Optimizer | Activations (`seq_len=1024`, grad ckpt, BS=1) | Windows Display Overhead | Estimated Peak VRAM | Fits RTX 3050 4 GB? |
|---|---:|---:|---:|---:|---:|---|
| **FP16/BF16 LoRA** | `~8.0 GB` | `~0.5 GB` | `~1.5 GB` | `~0.6 GB` | **`~10.6 GB`** | **NO (OOM)** |
| **4-bit NF4 QLoRA (`paged_adamw_8bit`)** | `~2.6 GB` | `~0.4 GB` | `~1.3–1.8 GB` | `~0.6 GB` | **`~4.9–5.4 GB`** | **NO (Exceeds 4.0 GB)** |

## 2. Feasibility Verdict
- **Local RTX 3050 4 GB Laptop GPU:** **`NO-GO` for SFT + LoRA/QLoRA training.** Attempting to train locally will fail with CUDA OOM or suffer severe PCIe CPU-offload thrashing.
- **Recommended Training Hardware:** External cloud GPU with **`>= 16 GB` VRAM** (e.g., **Google Colab T4 16 GB**, **Kaggle T4/P100 16 GB**, or **L4 24 GB**), using `qwen3_sft_lora_config.yaml`.
- **Local Deployment After External Training:** Once trained externally, the LoRA adapter (`~100–150 MB`) can be merged and exported to GGUF (`Q4_K_M`, `~2.5 GB`) for fast local **Ollama** inference on the RTX 3050 4 GB GPU.
