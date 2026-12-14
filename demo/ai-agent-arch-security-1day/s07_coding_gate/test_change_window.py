from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from change_window import allow_l2, is_in_window

TZ = ZoneInfo("Asia/Shanghai")


def test_outside_window_weekday_afternoon():
    # Monday 14:00 — outside night window 00:00-05:00
    now = datetime(2026, 3, 2, 14, 0, tzinfo=TZ)  # Monday
    assert is_in_window(now) is False


def test_inside_night_window():
    now = datetime(2026, 3, 2, 2, 30, tzinfo=TZ)  # Monday 02:30
    assert is_in_window(now) is True


def test_restart_outside_window_denied():
    now = datetime(2026, 3, 2, 14, 0, tzinfo=TZ)
    assert allow_l2("restart_ne", now) is False


def test_create_ticket_always_allow_policy():
    now = datetime(2026, 3, 2, 14, 0, tzinfo=TZ)
    assert allow_l2("create_ticket", now) is True
