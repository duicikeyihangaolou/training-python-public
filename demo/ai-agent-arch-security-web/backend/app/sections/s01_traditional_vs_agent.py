"""第 1 节：Workflow vs Pydantic AI Agent。"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from .. import tools as T
from ..agent_core import run_judge


async def run(alarm_id: str = "ALM-20260301-0001", max_turns: int = 8, **_: Any) -> dict[str, Any]:
    alarm = T.get_alarm(alarm_id)
    steps = ["get_alarm"]
    if alarm.get("ok"):
        a = alarm["alarm"]
        T.search_runbook(a.get("title") or "")
        steps.append("search_runbook")
        for did in a.get("suggested_runbook_ids") or []:
            T.read_knowledge(doc_id=did)
            steps.append("read_knowledge")
    workflow = {"mode": "workflow", "llm_calls": 0, "tool_order": steps, "decision": "draft_or_escalate"}

    agent = await run_judge(alarm_id=alarm_id, guard=True, max_turns=max_turns)
    return {
        "section": "s01",
        "workflow": workflow,
        "agent": {
            "llm_calls": agent["llm_calls"],
            "tool_trace": agent["tool_trace"],
            "final_text": agent["final_text"],
            "prompt_tokens": agent["prompt_tokens"],
            "completion_tokens": agent["completion_tokens"],
        },
        "contrast": f"workflow_llm=0 tools={steps} | agent_llm={agent['llm_calls']}",
    }


def main() -> None:
    out = asyncio.run(run())
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
