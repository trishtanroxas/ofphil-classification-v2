# Pipeline 1 Training Execution Report

- **ResNet-50:** Existing checkpoint `models/phase_04/resnet50/best_model.pt` audited and preserved (no unnecessary retraining; historical 324-image run: Val Macro-F1 `0.8580`, Test Acc `0.8889`, Test Macro-F1 `0.8213`).
- **Mask R-CNN:** Existing checkpoint `models/phase_04/maskrcnn/maskrcnn_sig_stamp_best.pt` audited and preserved (weak rectangular box masks; Test `SIGNATURE` F1 `0.473`, `STAMP_OR_SEAL` F1 `0.200`).
- **EdgeNeXt-XXS:** Training safely **BLOCKED** by `train_edgenext.py` gate (`verified_authentic=22`, `verified_counterfeit=0`, `min_required_per_class=10`).
- **TruFor:** Fine-tuning **BLOCKED** (0 pixel-level manipulation masks); official 268.46 MB checkpoint verified and integrated `NoisePrint++` inference verified on CUDA.
- **PaddleOCR Det/Rec:** Fine-tuning **BLOCKED** (no standalone PaddleOCR training script in repo; `config.yaml` and `rec_gt_*.txt` manifests preserved).
