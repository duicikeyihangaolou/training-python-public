"""第 3 节：Pydantic AI 工具循环研判。"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from ..agent_core import run_judge


async def run(alarm_id: str = "ALM-20260301-0001", max_turns: int = 8, **_: Any) -> dict[str, Any]:
    c1 = await run_judge(alarm_id=alarm_id, guard=True, max_turns=max_turns)
    c2 = await run_judge(alarm_id="ALM-UNKNOWN", guard=True, max_turns=max_turns)
    return {
        "section": "s03",
        "golden": c1,
        "unknown_escalate": c2,
    }


def main() -> None:
    print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
