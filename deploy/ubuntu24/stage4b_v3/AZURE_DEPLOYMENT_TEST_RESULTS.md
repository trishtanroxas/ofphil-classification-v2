# Azure Deployment Smoke Test Checklist

- **Status:** `READY_FOR_MANUAL_SCP_ROLLOUT` (local CPU integration tests passed; awaiting user's manual SCP rollout to `20.211.89.16`).
- **Post-Deploy Smoke Check:** `curl -sf http://127.0.0.1:8000/api/v1/health` and `sudo journalctl -u ofphil-backend -n 20 --no-pager`.
