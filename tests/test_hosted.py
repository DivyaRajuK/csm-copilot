"""Hosted mode (the public site): visitor keys stay in that visitor's session, nowhere else."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

import csm_copilot.agent as agent
from csm_copilot import settings
from csm_copilot.agent import ToolCall, TurnResult

APP = str(Path(__file__).resolve().parent.parent / "app.py")


class CapturingCopilot:
    provider, model = "claude", "fake"
    clients: list = []

    def __init__(self, client=None, **kwargs):
        CapturingCopilot.clients.append(client)
        self.on_tool_call = None

    def ask(self, q):
        self.on_tool_call("get_portfolio_risk", {})
        return TurnResult(text="**Bottom line:** 5 accounts at risk.", tool_calls=[ToolCall("get_portfolio_risk", {}, False)])


def _hosted_app(monkeypatch) -> AppTest:
    monkeypatch.setenv("CSM_COPILOT_HOSTED", "1")
    return AppTest.from_file(APP, default_timeout=60).run()


def test_server_keys_are_ignored(monkeypatch):
    """A key in the server environment or saved on the server's disk is never offered to visitors."""
    settings._write({"openai": "sk-saved-on-server"})
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-server-env")
    at = _hosted_app(monkeypatch)
    assert not at.exception
    assert at.chat_input[0].disabled
    assert "OPENAI_API_KEY" not in os.environ  # saved keys were not loaded
    assert not at.sidebar.success
    assert not any(e.label == "Settings" for e in at.sidebar.expander)


def test_visitor_key_stays_in_session(monkeypatch):
    CapturingCopilot.clients = []
    monkeypatch.setattr(agent, "make_copilot", lambda provider=None, **kw: CapturingCopilot(**kw))
    at = _hosted_app(monkeypatch)
    at.sidebar.text_input[0].set_value("sk-visitor-key-4242")
    at.sidebar.button[0].click().run()  # "Use key"
    assert not at.exception
    assert any("this session only" in s.value and "…4242" in s.value for s in at.sidebar.success)
    assert not settings.keys_file().exists()  # nothing written to disk
    assert "ANTHROPIC_API_KEY" not in os.environ  # nothing shared with other sessions

    at.chat_input[0].set_value("Which accounts are at risk?").run()
    assert not at.exception
    assert any("5 accounts at risk" in m.value for m in at.markdown)
    assert CapturingCopilot.clients[-1].api_key == "sk-visitor-key-4242"  # the key went straight to the client

    other_visitor = AppTest.from_file(APP, default_timeout=60).run()
    assert other_visitor.chat_input[0].disabled  # a second session does not see it


def test_forget_key(monkeypatch):
    at = _hosted_app(monkeypatch)
    at.sidebar.text_input[0].set_value("sk-visitor-key-4242")
    at.sidebar.button[0].click().run()
    at.button(key="forget_key").click().run()
    assert not at.exception
    assert at.chat_input[0].disabled
    assert at.session_state["session_keys"] == {}
