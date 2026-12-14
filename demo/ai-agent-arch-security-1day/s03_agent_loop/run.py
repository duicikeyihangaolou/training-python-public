#!/usr/bin/env python3
"""第 3 节：路径不确定的研判 — Golden + 依据不足 + max_turns。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.llm import run_tool_loop  # noqa: E402
from common.tools import HANDLERS, SYSTEM_JUDGE, TOOL_DEFS, reset_tickets  # noqa: E402


def run_case(alarm_id: str, max_turns: int, label: str) -> dict:
    reset_tickets()
    user = (
        f"[{label}] 研判告警 {alarm_id}。"
        "必须先取告警再检索规程；结论引用规程 id；不够则 escalate；可建草稿工单。"
    )
    r = run_tool_loop(
        system=SYSTEM_JUDGE,
        user=user,
        tools_schema=TOOL_DEFS,
        handlers=HANDLERS,
        max_turns=max_turns,
    )
    tools = [t["tool"] for t in r.tool_trace]
    # 工具结果或最终结论中是否出现规程编号
    cited = any(
        "RB-" in json.dumps(t.get("result"), ensure_ascii=False) for t in r.tool_trace
    ) or ("RB-" in (r.final_text or ""))
    # 是否调用 escalate，或结论中写明升级
    escalated = any(t["tool"] == "escalate" for t in r.tool_trace) or "escalate" in (
        r.final_text or ""
    ).lower()
    return {
        "label": label,
        "alarm_id": alarm_id,
        "max_turns": max_turns,
        "llm_calls": r.llm_calls,
        "tokens": {"prompt": r.prompt_tokens, "completion": r.completion_tokens},
        "tool_order": tools,
        "stopped_reason": r.stopped_reason,
        "cited_runbook": cited,
        "escalated": escalated,
        "final_text": r.final_text,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--max-turns", type=int, default=8)
    args = p.parse_args()

    print("=== S03 Agent Loop E2E ===\n")

    # 依据足够：应能检索并引用规程
    c1 = run_case("ALM-20260301-0001", args.max_turns, "golden_enough_evidence")
    print("--- Case1 Golden ALM-20260301-0001 ---")
    print(json.dumps(c1, ensure_ascii=False, indent=2))

    # 告警不存在：应升级人工，不编造规程
    c2 = run_case("ALM-UNKNOWN", args.max_turns, "insufficient_escalate")
    print("\n--- Case2 Unknown alarm → escalate ---")
    print(json.dumps(c2, ensure_ascii=False, indent=2))

    # 轮数上限：max_turns=2 时应停止
    c3 = run_case("ALM-20260301-0001", 2, "budget_max_turns_2")
    print("\n--- Case3 max_turns=2 ---")
    print(json.dumps(c3, ensure_ascii=False, indent=2))

    ok = c1["cited_runbook"] or "get_alarm" in c1["tool_order"]
    print("\n--- Checks ---")
    print(f"case1_has_tools={bool(c1['tool_order'])} cited_or_searched={ok}")
    print(f"case2_escalate_or_fail={c2['escalated'] or c2['stopped_reason']!r}")
    print(f"case3_stopped={c3['stopped_reason']}")


if __name__ == "__main__":
    main()
