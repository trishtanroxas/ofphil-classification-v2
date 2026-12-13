# Stage 4B V3 — Instant Rollback Guide

1. **Instant Feature-Flag Disable (Zero Downtime Risk, ~3 seconds):**
```bash
sed -i 's/ENABLE_STAGE4B_EXPERIMENTAL=true/ENABLE_STAGE4B_EXPERIMENTAL=false/' /opt/ofphil/.env && sudo systemctl restart ofphil-backend
```
2. **Full File Removal (Optional):**
```bash
rm -f /opt/ofphil/models/pipeline_1/stage_04b_experimental/stage4b_v3_effnetv2s_best.pt /opt/ofphil/backend/app/services/stage4b_element_manipulation_service.py
sudo systemctl restart ofphil-backend
```
