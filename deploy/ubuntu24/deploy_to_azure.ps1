<#
.SYNOPSIS
    One-command OFPHIL deployment to Azure Ubuntu 24.04 VM via SCP + SSH (no GitHub).
.USAGE
    .\deploy\ubuntu24\deploy_to_azure.ps1
    .\deploy\ubuntu24\deploy_to_azure.ps1 -KeyPath "C:\path\to\azure_key.pem"
#>
param(
    [string]$ServerIP = "20.211.89.16",
    [string]$Username = "azureuser",
    [string]$DeployDir = "/opt/ofphil",
    [string]$KeyPath = ""
)

$ErrorActionPreference = "Stop"
$ZipPath = Join-Path $PSScriptRoot "ofphil_azure_deploy_package.zip"
if (-not (Test-Path $ZipPath)) {
    throw "Deployment ZIP not found: $ZipPath"
}

$SshArgs = @()
if ($KeyPath -ne "") { $SshArgs += @("-i", $KeyPath) }
$Target = "${Username}@${ServerIP}"

Write-Host "[1/3] Uploading $ZipPath to ${Target}:/tmp/ofphil_deploy.zip ..." -ForegroundColor Cyan
& scp @SshArgs $ZipPath "${Target}:/tmp/ofphil_deploy.zip"
if ($LASTEXITCODE -ne 0) { throw "SCP upload failed." }

$RemoteCmd = @"
set -e
sudo mkdir -p $DeployDir
sudo chown -R $Username`:$Username $DeployDir
unzip -oq /tmp/ofphil_deploy.zip -d $DeployDir
rm -f /tmp/ofphil_deploy.zip
cd $DeployDir

# Backend CPU venv (reuse existing Python 3.12)
if [ ! -d venv312 ]; then python3 -m venv venv312; fi
venv312/bin/pip install --upgrade pip
venv312/bin/pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
venv312/bin/pip install -r deploy/ubuntu24/requirements-cpu.txt

# PaddleOCR CPU venv
if [ ! -d venv_paddle ]; then python3 -m venv venv_paddle; fi
venv_paddle/bin/pip install --upgrade pip
venv_paddle/bin/pip install -r deploy/ubuntu24/requirements-paddle-cpu.txt

# Frontend build (reuse existing Node.js)
cd $DeployDir/frontend
npm ci
npm run build
cd $DeployDir

# Environment file (preserve existing .env if already configured)
if [ ! -f $DeployDir/.env ]; then
    cp $DeployDir/deploy/ubuntu24/.env.production.template $DeployDir/.env
    chmod 600 $DeployDir/.env
    echo '[ACTION REQUIRED] Edit /opt/ofphil/.env with rotated production secrets, then restart services.'
fi

# Systemd services (adapt User to $Username)
sed "s/User=ofphil/User=$Username/g" deploy/ubuntu24/ofphil-backend.service | sudo tee /etc/systemd/system/ofphil-backend.service >/dev/null
sed "s/User=ofphil/User=$Username/g" deploy/ubuntu24/ofphil-frontend.service | sudo tee /etc/systemd/system/ofphil-frontend.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable --now ofphil-backend ofphil-frontend

# Nginx reverse proxy (reuse existing Nginx)
sudo cp deploy/ubuntu24/nginx-ofphil.conf /etc/nginx/sites-available/ofphil
sudo ln -sf /etc/nginx/sites-available/ofphil /etc/nginx/sites-enabled/ofphil
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

echo '[DEPLOY COMPLETE] Check: curl -s http://127.0.0.1:8000/api/v1/health'
"@

Write-Host "[2/3] Extracting and installing OFPHIL on $Target ($DeployDir) ..." -ForegroundColor Cyan
& ssh @SshArgs $Target $RemoteCmd
if ($LASTEXITCODE -ne 0) { throw "Remote installation failed." }

Write-Host "[3/3] Done! Visit http://$ServerIP" -ForegroundColor Green
