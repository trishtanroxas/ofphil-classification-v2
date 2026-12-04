# Stage 4 — Independent EfficientNetV2-S Design (4A & 4B)

- **Separation:** Stage 4A (`stage4a_efficientnetv2s_id.yaml`) and Stage 4B (`stage4b_efficientnetv2s_documents.yaml`) use separate classes, datasets, configs, training scripts, evaluation scripts, and checkpoint directories.
- **Forensic Preprocessing Ablation (`forensic_preprocessing.py`):**
  - Primary baseline: `rgb` (3 channels).
  - Controlled ablations: `rgb_ela` (4 ch), `rgb_noiseprint` (4 ch), `rgb_combined` (5 ch) with safe Conv1 channel adaptation that preserves pretrained RGB filters.
- **Grad-CAM (`gradcam.py`):** Hooks `net.features[-1]` to produce class-discriminative heatmaps and overlays. Explicitly documented as explainability only, never ground-truth forgery localization.
