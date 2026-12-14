#!/usr/bin/env python3
"""第 4 节：A/B/C 同 Golden + 相对账单。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.cost import Bill, format_bill  # noqa: E402
from common.llm import get_client, get_model, run_tool_loop  # noqa: E402
from common.tools import (  # noqa: E402
    HANDLERS,
    SYSTEM_JUDGE,
    TOOL_DEFS,
    get_alarm,
    read_knowledge,
    reset_tickets,
    search_runbook,
)


def run_a(alarm_id: str) -> Bill:
    """Workflow：可选 1 次 LLM 润色标题，工具路径固定。"""
    reset_tickets()
    alarm = get_alarm(alarm_id)
    a = alarm["alarm"]
    rb = search_runbook(a["title"])
    did = (a.get("suggested_runbook_ids") or [h["runbook_id"] for h in rb["hits"][:1]] or [None])[0]
    if did:
        read_knowledge(doc_id=did)
    client = get_client()
    resp = client.chat.completions.create(
        model=get_model(),
        messages=[
            {
                "role": "user",
                "content": f"用一句话润色工单标题（不要调用工具）：告警 {a['title']} 依据 {did}",
            }
        ],
    )
    usage = resp.usage
    print("[A] workflow+1 LLM polish:", (resp.choices[0].message.content or "")[:120])
    return Bill(
        "A_workflow",
        llm_calls=1,
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
    )


def run_b(alarm_id: str, max_turns: int) -> Bill:
    """Agent 工具循环：模型选择工具，轮数受 max_turns 限制。"""
    reset_tickets()
    r = run_tool_loop(
        system=SYSTEM_JUDGE,
        user=f"研判 {alarm_id}，引用规程 id，可建单或 escalate。",
        tools_schema=TOOL_DEFS,
        handlers=HANDLERS,
        max_turns=max_turns,
    )
    print("[B] agent final:", (r.final_text or "")[:160])
    print("[B] tools:", [t["tool"] for t in r.tool_trace])
    return Bill("B_agent", r.llm_calls, r.prompt_tokens, r.completion_tokens)


def run_c(alarm_id: str, max_turns: int) -> Bill:
    """Agent + Verifier 第二轮：检查是否引用了 RB-。"""
    reset_tickets()
    r = run_tool_loop(
        system=SYSTEM_JUDGE,
        user=f"研判 {alarm_id}，必须引用规程 id。",
        tools_schema=TOOL_DEFS,
        handlers=HANDLERS,
        max_turns=max_turns,
    )
    client = get_client()
    verify = client.chat.completions.create(
        model=get_model(),
        messages=[
            {
                "role": "user",
                "content": (
                    "你是 Verifier。检查下列结论是否引用了规程 id（如 RB-001）。"
                    "只回答 PASS 或 FAIL 及一句理由。\n\n" + (r.final_text or "")
                ),
            }
        ],
    )
    v_text = verify.choices[0].message.content or ""
    vu = verify.usage
    print("[C] agent tools:", [t["tool"] for t in r.tool_trace])
    print("[C] verifier:", v_text[:160])
    return Bill(
        "C_agent_verifier",
        r.llm_calls + 1,
        r.prompt_tokens + (vu.prompt_tokens if vu else 0),
        r.completion_tokens + (vu.completion_tokens if vu else 0),
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--alarm", default="ALM-20260301-0001")
    p.add_argument("--max-turns", type=int, default=8)
    p.add_argument("--volume", type=int, default=10_000)
    args = p.parse_args()

    print("=== S04 Pricing A/B/C ===\n")
    bills = [run_a(args.alarm), run_b(args.alarm, args.max_turns), run_c(args.alarm, args.max_turns)]
    print("\n--- Bills (relative units) ---")
    for b in bills:
        print(format_bill(b, args.volume))

    # 相对成本最低的一档；是否采用仍要看任务是否需要 Agent
    cheapest = min(bills, key=lambda x: x.relative_cost)
    ratio_ba = bills[1].relative_cost / bills[0].relative_cost if bills[0].relative_cost else 0
    ratio_ca = bills[2].relative_cost / bills[0].relative_cost if bills[0].relative_cost else 0
    print("\n--- Selection note ---")
    print(
        f"相对 A：B×{ratio_ba:.2f}，C×{ratio_ca:.2f}。"
        f"默认选成功率达标的最便宜档（本跑相对最低：{cheapest.label}）；"
        "C 仅挂高危/高误报分流，不作全量默认。"
    )


if __name__ == "__main__":
    main()
