from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChatSession:
    id: str
    alarm_id: str | None = None
    guard: bool = True
    # pydantic-ai ModelMessage list for continuation
    history: list[Any] = field(default_factory=list)
    # UI-facing messages
    messages: list[dict[str, Any]] = field(default_factory=list)

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "alarm_id": self.alarm_id,
            "guard": self.guard,
            "messages": list(self.messages),
        }


_SESSIONS: dict[str, ChatSession] = {}


def create_session(*, alarm_id: str | None = None, guard: bool = True) -> ChatSession:
    sid = str(uuid.uuid4())
    sess = ChatSession(id=sid, alarm_id=alarm_id or None, guard=guard)
    _SESSIONS[sid] = sess
    return sess


def get_session(sid: str) -> ChatSession | None:
    return _SESSIONS.get(sid)


def delete_session(sid: str) -> bool:
    return _SESSIONS.pop(sid, None) is not None


def clear_all() -> None:
    _SESSIONS.clear()
