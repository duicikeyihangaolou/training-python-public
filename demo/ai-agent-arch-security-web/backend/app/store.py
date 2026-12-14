from __future__ import annotations

import uuid
from typing import Any

_RUNS: dict[str, dict[str, Any]] = {}


def save_run(payload: dict[str, Any]) -> dict[str, Any]:
    rid = payload.get("id") or str(uuid.uuid4())
    payload["id"] = rid
    _RUNS[rid] = payload
    return payload


def get_run(rid: str) -> dict[str, Any] | None:
    return _RUNS.get(rid)


def list_runs() -> list[dict[str, Any]]:
    return list(_RUNS.values())
