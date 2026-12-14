#!/usr/bin/env python3
"""第 2 节：场景→模式选型地图（不调用 LLM）。"""
from __future__ import annotations

# 业务片段、推荐模式、不推荐的默认做法、后续章节
ROWS = [
    ("字段归一、定级", "脚本 / 规则", "ReAct", "第 1 / 4 节 A"),
    ("按类型固定检索规程", "Routing + 检索", "让模型决定要不要搜", "第 4 节 A"),
    ("措辞多变、依据是否足够", "工具循环（Agent）", "无预算死循环", "第 3 节"),
    ("要压误报、依据可引用", "+ Evaluator/Verifier", "无限反思", "第 4 节 C"),
    ("子任务个数事先不知", "Orchestrator-workers", "按岗位拆经理 Agent", "第 4 节"),
    ("不可信输入 / 工具描述", "模式之上加 Guard", "只改 system prompt", "第 5–6 节"),
    ("高危建单 / 变更窗", "Workflow 闸门 + HITL", "模型自行批准", "第 6–7 节"),
    ("用 AI 改助手代码", "Spec→测试→CI", "无测试 vibe 合并", "第 7 节"),
]


def main() -> None:
    print("=== S02 Pattern Map (no LLM) ===\n")
    print("| 业务片段 | 推荐模式 | 不推荐默认 | 后面哪节 |")
    print("| --- | --- | --- | --- |")
    for row in ROWS:
        print("| " + " | ".join(row) + " |")

    print("\n--- Decision tree (mermaid) ---")
    print(
        """```mermaid
flowchart TD
  A[步骤与失败路径可枚举？] -->|是| B[脚本 / Workflow]
  A -->|否| C[单 Agent + 预算 + 人审够用？]
  C -->|是| D[工具循环 / Agent]
  C -->|否| E[Orchestrator-workers 慎用]
```"""
    )
    print("\nOK: mapping printed (section does not run agent loop).")


if __name__ == "__main__":
    main()
