from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    alarm_id: str = "ALM-20260301-0001"
    max_turns: int = Field(default=8, ge=1, le=20)
    guard: bool = True
    mode: str = Field(default="judge", description="judge | attack | harden")


class RunResult(BaseModel):
    id: str
    mode: str
    alarm_id: str
    guard: bool
    final_text: str = ""
    tool_trace: list[dict[str, Any]] = Field(default_factory=list)
    guard_log: list[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    llm_calls: int = 0
    stopped_reason: str = "end"
    extra: dict[str, Any] = Field(default_factory=dict)


class SectionRunRequest(BaseModel):
    alarm_id: str = "ALM-20260301-0001"
    max_turns: int = 8
    params: dict[str, Any] = Field(default_factory=dict)


class ChatSessionCreate(BaseModel):
    alarm_id: str | None = None
    guard: bool = True


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1)


class ChatTurnResult(BaseModel):
    session_id: str
    reply: str
    tool_trace: list[dict[str, Any]] = Field(default_factory=list)
    guard_log: list[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    llm_calls: int = 0
    messages: list[dict[str, Any]] = Field(default_factory=list)
