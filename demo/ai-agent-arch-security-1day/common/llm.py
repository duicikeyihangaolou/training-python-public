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
    # 初始对话：系统提示和用户目标
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    trace: list[dict[str, Any]] = []
    prompt_tokens = completion_tokens = llm_calls = 0

    # 循环：最多执行 max_turns 轮，每轮调用一次模型
    for _ in range(max_turns):
        # 1. 把当前对话和可用工具交给模型，由模型决定是否调用工具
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
        # 保存模型本轮的回复，供下一轮参考
        messages.append(assistant_msg)

        # 2. 模型没有请求调用工具：本轮回复作为最终输出，结束循环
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

        # 3. 模型请求调用工具：逐个执行
        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            # 执行前检查：before_tool 返回拒绝原因时，不执行该工具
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
            # 4. 把工具结果回灌到对话，下一轮模型据此继续决定
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )

    # 5. 达到 max_turns 仍未得到最终输出：停止循环并升级
    return LoopResult(
        final_text="[max_turns reached — escalate]",
        messages=messages,
        tool_trace=trace,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        llm_calls=llm_calls,
        stopped_reason="max_turns",
    )
