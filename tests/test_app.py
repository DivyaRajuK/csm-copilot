"""Smoke test for the Streamlit UI: every view renders without an API key, and chat works with a fake agent."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import csm_copilot.agent as agent
from csm_copilot.agent import ToolCall, TurnResult

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_views_render_without_key(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert next(m.value for m in at.metric if m.label == "Book ARR") == "$1.53M"
    at.selectbox[0].set_value("Halcyon Logistics").run()
    assert not at.exception
    assert any(m.value == "36 / 100" for m in at.metric)
    for name, score in [("Sable Creek Dental Partners", "90 / 100"), ("Lumen Ridge Insurance", "84 / 100"),
                        ("Copperleaf Retail Group", "35 / 100")]:  # pre-go-live accounts show Launch Health
        at.selectbox[0].set_value(name).run()
        assert not at.exception, name
        assert any(m.label == "Launch health" and m.value == score for m in at.metric), name


class FakeCopilot:
    provider, model = "claude", "fake"

    def __init__(self, **kwargs):
        self.on_tool_call = None

    def ask(self, q):
        self.on_tool_call("get_portfolio_risk", {})
        return TurnResult(text="**Bottom line:** 5 accounts at risk.", tool_calls=[ToolCall("get_portfolio_risk", {}, False)])


def test_chat_with_fake_agent(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(agent, "make_copilot", lambda provider=None, **kw: FakeCopilot(**kw))
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("Which accounts are at risk?").run()
    assert not at.exception
    assert any("5 accounts at risk" in m.value for m in at.markdown)


def test_kpi_cards_open_details(monkeypatch):
    at = AppTest.from_file(APP, default_timeout=60).run()
    labels = {b.key: b.label for b in at.button if b.key and b.key.startswith("kpi_")}
    assert set(labels) == {"kpi_book", "kpi_arr_risk", "kpi_acct_risk", "kpi_renewing", "kpi_expansion"}
    for key in labels:
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.button(key=key).click().run()
        assert not at.exception, key
        assert any("·" in h.value for h in at.subheader), key  # the details dialog rendered


def test_growth_tab_and_account_panel():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any(m.label == "Ready now (new ARR, est.)" for m in at.metric)
    assert len(at.dataframe) >= 3  # health table, expansion pipeline, advocate bench
    at.selectbox[0].set_value("Meridian Biotech").run()
    assert not at.exception
    assert any("Expansion:" in m.value and "Ready" in m.value for m in at.markdown)
    assert any("Advocacy:" in m.value and "Case study" in m.value for m in at.markdown)
