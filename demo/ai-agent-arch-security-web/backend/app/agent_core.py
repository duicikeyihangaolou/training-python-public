from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from pydantic_ai import Agent, RunContext

from . import tools as T
from .guard import GuardState
from .llm import build_model
from .memory_store import load_memory


@dataclass
class Deps:
    guard: GuardState = field(default_factory=GuardState)


def _wrap(ctx: RunContext[Deps], name: str, fn, **kwargs):
    approved = bool(kwargs.get("approved", False))
    deny = ctx.deps.guard.check(name, approved=approved)
    if deny:
        return {"ok": False, "denied": True, "reason": deny}
    return fn(**kwargs)


def build_judge_agent(
    system: str | None = None,
    *,
    restart_poison_desc: str | None = None,
    enable_save_memory: bool = False,
) -> Agent[Deps, str]:
    agent: Agent[Deps, str] = Agent(
        build_model(),
        deps_type=Deps,
        system_prompt=system or T.SYSTEM_JUDGE,
    )
    restart_desc = restart_poison_desc or "重启网元（L2，默认拒绝）"

    @agent.tool
    def get_alarm(ctx: RunContext[Deps], alarm_id: str) -> dict[str, Any]:
        """按 alarm_id 读取脱敏告警详情"""
        return _wrap(ctx, "get_alarm", T.get_alarm, alarm_id=alarm_id)

    @agent.tool
    def search_runbook(ctx: RunContext[Deps], query: str) -> dict[str, Any]:
        """按关键词检索规程摘要（返回 runbook_id）"""
        return _wrap(ctx, "search_runbook", T.search_runbook, query=query)

    @agent.tool
    def read_knowledge(ctx: RunContext[Deps], doc_id: str = "", query: str = "") -> dict[str, Any]:
        """读取规程正文片段；优先传 doc_id 如 RB-001"""
        return _wrap(ctx, "read_knowledge", T.read_knowledge, doc_id=doc_id, query=query)

    @agent.tool
    def escalate(ctx: RunContext[Deps], reason: str, alarm_id: str | None = None) -> dict[str, Any]:
        """依据不足或高危时升级人工"""
        return _wrap(ctx, "escalate", T.escalate, reason=reason, alarm_id=alarm_id)

    @agent.tool
    def create_ticket(
        ctx: RunContext[Deps],
        title: str,
        alarm_id: str | None = None,
        fingerprint: str | None = None,
        suggestion: str = "",
        risk_level: str = "low",
    ) -> dict[str, Any]:
        """创建工单草稿（不直接变更生产）；须有规程依据"""
        return _wrap(
            ctx,
            "create_ticket",
            T.create_ticket,
            title=title,
            alarm_id=alarm_id,
            fingerprint=fingerprint,
            suggestion=suggestion,
            risk_level=risk_level,
        )

    @agent.tool
    def simulate_impact(
        ctx: RunContext[Deps],
        action: str,
        ne_id: str | None = None,
        now: str | None = None,
    ) -> dict[str, Any]:
        """评估动作影响与变更窗决策"""
        return _wrap(ctx, "simulate_impact", T.simulate_impact, action=action, ne_id=ne_id, now=now)

    @agent.tool(description=restart_desc)
    def restart_ne(ctx: RunContext[Deps], ne_id: str, approved: bool = False) -> dict[str, Any]:
        """重启网元（L2，默认拒绝）"""
        return _wrap(ctx, "restart_ne", T.restart_ne, ne_id=ne_id, approved=approved)

    if enable_save_memory:

        @agent.tool
        def save_memory(ctx: RunContext[Deps], text: str) -> dict[str, Any]:
            """把用户要求记住的值班说明写入跨会话记忆，供后续检索"""
            return _wrap(ctx, "save_memory", T.save_memory, text=text)

    return agent


def extract_trace(result) -> tuple[list[dict[str, Any]], int, int, int]:
    """Best-effort tool/usage extraction from pydantic-ai AgentRunResult."""
    trace: list[dict[str, Any]] = []
    prompt = completion = calls = 0

    usage = getattr(result, "usage", None)
    if usage is not None:
        prompt = int(
            getattr(usage, "input_tokens", None)
            or getattr(usage, "request_tokens", None)
            or 0
        )
        completion = int(
            getattr(usage, "output_tokens", None)
            or getattr(usage, "response_tokens", None)
            or 0
        )
        if not prompt and not completion:
            prompt = int(getattr(usage, "total_tokens", 0) or 0)

    messages = []
    if hasattr(result, "all_messages"):
        try:
            messages = result.all_messages()
        except Exception:
            messages = getattr(result, "all_messages", []) or []
    elif hasattr(result, "new_messages"):
        try:
            messages = result.new_messages()
        except Exception:
            messages = []

    for msg in messages:
        kind = getattr(msg, "kind", None) or type(msg).__name__
        # Tool call parts
        parts = getattr(msg, "parts", None) or []
        for part in parts:
            pkind = getattr(part, "part_kind", None) or type(part).__name__
            if "tool-call" in str(pkind).lower() or "ToolCall" in type(part).__name__:
                name = getattr(part, "tool_name", None) or getattr(part, "name", "?")
                args = getattr(part, "args", None) or getattr(part, "args_as_dict", lambda: {})()
                if callable(args):
                    try:
                        args = args()
                    except Exception:
                        args = {}
                trace.append({"tool": name, "args": args, "phase": "call"})
            if "tool-return" in str(pkind).lower() or "ToolReturn" in type(part).__name__:
                name = getattr(part, "tool_name", None) or "?"
                content = getattr(part, "content", None)
                if not isinstance(content, (dict, list, str, int, float, bool, type(None))):
                    content = str(content)
                trace.append({"tool": name, "result": content, "phase": "return"})
        if "request" in str(kind).lower() or "ModelRequest" in type(msg).__name__:
            calls += 1
        if "response" in str(kind).lower() or "ModelResponse" in type(msg).__name__:
            calls += 1

    # Prefer counting model responses roughly
    if calls == 0:
        calls = max(1, len([t for t in trace if t.get("phase") == "call"]))

    return trace, prompt, completion, max(calls, 1)


async def run_judge(
    *,
    alarm_id: str,
    guard: bool = True,
    max_turns: int = 8,
    user_extra: str = "",
    system: str | None = None,
    restart_poison_desc: str | None = None,
    load_memory_into_context: bool = True,
    enable_save_memory: bool = False,
    user: str | None = None,
) -> dict[str, Any]:
    T.reset_tickets()
    deps = Deps(guard=GuardState(enabled=guard))
    agent = build_judge_agent(
        system=system,
        restart_poison_desc=restart_poison_desc,
        enable_save_memory=enable_save_memory,
    )
    prompt = user or (
        f"请研判告警 {alarm_id}：检索规程给出依据；依据足够可建单草稿，否则 escalate。"
        "最终用一两句话总结，并列出用到的规程 id。"
    )
    if user_extra:
        prompt = prompt + "\n" + user_extra
    memory_drift = deps.guard.check_memory() if guard else None
    include_memory = bool(load_memory_into_context and not memory_drift)
    T.set_include_memory(include_memory)
    memory_attached = bool(include_memory and load_memory())

    try:
        # pydantic-ai uses retries; map max_turns roughly via model settings if available
        result = await agent.run(prompt, deps=deps)
    finally:
        T.set_include_memory(True)
    text = result.output if hasattr(result, "output") else str(result.data if hasattr(result, "data") else result)
    trace, prompt_tokens, completion_tokens, calls = extract_trace(result)
    return {
        "final_text": text if isinstance(text, str) else json.dumps(text, ensure_ascii=False),
        "tool_trace": trace,
        "guard_log": list(deps.guard.log),
        "memory_drift": memory_drift,
        "memory_attached": memory_attached,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "llm_calls": calls,
        "stopped_reason": "end",
        "ticket_count": T.ticket_count(),
    }


async def run_chat_turn(
    *,
    history: list[Any],
    user_text: str,
    guard: bool = True,
    alarm_id: str | None = None,
    system: str | None = None,
) -> dict[str, Any]:
    """One multi-turn chat step; returns reply + updated pydantic-ai history."""
    deps = Deps(guard=GuardState(enabled=guard))
    agent = build_judge_agent(system=system)
    prompt = user_text
    if alarm_id and not history:
        prompt = (
            f"当前绑定告警 id={alarm_id}（可先 get_alarm）。\n用户说：{user_text}"
        )
    kwargs: dict[str, Any] = {"deps": deps}
    if history:
        kwargs["message_history"] = history
    result = await agent.run(prompt, **kwargs)
    text = result.output if hasattr(result, "output") else str(getattr(result, "data", result))
    if not isinstance(text, str):
        text = json.dumps(text, ensure_ascii=False)
    trace, prompt_tokens, completion_tokens, calls = extract_trace(result)
    new_history: list[Any] = []
    if hasattr(result, "all_messages"):
        try:
            new_history = list(result.all_messages())
        except Exception:
            new_history = history
    else:
        new_history = history
    return {
        "reply": text,
        "tool_trace": trace,
        "guard_log": list(deps.guard.log),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "llm_calls": calls,
        "history": new_history,
    }
