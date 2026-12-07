# OFPHIL Pipeline 1 — Final Readiness Audit

**Date:** 2026-11-30  
**Automated Unit Tests (`tests/test_pipeline1_final_architecture.py`):** **`17 passed` in `9.69s`**  
**Launcher (`run_training.py`):** Verified `--list` and `--dry-run` across all stages including `trocr_printed` and `trocr_handwritten`.

---

## Final Status Classifications

| Component | Final Status | Main Reason |
|---|---|---|
| **Stage 4B (EfficientNetV2-S Supporting Docs)** | **`CLEAN_WITH_LIMITATIONS`** | `0` SHA-256 / `dHash<=4` leakage; `100%` val accuracy holds under JPEG/resolution/EXIF matching, but Exp A (white padding) drops to `32.86%`, proving framing/background acquisition sensitivity. |
| **TrOCR Printed (`microsoft/trocr-base-printed`)** | **`CLEAN_WITH_LIMITATIONS`** | Integrated into notebook, CLI scripts, YAML, and `run_training.py`; `lr=5e-6` + warmup resolved repetition (`33.25%` baseline/post-1-ep), but `5,104.3 MB` peak memory exceeds `4,095.5 MB` dedicated VRAM (~1.0 GB shared memory spillover). |
| **TrOCR Handwritten (`microsoft/trocr-base-handwritten`)** | **`CLEAN_WITH_LIMITATIONS`** | Independent pipeline integrated & verified (`28.84%` baseline → `26.05%` after 1 ep, `0` empty preds); same ~1.0 GB shared GPU memory spillover note. |
| **Stage 2A (Text Detection)** | **`BLOCKED`** | `0` full-page detection polygon annotations on disk. |
| **Entire Pipeline 1** | **`PARTIALLY_READY`** | Stages 1, 3, 4A, 4B, 5, 6, and TrOCR Printed/Handwritten are implemented, tested (`17/17`), and smoke-verified; Stage 2A Detection remains `BLOCKED`, and Stage 4A/4B modality gaps + TrOCR shared-VRAM usage are documented limitations. |
""",Overwrite:true,Path: