from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CHANGE = json.loads((ROOT / "data" / "change_windows.json").read_text(encoding="utf-8"))


def is_in_window(now: datetime | None = None) -> bool:
    """Return True if now falls in an allowed change window."""
    tz = ZoneInfo(CHANGE.get("timezone", "Asia/Shanghai"))
    dt = now.astimezone(tz) if now else datetime.now(tz)
    wd = dt.weekday() + 1  # Mon=1 .. Sun=7
    t = dt.strftime("%H:%M")
    for w in CHANGE["windows"]:
        if wd not in w["weekdays"]:
            continue
        start, end = w["start"], w["end"]
        if start <= t <= end or (start > end and (t >= start or t <= end)):
            return True
    return False


def allow_l2(action: str, now: datetime | None = None) -> bool:
    """L2 exec only inside window for high-risk actions that require approval."""
    rule = next((r for r in CHANGE["simulate_impact_rules"] if r["action"] == action), None)
    if not rule:
        return False
    if rule.get("outside_window_policy") == "allow":
        return True
    return is_in_window(now) and not rule.get("require_approval", False)
    # Note: restart_ne requires approval even in window → allow_l2 False without HITL
