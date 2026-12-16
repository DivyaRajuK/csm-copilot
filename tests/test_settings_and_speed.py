"""Saved API keys, the one-call account brief, depth presets, and readable errors in the web app."""

import json
import os
import stat
from pathlib import Path

from streamlit.testing.v1 import AppTest

import csm_copilot.agent as agent
from csm_copilot import settings
from csm_copilot.data import load_book
from csm_copilot.tools import run_tool

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_save_load_remove_key(isolated_settings):
    settings.save_key("gemini", "  AIza-test-key-1234  ")
    path = settings.keys_file()
    assert path.parent == isolated_settings
    assert json.loads(path.read_text()) == {"gemini": "AIza-test-key-1234"}
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert os.environ["GEMINI_API_KEY"] == "AIza-test-key-1234"
    assert settings.mask("AIza-test-key-1234") == "…1234"
    settings.remove_key("gemini")
    assert settings.load_keys() == {} and "GEMINI_API_KEY" not in os.environ


def test_environment_key_wins_over_saved(monkeypatch):
    settings.save_key("openai", "saved-key-0000")
    monkeypatch.setenv("OPENAI_API_KEY", "env-key-9999")
    assert settings.apply_saved_keys() == []
    assert os.environ["OPENAI_API_KEY"] == "env-key-9999"


def test_saved_key_fills_empty_environment(monkeypatch):
    settings._write({"claude": "sk-saved-1111"})
    assert settings.apply_saved_keys() == ["claude"]
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-saved-1111"


def test_account_brief_is_one_call():
    book = load_book()
    text, is_error = run_tool("get_account_brief", {"account": "Riverbend"}, book)
    brief = json.loads(text)
    assert not is_error
    assert {"snapshot", "usage", "support_tickets", "customer_feedback", "stakeholders", "activity_notes"} <= set(brief)
    assert "launch_plan" not in brief
    launch = json.loads(run_tool("get_account_brief", {"account": "Sable Creek"}, book)[0])
    assert launch["sales_handoff"]["handoff"]["commitments"][1]["id"] == "CM-2"


def test_depth_presets(monkeypatch):
    from types import SimpleNamespace as NS

    fake = NS(models=NS(generate_content=None))
    assert agent.make_copilot("gemini", depth="fast", client=fake).config.thinking_config.thinking_level.lower() == "low"
    c = agent.make_copilot("claude", depth="thorough", client=NS())
    assert c.effort == "high"
    assert agent.make_copilot("claude", depth="fast", effort="max", client=NS()).effort == "max"  # explicit wins


def test_save_key_from_sidebar():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.text_input[0].set_value("sk-from-the-form-4242")
    at.sidebar.button[0].click().run()  # "Save key"
    assert not at.exception
    assert settings.load_keys() == {"claude": "sk-from-the-form-4242"}
    assert any("saved on this computer" in s.value for s in at.sidebar.success)


class FailingCopilot:
    provider, model = "gemini", "fake"

    def __init__(self, **kwargs):
        self.on_tool_call = None

    def ask(self, q):
        raise RuntimeError("429 RESOURCE_EXHAUSTED. You exceeded your current quota.")


def test_api_error_is_explained_not_hidden(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(agent, "make_copilot", lambda provider=None, **kw: FailingCopilot(**kw))
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["engine"] = "Gemini"
    at.run()
    at.chat_input[0].set_value("Prep me for Riverbend").run()
    assert not at.exception
    errors = " ".join(e.value for e in at.error)
    assert "rate limit or quota" in errors and "RESOURCE_EXHAUSTED" in errors
