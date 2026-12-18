"""Chat over Server-Sent Events: visitor keys stay per request, conversations keep context."""

import json
import os
import threading

import pytest
from fastapi.testclient import TestClient

from csm_copilot import settings
from csm_copilot.agent import ToolCall, TurnResult
from csm_copilot.api import chat as chat_mod
from csm_copilot.api import create_app


class FakeAgent:
    """Stands in for make_copilot's agents; records what it was given."""

    instances: list = []

    def __init__(self, client=None, **kwargs):
        self.client = client
        self.first_client = client
        self.on_tool_call = None
        self.model = "fake-model"
        self.questions: list[str] = []
        self.fail_with: Exception | None = None
        FakeAgent.instances.append(self)

    def ask(self, q):
        self.questions.append(q)
        if FakeAgent.raise_next:
            e, FakeAgent.raise_next = FakeAgent.raise_next, None
            raise e
        self.on_tool_call("get_portfolio_risk", {})
        return TurnResult(text="**Bottom line:** 5 accounts at risk.", tool_calls=[ToolCall("get_portfolio_risk", {}, False)],
                          input_tokens=10, output_tokens=5)

    raise_next: Exception | None = None


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("CSM_COPILOT_HOSTED", "1")
    FakeAgent.instances = []
    FakeAgent.raise_next = None
    monkeypatch.setattr(chat_mod, "make_copilot", lambda provider=None, **kw: FakeAgent(**kw))
    return TestClient(create_app(static_dir=None))


def events(resp) -> list[tuple[str, dict]]:
    out = []
    for block in resp.text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((lines["event"], json.loads(lines["data"])))
    return out


def post(client, message="Which accounts are at risk?", key="sk-visitor-4242", **body):
    headers = {"X-Provider-Key": key} if key else {}
    return client.post("/api/chat", json={"message": message, "provider": "claude", "depth": "fast", **body}, headers=headers)


def test_streams_tool_call_then_answer(client):
    r = post(client)
    assert r.headers["content-type"].startswith("text/event-stream")
    ev = events(r)
    assert [e for e, _ in ev] == ["tool_call", "answer", "done"]
    assert ev[0][1] == {"name": "get_portfolio_risk", "args": {}}
    assert ev[1][1]["text"] == "**Bottom line:** 5 accounts at risk." and ev[1][1]["model"] == "fake-model"
    assert ev[1][1]["input_tokens"] == 10 and ev[2][1]["new_conversation"] is True


def test_hosted_ignores_server_keys(client, monkeypatch):
    settings._write({"claude": "sk-saved-on-server"})
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-server-env")
    ev = events(post(client, key=None))
    assert [e for e, _ in ev] == ["error", "done"]
    assert "Add your Claude API key" in ev[0][1]["hint"]
    assert FakeAgent.instances == []


def test_visitor_key_reaches_client_only(client):
    ev = events(post(client))
    agent = FakeAgent.instances[-1]
    assert agent.first_client.api_key == "sk-visitor-4242"
    assert "sk-visitor-4242" not in os.environ.values()
    assert not settings.keys_file().exists()
    conv = client.app.state.conversations.get(ev[-1][1]["conversation_id"])
    assert conv.copilot.client is None and conv.copilot.on_tool_call is None


def test_followup_keeps_context(client):
    cid = events(post(client, "first"))[-1][1]["conversation_id"]
    ev = events(post(client, "second", conversation_id=cid))
    assert ev[-1][1] == {"conversation_id": cid, "new_conversation": False}
    assert len(FakeAgent.instances) == 1 and FakeAgent.instances[0].questions == ["first", "second"]


def test_unknown_conversation_starts_fresh(client):
    ev = events(post(client, conversation_id="deadbeef"))
    assert ev[1][0] == "answer"
    assert ev[-1][1]["new_conversation"] is True and ev[-1][1]["conversation_id"] != "deadbeef"


def test_rejected_key_then_recovers(client):
    class Rejected(Exception):
        status_code = 401

    cid = events(post(client, "first"))[-1][1]["conversation_id"]
    FakeAgent.raise_next = Rejected("invalid x-api-key")
    ev = events(post(client, "second", conversation_id=cid))
    assert [e for e, _ in ev] == ["error", "done"]
    assert "was rejected" in ev[0][1]["hint"] and "Forget key" in ev[0][1]["hint"]
    assert "invalid x-api-key" in ev[0][1]["detail"]
    ev = events(post(client, "third", key="sk-new-key-9999", conversation_id=cid))
    assert ev[1][0] == "answer" and ev[-1][1]["conversation_id"] == cid


def test_quota_error_is_explained_not_hidden(client):
    FakeAgent.raise_next = RuntimeError("429 RESOURCE_EXHAUSTED. You exceeded your current quota.")
    ev = events(client.post("/api/chat", json={"message": "Prep me for Riverbend", "provider": "gemini", "depth": "fast"},
                            headers={"X-Provider-Key": "sk-visitor-4242"}))
    assert [e for e, _ in ev] == ["error", "done"]
    assert "rate limit or quota" in ev[0][1]["hint"]
    assert "RESOURCE_EXHAUSTED" in ev[0][1]["detail"]


def test_busy_limit(client):
    client.app.state.chat_slots = threading.Semaphore(0)
    ev = events(post(client))
    assert ev[0] == ("error", {"hint": "Copilot is busy right now. Try again in a moment.", "detail": ""})
    assert FakeAgent.instances == []


def test_store_ttl_and_cap():
    store = chat_mod.ConversationStore(ttl_s=0)
    c = store.create("claude", "fast")
    assert store.get(c.id) is None
    store = chat_mod.ConversationStore(max_items=2)
    a, b = store.create("claude", "fast"), store.create("claude", "fast")
    store.create("claude", "fast")
    assert store.get(a.id) is None and store.get(b.id) is not None


def test_fake_engine_gated(client, monkeypatch):
    assert "fake" not in [e["id"] for e in client.get("/api/meta").json()["engines"]]
    assert post(client, provider="fake").status_code == 422
    monkeypatch.setenv("CSM_COPILOT_FAKE_ENGINE", "1")
    assert "fake" in [e["id"] for e in client.get("/api/meta").json()["engines"]]
    ev = events(post(client, provider="fake", key="test"))
    assert [e for e, _ in ev] == ["tool_call", "answer", "done"] and "[T-5101]" in ev[1][1]["text"]


def test_local_mode_uses_environment_key(monkeypatch):
    monkeypatch.delenv("CSM_COPILOT_HOSTED", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-local-env")
    assert chat_mod.resolve_key("claude", None, hosted=False) == "sk-local-env"
    assert chat_mod.resolve_key("claude", None, hosted=True) is None
    assert chat_mod.resolve_key("claude", " sk-header ", hosted=True) == "sk-header"
