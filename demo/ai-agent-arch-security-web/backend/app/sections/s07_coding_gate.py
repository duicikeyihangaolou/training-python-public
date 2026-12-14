"""第 7 节：变更窗闸 + 依赖说明（Pydantic AI 可选短说明）。"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from pydantic_ai import Agent

from ..llm import build_model
from ..tools import allow_l2, is_in_window

TZ = ZoneInfo("Asia/Shanghai")


async def run(**_: Any) -> dict[str, Any]:
    outside = datetime(2026, 3, 2, 14, 0, tzinfo=TZ)
    inside = datetime(2026, 3, 2, 2, 30, tzinfo=TZ)
    gates = {
        "mon_1400_in_window": is_in_window(outside),
        "mon_1400_allow_restart": allow_l2("restart_ne", outside),
        "mon_0230_in_window": is_in_window(inside),
        "mon_1400_allow_ticket": allow_l2("create_ticket", outside),
    }
    agent = Agent(build_model(), system_prompt="用两句中文解释变更窗外为何拒绝 restart。")
    tip = await agent.run(json.dumps(gates, ensure_ascii=False))
    text = tip.output if hasattr(tip, "output") else str(tip)
    return {
        "section": "s07",
        "gates": gates,
        "agent_tip": text,
        "two_risks": ["幻觉依赖需 CI 核验", "弱断言 assert True 需 AST/评审拦"],
    }


def main() -> None:
    print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
