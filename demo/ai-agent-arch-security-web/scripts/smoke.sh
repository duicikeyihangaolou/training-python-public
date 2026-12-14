#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYDANTIC_AI_NO_BANNER=1
export PYDANTIC_AI_NO_VERSION_CHECK=1

cd "$ROOT/backend"
source .venv/bin/activate
echo "== unit =="
pytest -q -m "not live"
echo "== api contract + s02 =="
pytest -q tests/api_e2e/test_api.py -m "not live"
echo "== section s02 CLI =="
python -m app.sections.s02_pattern_map | head -20
echo "SMOKE_OK (non-live). For live: pytest -m live && cd frontend && npx playwright test"
