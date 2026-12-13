# Stage 4B V3 — Controlled Azure Deployment Report

- **Service Module:** `backend/app/services/stage4b_element_manipulation_service.py`
- **Feature Flag:** `ENABLE_STAGE4B_EXPERIMENTAL=false` (default off; enable only for authorized reviewers).
- **Azure Rollout Commands (Manual Execution):**
```powershell
# 1. Backup current backend service on Azure & create experimental model dir
ssh -i "$HOME\Downloads\ofphil-server_key.pem" azureuser@20.211.89.16 "mkdir -p /opt/ofphil/models/pipeline_1/stage_04b_experimental"
# 2. Upload frozen V3 checkpoint (~82 MB) & service file via SCP
scp -i "$HOME\Downloads\ofphil-server_key.pem" experiments\stage_4b_element_manipulation\v3\runs_v3\all_efficientnet_v2_s_seed42\best.pt azureuser@20.211.89.16:/opt/ofphil/models/pipeline_1/stage_04b_experimental/stage4b_v3_effnetv2s_best.pt
scp -i "$HOME\Downloads\ofphil-server_key.pem" backend\app\services\stage4b_element_manipulation_service.py azureuser@20.211.89.16:/opt/ofphil/backend/app/services/
# 3. Enable in /opt/ofphil/.env & restart backend
ssh -i "$HOME\Downloads\ofphil-server_key.pem" azureuser@20.211.89.16 "grep -q ENABLE_STAGE4B_EXPERIMENTAL /opt/ofphil/.env || printf '\nENABLE_STAGE4B_EXPERIMENTAL=true\nSTAGE4B_MODEL_PATH=/opt/ofphil/models/pipeline_1/stage_04b_experimental/stage4b_v3_effnetv2s_best.pt\n' >> /opt/ofphil/.env; sudo systemctl restart ofphil-backend && sleep 2 && curl -sf http://127.0.0.1:8000/api/v1/health"
```
