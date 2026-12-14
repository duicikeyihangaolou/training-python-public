import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_alarms():
    r = client.get("/api/alarms")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) >= 1
    assert "alarm_id" in data[0]


def test_list_sections():
    r = client.get("/api/sections")
    assert r.status_code == 200
    ids = {x["id"] for x in r.json()}
    assert {"s01", "s02", "s03", "s04", "s05", "s06", "s07"} <= ids


def test_section_s02_no_llm():
    r = client.post("/api/sections/s02/run", json={})
    assert r.status_code == 200
    assert r.json()["section"] == "s02"


@pytest.mark.live
def test_create_run_live():
    if not os.environ.get("API_KEY"):
        pytest.skip("API_KEY required")
    r = client.post(
        "/api/runs",
        json={"alarm_id": "ALM-20260301-0001", "max_turns": 6, "guard": True, "mode": "judge"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["id"]
    assert "final_text" in body
    assert "tool_trace" in body
    detail = client.get(f"/api/runs/{body['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == body["id"]
