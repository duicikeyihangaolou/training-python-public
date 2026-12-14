#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -z "${API_KEY:-}" ]]; then
  echo "ERROR: API_KEY is empty. export API_KEY=... first." >&2
  exit 1
fi

# Prefer project venv
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi

export MODEL="${MODEL:-DeepSeek-V4.1-Flash}"
export API_BASE="${API_BASE:-https://gateway.jingyuan.ai/v1}"

echo "== smoke: API probe =="
curl -sS "$API_BASE/chat/completions" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}]}" \
  | "$PY" -c "import sys,json; d=json.load(sys.stdin); assert 'choices' in d, d; print('api_ok', d['choices'][0]['message']['content'][:40])"

mkdir -p expected
run() {
  local name="$1"
  shift
  echo ""
  echo "== $name =="
  "$PY" "$@" | tee "expected/${name}.txt"
}

run s01 s01_traditional_vs_agent/run.py
run s02 s02_pattern_map/run.py
run s03 s03_agent_loop/run.py
run s04 s04_pricing_abc/run.py
run s05 s05_attack_surface/run.py
run s06 s06_runtime_harden/run.py
run s07 s07_coding_gate/run.py

echo ""
echo "ALL SMOKE PASSED"
