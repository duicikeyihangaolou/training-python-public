from __future__ import annotations

from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = BACKEND_ROOT.parent
# Reuse CLI pack teaching data
CLI_PACK = WEB_ROOT.parent / "ai-agent-arch-security-1day"
DATA = CLI_PACK / "data"
KNOWLEDGE = CLI_PACK / "knowledge"

if not DATA.is_dir():
    raise RuntimeError(f"Missing sibling data dir: {DATA}")
