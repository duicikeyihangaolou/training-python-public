"""第 2 节：场景→模式表（可不调模型）。"""
from __future__ import annotations

import asyncio
import json
from typing import Any

ROWS = [
    {"fragment": "字段归一、定级", "pattern": "脚本/规则"},
    {"fragment": "按类型检索规程", "pattern": "Routing"},
    {"fragment": "依据是否足够", "pattern": "工具循环 Agent"},
    {"fragment": "压误报", "pattern": "Evaluator/Verifier"},
    {"fragment": "子任务未知", "pattern": "Orchestrator-workers"},
    {"fragment": "不可信输入", "pattern": "Guard"},
    {"fragment": "高危建单", "pattern": "HITL + 变更窗"},
    {"fragment": "AI 改代码", "pattern": "Spec→CI"},
]


async def run(**_: Any) -> dict[str, Any]:
    return {
        "section": "s02",
        "rows": ROWS,
        "note": "Pydantic AI 不强制用于本节；选型地图为结构化输出。",
        "mermaid": "flowchart TD; A[可枚举?] -->|是| B[Workflow]; A -->|否| C[Agent+预算]",
    }


def main() -> None:
    print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
