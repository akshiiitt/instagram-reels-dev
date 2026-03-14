#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

mkdir -p logs posted to_post

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import instagrapi" >/dev/null 2>&1; then
  pip install -r requirements.txt
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] dev server loop started" >> logs/dev_server.log

while true; do
  python scripts/upload_reel.py >> logs/dev_server.log 2>&1 || true
  sleep 30
done
