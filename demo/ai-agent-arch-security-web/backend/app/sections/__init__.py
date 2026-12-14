from __future__ import annotations

from importlib import import_module
from typing import Any, Awaitable, Callable


def get_runner(section_id: str) -> Callable[..., Awaitable[dict[str, Any]]] | None:
    mapping = {
        "s01": "app.sections.s01_traditional_vs_agent",
        "s02": "app.sections.s02_pattern_map",
        "s03": "app.sections.s03_agent_loop",
        "s04": "app.sections.s04_pricing_abc",
        "s05": "app.sections.s05_attack_surface",
        "s06": "app.sections.s06_runtime_harden",
        "s07": "app.sections.s07_coding_gate",
    }
    mod_name = mapping.get(section_id)
    if not mod_name:
        return None
    mod = import_module(mod_name)
    return getattr(mod, "run")
