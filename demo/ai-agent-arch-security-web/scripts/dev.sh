#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYDANTIC_AI_NO_BANNER=1
export PYDANTIC_AI_NO_VERSION_CHECK=1

if [[ -z "${API_KEY:-}" ]]; then
  echo "ERROR: export API_KEY=... first" >&2
  exit 1
fi

cd "$ROOT/backend"
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 &
BACK_PID=$!
trap 'kill $BACK_PID 2>/dev/null || true' EXIT

cd "$ROOT/frontend"
npm run dev -- --host 127.0.0.1 --port 5173
