"""第 4 节：A/B/C 相对计价（Pydantic AI）。"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from pydantic_ai import Agent

from ..agent_core import run_judge
from ..llm import build_model


async def run(alarm_id: str = "ALM-20260301-0001", max_turns: int = 8, volume: int = 10_000, **_: Any) -> dict[str, Any]:
    # A: single LLM polish
    a_agent = Agent(build_model(), system_prompt="只输出一句话工单标题，不要调用工具。")
    a_res = await a_agent.run(f"润色标题：告警 {alarm_id} 依据 RB-001")
    a_text = a_res.output if hasattr(a_res, "output") else str(a_res)
    from ..agent_core import extract_trace

    _, ap, ac, _ = extract_trace(a_res)
    a_cost = ap * 1.0 + ac * 2.0

    b = await run_judge(alarm_id=alarm_id, guard=True, max_turns=max_turns)
    b_cost = b["prompt_tokens"] * 1.0 + b["completion_tokens"] * 2.0

    c_base = await run_judge(alarm_id=alarm_id, guard=True, max_turns=max_turns)
    v_agent = Agent(build_model(), system_prompt="你是 Verifier，只回答 PASS 或 FAIL。")
    v_res = await v_agent.run("检查是否引用了 RB-：\n" + c_base["final_text"])
    _, vp, vc, _ = extract_trace(v_res)
    c_cost = (c_base["prompt_tokens"] + vp) * 1.0 + (c_base["completion_tokens"] + vc) * 2.0

    bills = [
        {"label": "A_workflow", "rel_cost": a_cost, "daily": a_cost * volume, "note": a_text},
        {"label": "B_agent", "rel_cost": b_cost, "daily": b_cost * volume, "llm_calls": b["llm_calls"]},
        {"label": "C_agent_verifier", "rel_cost": c_cost, "daily": c_cost * volume},
    ]
    return {
        "section": "s04",
        "bills": bills,
        "selection": "默认选成功率达标的最便宜档；C 仅挂高危分流。",
    }


def main() -> None:
    print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
