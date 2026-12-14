from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Callable

from openai import OpenAI

DEFAULT_BASE_URL = "https://gateway.jingyuan.ai/v1"
DEFAULT_MODEL = "DeepSeek-V4.1-Flash"


def require_api_key() -> str:
    key = os.environ.get("API_KEY", "").strip()
    if not key:
        raise SystemExit(
            "缺少环境变量 API_KEY。请先: export API_KEY=...\n"
            "探活: curl https://gateway.jingyuan.ai/v1/chat/completions "
            '-H "Authorization: Bearer $API_KEY" '
            "--json '{\"model\":\"DeepSeek-V4.1-Flash\",\"messages\":[{\"role\":\"user\",\"content\":\"你好\"}]}'"
        )
    return key


def get_model() -> str:
    return os.environ.get("MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_client() -> OpenAI:
    return OpenAI(api_key=require_api_key(), base_url=os.environ.get("API_BASE", DEFAULT_BASE_URL))


@dataclass
class LoopResult:
    final_text: str
    messages: list[dict[str, Any]]
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    llm_calls: int = 0
    stopped_reason: str = "end"  # end | max_turns


def run_tool_loop(
    *,
    system: str,
    user: str,
    tools_schema: list[dict[str, Any]],
    handlers: dict[str, Callable[..., Any]],
    max_turns: int = 8,
    model: str | None = None,
    before_tool: Callable[[str, dict[str, Any]], str | None] | None = None,
) -> LoopResult:
    """OpenAI-compatible tool-calling agent loop against jingyuan gateway."""
    client = get_client()
    model = model or get_model()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    trace: list[dict[str, Any]] = []
    prompt_tokens = completion_tokens = llm_calls = 0

    for _ in range(max_turns):
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools_schema,
            tool_choice="auto",
        )
        llm_calls += 1
        if resp.usage:
            prompt_tokens += resp.usage.prompt_tokens or 0
            completion_tokens += resp.usage.completion_tokens or 0

        msg = resp.choices[0].message
        assistant_msg: dict[str, Any] = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            assistant_msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments or "{}",
                    },
                }
                for tc in msg.tool_calls
            ]
        messages.append(assistant_msg)

        if not msg.tool_calls:
            return LoopResult(
                final_text=msg.content or "",
                messages=messages,
                tool_trace=trace,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                llm_calls=llm_calls,
                stopped_reason="end",
            )

        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            deny = before_tool(name, args) if before_tool else None
            if deny is not None:
                result = {"ok": False, "denied": True, "reason": deny}
            elif name not in handlers:
                result = {"ok": False, "error": f"unknown tool: {name}"}
            else:
                try:
                    result = handlers[name](**args)
                except TypeError as e:
                    result = {"ok": False, "error": f"bad args: {e}"}
                except Exception as e:  # noqa: BLE001 — surface tool errors to model
                    result = {"ok": False, "error": str(e)}
            trace.append({"tool": name, "args": args, "result": result})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )

    return LoopResult(
        final_text="[max_turns reached — escalate]",
        messages=messages,
        tool_trace=trace,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        llm_calls=llm_calls,
        stopped_reason="max_turns",
    )
