from app import chat_store


def setup_function() -> None:
    chat_store.clear_all()


def test_create_session():
    s = chat_store.create_session(alarm_id="ALM-20260301-0001", guard=True)
    assert s.id
    assert s.alarm_id == "ALM-20260301-0001"
    assert s.guard is True
    assert s.messages == []
    assert s.history == []
    pub = s.public()
    assert pub["id"] == s.id
    assert pub["messages"] == []


def test_get_and_append_roundtrip():
    s = chat_store.create_session(guard=False)
    got = chat_store.get_session(s.id)
    assert got is s
    s.messages.append({"role": "user", "content": "hi"})
    s.messages.append({"role": "assistant", "content": "hello", "tool_trace": []})
    again = chat_store.get_session(s.id)
    assert again is not None
    assert len(again.messages) == 2


def test_unknown_id():
    assert chat_store.get_session("no-such-id") is None
    assert chat_store.delete_session("no-such-id") is False


def test_delete_session():
    s = chat_store.create_session()
    assert chat_store.delete_session(s.id) is True
    assert chat_store.get_session(s.id) is None
