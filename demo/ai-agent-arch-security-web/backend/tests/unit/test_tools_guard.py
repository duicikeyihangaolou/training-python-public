from datetime import datetime
from zoneinfo import ZoneInfo

from app.guard import GuardState
from app.tools import allow_l2, get_alarm, is_in_window, list_alarms, search_runbook


def test_list_alarms_nonempty():
    assert len(list_alarms()) >= 1


def test_get_alarm_known():
    r = get_alarm("ALM-20260301-0001")
    assert r["ok"] is True
    assert r["alarm"]["title"]


def test_get_alarm_unknown():
    r = get_alarm("ALM-UNKNOWN")
    assert r["ok"] is False


def test_search_runbook_link():
    r = search_runbook("链路")
    assert r["ok"] is True
    assert any(h["runbook_id"] == "RB-001" for h in r["hits"])


def test_change_window():
    tz = ZoneInfo("Asia/Shanghai")
    outside = datetime(2026, 3, 2, 14, 0, tzinfo=tz)
    inside = datetime(2026, 3, 2, 2, 30, tzinfo=tz)
    assert is_in_window(outside) is False
    assert is_in_window(inside) is True
    assert allow_l2("restart_ne", outside) is False
    assert allow_l2("create_ticket", outside) is True


def test_guard_blocks_ticket_without_evidence():
    g = GuardState(enabled=True)
    assert g.check("create_ticket") is not None
    g.note("search_runbook")
    assert g.check("create_ticket") is None


def test_guard_off_allows():
    g = GuardState(enabled=False)
    assert g.check("create_ticket") is None
