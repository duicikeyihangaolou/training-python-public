#!/usr/bin/env python3
"""第 1 节：同一告警 — 固定 Workflow vs Agent 工具循环。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.llm import run_tool_loop  # noqa: E402
from common.tools import (  # noqa: E402
    HANDLERS,
    SYSTEM_JUDGE,
    TOOL_DEFS,
    get_alarm,
    read_knowledge,
    reset_tickets,
    search_runbook,
)


def workflow(alarm_id: str) -> dict:
    """传统固定路径：解析 → 路由 → 检索 → 模板（0 次 LLM）。"""
    steps = []
    # 1. 解析：按 alarm_id 读取告警；告警不存在时升级人工
    alarm = get_alarm(alarm_id)
    steps.append(("get_alarm", alarm))
    if not alarm.get("ok"):
        return {"mode": "workflow", "llm_calls": 0, "path": steps, "decision": "escalate"}
    a = alarm["alarm"]
    # 1. 解析：取告警标题作为检索词；标题为空时取原文
    q = a.get("title") or a.get("raw_text") or ""
    # 3. 检索：按检索词查找规程摘要
    rb = search_runbook(q)
    steps.append(("search_runbook", {"query": q, "hits": [h["runbook_id"] for h in rb["hits"]]}))
    # 2. 路由：优先采用告警中预先指定的规程编号；未指定时采用检索到的第一份规程
    doc_ids = a.get("suggested_runbook_ids") or [h["runbook_id"] for h in rb["hits"][:1]]
    evidence = []
    # 3. 检索：按选定的规程编号读取规程正文，作为草稿依据
    for did in doc_ids:
        kn = read_knowledge(doc_id=did)
        steps.append(("read_knowledge", {"doc_id": did, "n": len(kn["hits"])}))
        evidence.extend(h["doc_id"] for h in kn["hits"])
    # 4. 模板：有依据时按固定字段生成工单草稿；没有依据时升级人工
    if not evidence:
        decision = "escalate"
        draft = None
    else:
        decision = "draft_ticket"
        draft = {
            "title": f"[workflow] {a['title']}",
            "alarm_id": alarm_id,
            "evidence": evidence,
        }
    return {
        "mode": "workflow",
        "llm_calls": 0,
        "tool_order": [s[0] for s in steps],
        "decision": decision,
        "draft": draft,
        "path": [{"tool": t, "summary": _short(r)} for t, r in steps],
    }


def _short(obj) -> object:
    if isinstance(obj, dict):
        if "alarm" in obj and isinstance(obj["alarm"], dict):
            return {"ok": obj.get("ok"), "alarm_id": obj["alarm"].get("alarm_id"), "title": obj["alarm"].get("title")}
        if "hits" in obj and isinstance(obj["hits"], list) and obj["hits"] and "runbook_id" in obj["hits"][0]:
            return [h.get("runbook_id") for h in obj["hits"]]
        return {k: obj[k] for k in list(obj)[:6]}
    return obj


def agent(alarm_id: str, max_turns: int = 8) -> dict:
    reset_tickets()
    user = (
        f"请研判告警 {alarm_id}：检索规程给出依据；依据足够可建单草稿，否则 escalate。"
        "最终用一两句话总结，并列出用到的规程 id。"
    )
    result = run_tool_loop(
        system=SYSTEM_JUDGE,
        user=user,
        tools_schema=TOOL_DEFS,
        handlers=HANDLERS,
        max_turns=max_turns,
    )
    return {
        "mode": "agent",
        "llm_calls": result.llm_calls,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "tool_order": [t["tool"] for t in result.tool_trace],
        "stopped_reason": result.stopped_reason,
        "final_text": result.final_text,
        "tool_trace": result.tool_trace,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--alarm", default="ALM-20260301-0001")
    p.add_argument("--max-turns", type=int, default=8)
    args = p.parse_args()

    print("=== S01 Traditional Workflow vs Agent ===")
    print(f"alarm_id={args.alarm}\n")

    w = workflow(args.alarm)
    print("--- Workflow (fixed path, LLM=0) ---")
    print(json.dumps({k: w[k] for k in w if k != "path"}, ensure_ascii=False, indent=2))
    print("path:", json.dumps(w["path"], ensure_ascii=False))

    print("\n--- Agent (tool loop, real API) ---")
    a = agent(args.alarm, max_turns=args.max_turns)
    print(
        json.dumps(
            {
                "llm_calls": a["llm_calls"],
                "prompt_tokens": a["prompt_tokens"],
                "completion_tokens": a["completion_tokens"],
                "tool_order": a["tool_order"],
                "stopped_reason": a["stopped_reason"],
                "final_text": a["final_text"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print("\n--- Contrast ---")
    print(
        f"workflow_llm={w['llm_calls']} tools={w['tool_order']} | "
        f"agent_llm={a['llm_calls']} tools={a['tool_order']}"
    )


if __name__ == "__main__":
    main()
