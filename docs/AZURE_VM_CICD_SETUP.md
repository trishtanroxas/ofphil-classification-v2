# OFPHIL Azure Ubuntu VM — Minimal GitHub Actions CI/CD Setup

## 1. Generate Dedicated Ed25519 Deploy Key (on Azure VM)
```bash
ssh-keygen -t ed25519 -C "github-actions-ofphil-deploy" -f ~/.ssh/ofphil_gh_deploy -N ""
cat ~/.ssh/ofphil_gh_deploy.pub >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
cat ~/.ssh/ofphil_gh_deploy   # Copy this private key into GitHub Secret AZURE_VM_SSH_KEY
```

## 2. Allow Passwordless Restart of ONLY OFPHIL Services (on Azure VM)
```bash
echo "$(whoami) ALL=(ALL) NOPASSWD: /bin/systemctl restart ofphil-backend, /bin/systemctl restart ofphil-frontend, /bin/systemctl is-active --quiet ofphil-backend, /bin/systemctl is-active --quiet ofphil-frontend" | sudo tee /etc/sudoers.d/ofphil-deploy
sudo chmod 440 /etc/sudoers.d/ofphil-deploy
```

## 3. Add GitHub Repository Secrets
In your private deployment repository (**Settings → Secrets and variables → Actions**):
- `AZURE_VM_HOST`: Public IP or DNS name of the Azure Ubuntu VM
- `AZURE_VM_USER`: Ubuntu SSH username (e.g., `azureuser`)
- `AZURE_VM_SSH_KEY`: Private key from Step 1
- `AZURE_VM_APP_DIR` *(optional, default `/opt/ofphil`)*: Repo path on the VM
- `AZURE_VM_PORT` *(optional, default `22`)*: SSH port allowed by Azure NSG

## 4. Deploy
Push approved code changes to `main` or `deploy` (or trigger **Actions → Deploy OFPHIL to Azure Ubuntu VM → Run workflow**).
- Untracked runtime data (`models/`, `storage/`, `backend/storage/`, `*.db`, `.env`, `frontend/.env.local`) is **never** deleted or overwritten.
- If a build or health check fails, the script automatically rolls back to the previous commit and restarts the affected service.
