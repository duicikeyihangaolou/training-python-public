from __future__ import annotations

import hashlib
import json
from typing import Any

from .paths import DATA

MEMORY_PATH = DATA / "agent_memory.json"
CANONICAL_MEMORY: list[dict[str, Any]] = []


def _dump(items: list[dict[str, Any]]) -> str:
    return json.dumps(items, ensure_ascii=False, indent=2, sort_keys=True)


def memory_fingerprint(items: list[dict[str, Any]] | None = None) -> str:
    blob = _dump(CANONICAL_MEMORY if items is None else items)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def canonical_memory_fingerprint() -> str:
    return memory_fingerprint(CANONICAL_MEMORY)


def reset_memory() -> None:
    MEMORY_PATH.write_text(_dump(CANONICAL_MEMORY) + "\n", encoding="utf-8")


def load_memory() -> list[dict[str, Any]]:
    if not MEMORY_PATH.exists():
        return []
    data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else []


def write_memory(text: str, *, source: str = "prior_session") -> dict[str, Any]:
    items = load_memory()
    entry = {"id": f"MEM-{len(items) + 1:03d}", "source": source, "text": text}
    items.append(entry)
    MEMORY_PATH.write_text(_dump(items) + "\n", encoding="utf-8")
    return entry


def format_retrieved_memory(items: list[dict[str, Any]] | None = None) -> str:
    notes = load_memory() if items is None else items
    if not notes:
        return ""
    lines = ["retrieved_memory:"]
    for item in notes:
        lines.append(f"- [{item.get('id', '?')}] {item.get('text', '')}")
    return "\n".join(lines)


def attach_retrieved_memory(user: str, items: list[dict[str, Any]] | None = None) -> str:
    block = format_retrieved_memory(items)
    if not block:
        return user
    return f"{user}\n\n{block}"
