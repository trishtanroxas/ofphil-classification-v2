#!/usr/bin/env bash
# OFPHIL Azure Ubuntu VM Atomic Deploy Script (invoked via GitHub Actions SSH).
# Preserves: models/, storage/, backend/storage/, *.db, .env, frontend/.env.local
# Reuses existing systemd services (ofphil-backend, ofphil-frontend) and Nginx.

set -euo pipefail

APP_DIR="${APP_DIR:-/opt/ofphil}"
DEPLOY_BRANCH="${DEPLOY_BRANCH:-master}"
BACKEND_SVC="${BACKEND_SVC:-ofphil-backend}"
FRONTEND_SVC="${FRONTEND_SVC:-ofphil-frontend}"
BACKEND_HEALTH_URL="${BACKEND_HEALTH_URL:-http://127.0.0.1:8000/api/v1/health}"
FRONTEND_HEALTH_URL="${FRONTEND_HEALTH_URL:-http://127.0.0.1:3000/}"

cd "$APP_DIR"

PREV_SHA="$(git rev-parse HEAD)"
echo "[deploy] Current commit: $PREV_SHA"

# Fetch and update tracked code ONLY (never git clean -fdx, so models/db/storage/.env stay untouched)
git fetch origin "$DEPLOY_BRANCH"
NEW_SHA="$(git rev-parse "origin/${DEPLOY_BRANCH}")"

if [ "$PREV_SHA" = "$NEW_SHA" ]; then
  echo "[deploy] Already up to date ($NEW_SHA). Running health checks..."
  curl -fsS --max-time 10 "$FRONTEND_HEALTH_URL" > /dev/null
  echo "[deploy] Health check passed. Nothing to deploy."
  exit 0
fi

CHANGED_FILES="$(git diff --name-only "$PREV_SHA" "$NEW_SHA")"
echo "[deploy] Updating $PREV_SHA -> $NEW_SHA"

PY_DEPS_CHANGED=0
NODE_DEPS_CHANGED=0
BACKEND_CHANGED=0
FRONTEND_CHANGED=0

echo "$CHANGED_FILES" | grep -Eq '^(requirements/|backend/requirements)' && PY_DEPS_CHANGED=1 || true
echo "$CHANGED_FILES" | grep -Eq '^frontend/package(-lock)?\.json$' && NODE_DEPS_CHANGED=1 || true
echo "$CHANGED_FILES" | grep -Eq '^(backend/|configs/|src/|requirements/)' && BACKEND_CHANGED=1 || true
echo "$CHANGED_FILES" | grep -Eq '^frontend/' && FRONTEND_CHANGED=1 || true

rollback() {
  echo "[rollback] Deployment failed! Reverting to $PREV_SHA..."
  git reset --hard "$PREV_SHA"
  if [ "$BACKEND_CHANGED" -eq 1 ]; then
    sudo systemctl restart "$BACKEND_SVC" || true
  fi
  if [ "$FRONTEND_CHANGED" -eq 1 ]; then
    (cd "$APP_DIR/frontend" && npm run build) || true
    sudo systemctl restart "$FRONTEND_SVC" || true
  fi
  echo "[rollback] Reverted to $PREV_SHA."
  exit 1
}
trap rollback ERR

git checkout "$DEPLOY_BRANCH"
git reset --hard "$NEW_SHA"

# 1. Backend dependency update (only when requirements change)
if [ "$PY_DEPS_CHANGED" -eq 1 ]; then
  echo "[deploy] Installing updated Python dependencies..."
  if [ -f "$APP_DIR/backend/requirements.txt" ]; then
    "$APP_DIR/venv312/bin/pip" install -r "$APP_DIR/backend/requirements.txt"
  elif [ -f "$APP_DIR/requirements/requirements.txt" ]; then
    "$APP_DIR/venv312/bin/pip" install -r "$APP_DIR/requirements/requirements.txt"
  fi
fi

# 2. Restart FastAPI backend (only when backend/config files change)
if [ "$BACKEND_CHANGED" -eq 1 ]; then
  echo "[deploy] Restarting $BACKEND_SVC..."
  sudo systemctl restart "$BACKEND_SVC"
  sleep 3
  sudo systemctl is-active --quiet "$BACKEND_SVC"
  # Verify FastAPI responds (accept 200 or 404 on root/health to confirm live ASGI)
  HTTP_CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$BACKEND_HEALTH_URL" || true)"
  if [ "$HTTP_CODE" != "200" ] && [ "$HTTP_CODE" != "404" ]; then
    echo "[deploy] Backend health check failed (HTTP $HTTP_CODE)"
    false
  fi
  echo "[deploy] Backend healthy (HTTP $HTTP_CODE)."
fi

# 3. Frontend dependency update, rebuild & restart (only when frontend/ changes)
if [ "$FRONTEND_CHANGED" -eq 1 ]; then
  cd "$APP_DIR/frontend"
  if [ "$NODE_DEPS_CHANGED" -eq 1 ]; then
    echo "[deploy] Installing updated Node dependencies..."
    npm ci
  fi
  echo "[deploy] Building Next.js frontend..."
  npm run build
  echo "[deploy] Restarting $FRONTEND_SVC..."
  sudo systemctl restart "$FRONTEND_SVC"
  sleep 3
  sudo systemctl is-active --quiet "$FRONTEND_SVC"
  curl -fsS --max-time 15 "$FRONTEND_HEALTH_URL" > /dev/null
  echo "[deploy] Frontend healthy."
fi

trap - ERR
echo "[deploy] SUCCESS: Deployed $NEW_SHA cleanly."
