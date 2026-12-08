# Pipeline 1 Model Evaluation Report

- **ResNet-50 (CUDA Inference Verified):** `ind_p_001.jpeg` → `certificate_of_indigency` (`0.9688`).
- **Mask R-CNN (CUDA Inference Verified):** `ind_p_001.jpeg` → 3 `SIGNATURE` (`0.8672`, `0.6066`, `0.5940`) + 1 `STAMP_OR_SEAL` (`0.4716`).
- **TruFor / Integrated NoisePrint++ (CUDA Inference Verified):** `ind_p_001.jpeg` → `512x384` residual (`mean=-0.069644`, `std=0.122845`), heatmap saved to `experiments/reports/evaluation/trufor_heatmaps/ind_p_001_noiseprint_heatmap.png`.
- **Supporting Forensics (Verified):** All deterministic checks (`resolution`, `metadata`, `ela`, `noise`, `chromatic`, `edge`, `copy_move`) passed on `ind_p_001.jpeg`.
- **Stage 6 Aggregation (Verified):** `run_pipeline_1.py` & `weighted_aggregator.py` tested end-to-end with dynamic weight re-normalization and document validation gates.
- **Pipeline 3 Active Ensemble (OOF n=95, Held-Out Test Untouched):** CatBoost Brier `0.051431`, EBM Brier `0.065413`, Equal Soft Voting Ensemble (CatBoost + EBM) Brier `0.052419` (ROC-AUC `0.9543`).
