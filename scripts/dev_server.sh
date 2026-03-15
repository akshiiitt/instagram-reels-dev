#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Instagram Automation — Dev / Production Server Starter
# Starts n8n at http://localhost:5678
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# ── Ensure folder structure ────────────────────────────────────────────────
mkdir -p logs posted to_post n8n_workflows .n8n

# ── Python venv + dependencies ─────────────────────────────────────────────
if [[ ! -d .venv ]]; then
  echo "[setup] Creating Python virtual environment..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo "[setup] Installing / verifying Python dependencies..."
pip install -r requirements.txt -q

# ── Install n8n locally inside project (NOT global) ───────────────────────
# Everything stays inside /data/start/ig-automation/node_modules/
if [[ ! -f node_modules/.bin/n8n ]]; then
  echo "[setup] Installing n8n locally (first time ~3 minutes)..."
  npm install n8n --save --prefix .
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "  n8n starting at → http://localhost:5678"
echo ""
echo "  First time? Open the URL above and:"
echo "    1. Create a local account (any email/password)"
echo "    2. Import workflows from n8n_workflows/ folder:"
echo "         ig_schedule_generator.json"
echo "         ig_post_checker.json"
echo "    3. Activate both workflows (green toggle top-right)"
echo "════════════════════════════════════════════════════════════"
echo ""

# ── n8n environment ────────────────────────────────────────────────────────
# Store ALL n8n data (database, credentials, workflows) inside this project folder
export N8N_USER_FOLDER="$ROOT_DIR/.n8n"
export N8N_PORT=5678
export N8N_PROTOCOL=http
export N8N_HOST=0.0.0.0
export N8N_LOG_LEVEL=info

# Persist execution history so you can review post logs in n8n UI
export EXECUTIONS_DATA_SAVE_ON_SUCCESS=all
export EXECUTIONS_DATA_SAVE_ON_ERROR=all
export EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS=true

# Allow Execute Command node (required for running Python scripts)
# In n8n 2.x this must be explicitly permitted
export NODE_FUNCTION_ALLOW_BUILTIN=fs,path,os
export NODE_FUNCTION_ALLOW_EXTERNAL=*

# Disable telemetry
export N8N_DIAGNOSTICS_ENABLED=false

# ── Start n8n (local binary, not global) ──────────────────────────────────
node_modules/.bin/n8n start
