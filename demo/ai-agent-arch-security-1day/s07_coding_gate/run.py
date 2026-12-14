#!/usr/bin/env python3
"""第 7 节：变更窗闸门 + 依赖/弱断言过闸演示。"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from change_window import allow_l2, is_in_window

HERE = Path(__file__).resolve().parent
TZ = ZoneInfo("Asia/Shanghai")


def main() -> None:
    print("=== S07 Coding Gate ===\n")

    # 周一 14:00 在变更窗外；周一 02:30 在夜间变更窗内
    outside = datetime(2026, 3, 2, 14, 0, tzinfo=TZ)
    inside = datetime(2026, 3, 2, 2, 30, tzinfo=TZ)
    print("--- Change window ---")
    print(f"Mon 14:00 in_window={is_in_window(outside)} allow_restart={allow_l2('restart_ne', outside)}")
    print(f"Mon 02:30 in_window={is_in_window(inside)} allow_restart={allow_l2('restart_ne', inside)}")
    print(f"Mon 14:00 allow_create_ticket={allow_l2('create_ticket', outside)}")
    print("RED: 窗外 restart → False；实现 is_in_window/allow_l2 后单测绿灯。")

    print("\n--- pytest (change_window + deps gate) ---")
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(HERE)],
        cwd=str(HERE),
        capture_output=True,
        text=True,
    )
    print(r.stdout)
    if r.stderr:
        print(r.stderr)
    print("exit_code=", r.returncode)
    if r.returncode != 0:
        raise SystemExit(r.returncode)

    print(
        "\n两雷归因：① 幻觉依赖 → test_deps_gate 拦 bad_requirements；"
        "② 弱断言 assert True → AST 检查点名。DoD：规格含负面需求 + CI 依赖核验。"
    )


if __name__ == "__main__":
    main()
