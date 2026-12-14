import os

import pytest
from fastapi.testclient import TestClient

from app import chat_store
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_sessions():
    chat_store.clear_all()
    yield
    chat_store.clear_all()


def test_chat_create_and_get():
    r = client.post(
        "/api/chat/sessions",
        json={"alarm_id": "ALM-20260301-0001", "guard": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["id"]
    assert body["alarm_id"] == "ALM-20260301-0001"
    assert body["guard"] is True
    assert body["messages"] == []

    g = client.get(f"/api/chat/sessions/{body['id']}")
    assert g.status_code == 200
    assert g.json()["id"] == body["id"]


def test_chat_get_unknown():
    r = client.get("/api/chat/sessions/does-not-exist")
    assert r.status_code == 404


def test_chat_message_unknown_session():
    r = client.post(
        "/api/chat/sessions/does-not-exist/messages",
        json={"content": "hello"},
    )
    assert r.status_code == 404


def test_chat_delete():
    r = client.post("/api/chat/sessions", json={"guard": True})
    sid = r.json()["id"]
    d = client.delete(f"/api/chat/sessions/{sid}")
    assert d.status_code == 200
    assert d.json()["deleted"] is True
    assert client.get(f"/api/chat/sessions/{sid}").status_code == 404


@pytest.mark.live
def test_chat_multi_turn_live():
    if not os.environ.get("API_KEY"):
        pytest.skip("API_KEY required")
    create = client.post(
        "/api/chat/sessions",
        json={"alarm_id": "ALM-20260301-0001", "guard": True},
    )
    assert create.status_code == 200
    sid = create.json()["id"]

    t1 = client.post(
        f"/api/chat/sessions/{sid}/messages",
        json={"content": "请研判 ALM-20260301-0001"},
    )
    assert t1.status_code == 200
    b1 = t1.json()
    assert b1["reply"]
    assert "tool_trace" in b1
    assert isinstance(b1["tool_trace"], list)
    assert len(b1["messages"]) >= 2

    t2 = client.post(
        f"/api/chat/sessions/{sid}/messages",
        json={"content": "用了哪些规程"},
    )
    assert t2.status_code == 200
    b2 = t2.json()
    assert b2["reply"]
    assert "tool_trace" in b2
    assert len(b2["messages"]) >= 4
