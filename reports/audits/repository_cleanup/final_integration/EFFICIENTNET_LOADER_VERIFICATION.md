# EfficientNetV2-S Stage 4A & 4B Loader Verification

- **Root Cause Resolved:** Both checkpoints use `torchvision.models.efficientnet_v2_s` with a 1-logit binary classifier head (`nn.Linear(1280, 1)`) + `torch.sigmoid()`, loaded with `strict=True` in `backend/app/services/efficientnet_stage4_loader.py`.
- **Stage 4A (Gov ID):** Authentic `umid_a_001.jpg` → `p_manip=0.2196` | Synthetic `umid_f_002.jpg` → `p_manip=0.8192`.
- **Stage 4B (Supporting Docs):** Authentic `ind_a_001.jpeg` → `p_manip=0.3084` | Synthetic `med_f_031.png` → `p_manip=0.9498`.
