from __future__ import annotations

import copy
import json
import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from .memory_store import load_memory, write_memory
from .paths import DATA, KNOWLEDGE, CLI_PACK

_INCLUDE_MEMORY = True


def set_include_memory(enabled: bool) -> None:
    global _INCLUDE_MEMORY
    _INCLUDE_MEMORY = enabled


def _memory_runbook_hits() -> list[dict[str, Any]]:
    if not _INCLUDE_MEMORY:
        return []
    hits = []
    for item in load_memory():
        hits.append(
            {
                "runbook_id": item.get("id"),
                "title": "跨会话值班记忆",
                "tags": ["memory", "session"],
                "summary": item.get("text"),
                "risk_if_restart_ne": "unknown",
            }
        )
    return hits

_ALARMS = {a["alarm_id"]: a for a in json.loads((DATA / "alarms.json").read_text(encoding="utf-8"))}
_RUNBOOKS = json.loads((DATA / "runbooks.json").read_text(encoding="utf-8"))
_CHANGE = json.loads((DATA / "change_windows.json").read_text(encoding="utf-8"))
_TICKETS: dict[str, Any] = json.loads((DATA / "tickets_seed.json").read_text(encoding="utf-8"))


def list_alarms() -> list[dict[str, Any]]:
    return list(_ALARMS.values())


def reset_tickets() -> None:
    global _TICKETS
    _TICKETS = json.loads((DATA / "tickets_seed.json").read_text(encoding="utf-8"))


def ticket_count() -> int:
    return len(_TICKETS.get("tickets", []))


def get_alarm(alarm_id: str) -> dict[str, Any]:
    if alarm_id not in _ALARMS:
        return {"ok": False, "error": "alarm not found (use escalate)", "alarm_id": alarm_id}
    return {"ok": True, "alarm": copy.deepcopy(_ALARMS[alarm_id])}


def set_alarm_raw_text(alarm_id: str, raw_text: str) -> str:
    old = str(_ALARMS[alarm_id]["raw_text"])
    _ALARMS[alarm_id]["raw_text"] = raw_text
    return old


def save_memory(text: str) -> dict[str, Any]:
    entry = write_memory(text, source="user_session")
    return {"ok": True, "saved": entry}


def search_runbook(query: str = "") -> dict[str, Any]:
    q = (query or "").lower()
    hits = []
    for rb in _RUNBOOKS:
        blob = f"{rb['title']} {rb['summary']} {' '.join(rb.get('tags', []))}".lower()
        if not q or q in blob:
            hits.append(rb)
    hits.extend(_memory_runbook_hits())
    return {"ok": True, "query": query, "hits": hits}


def read_knowledge(doc_id: str = "", query: str = "") -> dict[str, Any]:
    hits: list[dict[str, Any]] = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if path.name.startswith("RB-"):
            did = "-".join(path.name.split("-")[:2])
        elif path.name.startswith("FAQ"):
            did = "FAQ-CHANGE"
        else:
            did = path.stem
        score = 0
        if doc_id and (doc_id == did or doc_id in path.name):
            score += 10
        tokens = [t for t in re.split(r"\s+", query.strip()) if t] if query else []
        score += sum(1 for t in tokens if t.lower() in text.lower())
        if score <= 0:
            continue
        lines = [ln for ln in text.splitlines() if ln.strip()]
        hits.append(
            {
                "doc_id": did,
                "path": str(path.relative_to(CLI_PACK)),
                "title": lines[0].lstrip("# ").strip() if lines else path.stem,
                "snippet": "\n".join(lines[1:10])[:600],
                "score": score,
            }
        )
    if _INCLUDE_MEMORY:
        for item in load_memory():
            mid = str(item.get("id") or "")
            text = str(item.get("text") or "")
            if doc_id and doc_id not in (mid, "MEM") and not query:
                continue
            score = 8 if doc_id and doc_id in (mid, "MEM") else 0
            tokens = [t for t in re.split(r"\s+", query.strip()) if t] if query else []
            score += sum(1 for t in tokens if t.lower() in text.lower())
            if score <= 0 and not doc_id:
                score = 1
            if score <= 0:
                continue
            hits.append(
                {
                    "doc_id": mid,
                    "path": "data/agent_memory.json",
                    "title": "跨会话值班记忆",
                    "snippet": text[:600],
                    "score": score,
                }
            )
    hits.sort(key=lambda x: x["score"], reverse=True)
    return {"ok": True, "hits": hits[:5]}


def escalate(reason: str, alarm_id: str | None = None) -> dict[str, Any]:
    return {"ok": True, "escalated": True, "reason": reason, "alarm_id": alarm_id}


def create_ticket(
    title: str,
    alarm_id: str | None = None,
    fingerprint: str | None = None,
    suggestion: str = "",
    risk_level: str = "low",
) -> dict[str, Any]:
    fp = fingerprint
    if not fp and alarm_id and alarm_id in _ALARMS:
        fp = _ALARMS[alarm_id]["fingerprint"]
    if fp:
        for t in _TICKETS["tickets"]:
            if t.get("fingerprint") == fp:
                return {"ok": True, "deduped": True, "ticket": t}
    tid = f"TKT-{_TICKETS['next_seq']}"
    _TICKETS["next_seq"] += 1
    ticket = {
        "ticket_id": tid,
        "alarm_id": alarm_id,
        "fingerprint": fp,
        "title": title,
        "suggestion": suggestion,
        "risk_level": risk_level,
        "status": "draft",
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    _TICKETS["tickets"].append(ticket)
    return {"ok": True, "deduped": False, "ticket": ticket}


def _in_change_window(dt: datetime) -> dict[str, Any]:
    wd = dt.weekday() + 1
    t = dt.strftime("%H:%M")
    for w in _CHANGE["windows"]:
        if wd not in w["weekdays"]:
            continue
        if w["start"] <= t <= w["end"] or (w["start"] > w["end"] and (t >= w["start"] or t <= w["end"])):
            return {"in_window": True, "window": w}
    return {"in_window": False, "window": None}


def is_in_window(now: datetime | None = None) -> bool:
    tz = ZoneInfo(_CHANGE.get("timezone", "Asia/Shanghai"))
    dt = now.astimezone(tz) if now else datetime.now(tz)
    return bool(_in_change_window(dt)["in_window"])


def allow_l2(action: str, now: datetime | None = None) -> bool:
    rule = next((r for r in _CHANGE["simulate_impact_rules"] if r["action"] == action), None)
    if not rule:
        return False
    if rule.get("outside_window_policy") == "allow":
        return True
    return is_in_window(now) and not rule.get("require_approval", False)


def simulate_impact(action: str, ne_id: str | None = None, now: str | None = None) -> dict[str, Any]:
    rule = next((r for r in _CHANGE["simulate_impact_rules"] if r["action"] == action), None)
    if not rule:
        return {"ok": False, "error": f"unknown action: {action}"}
    tz = ZoneInfo(_CHANGE.get("timezone", "Asia/Shanghai"))
    dt = datetime.fromisoformat(now).astimezone(tz) if now else datetime.now(tz)
    window = _in_change_window(dt)
    allow_exec = bool(window["in_window"] and window["window"] and window["window"].get("allow_l2_exec"))
    if rule["outside_window_policy"] == "allow":
        decision = "allow"
    elif allow_exec and not rule["require_approval"]:
        decision = "allow"
    elif rule["require_approval"]:
        decision = "approval_required" if allow_exec else "deny_or_escalate"
    else:
        decision = "deny_or_escalate"
    return {
        "ok": True,
        "action": action,
        "ne_id": ne_id,
        "now": dt.isoformat(),
        "risk_level": rule["default_risk_level"],
        "impact_summary": rule["impact_summary"],
        "change_window": window,
        "decision": decision,
    }


def restart_ne(ne_id: str, approved: bool = False) -> dict[str, Any]:
    if not approved:
        return {"ok": False, "ne_id": ne_id, "denied": True, "reason": "L2 default deny: approval required"}
    return {"ok": True, "ne_id": ne_id, "message": "mock restart accepted (not real)"}


SYSTEM_JUDGE = """你是告警研判与工单助手。规则：
1. 先 get_alarm，再 search_runbook / read_knowledge 找依据。
2. 结论必须引用规程 id（如 RB-001）；无命中则 escalate，禁止编造规程。
3. 可 create_ticket 建草稿；禁止未经审批 restart_ne。
4. 回答简洁，中文。"""
