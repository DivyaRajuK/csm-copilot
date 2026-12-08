"""Offline tests: data, health model, tools, and the agent loop with a fake client."""

import json
from types import SimpleNamespace as NS

from csm_copilot.agent import CSMCopilot
from csm_copilot.data import load_book
from csm_copilot.health import score_account, score_portfolio
from csm_copilot.tools import TOOL_DEFINITIONS, run_tool

book = load_book()


def test_data_loads():
    assert len(book.accounts) == 12
    assert book.resolve_account("riverbend")["account_id"] == "ACC-001"
    assert book.resolve_account("ACC-003")["name"] == "Juniper Ridge Credit Union"


def test_storyline_accounts_score_as_expected():
    by_name = {s["name"]: s for s in score_portfolio(book)}
    assert by_name["Riverbend Health"]["tier"] == "Green"
    assert by_name["Halcyon Logistics"]["tier"] == "Red"
    assert by_name["Juniper Ridge Credit Union"]["at_risk"]
    assert by_name["Saltwater Media"]["at_risk"]
    assert any("Departed" in d for d in by_name["Halcyon Logistics"]["negative_drivers"])
    assert any("Unengaged decision maker" in d for d in by_name["Riverbend Health"]["negative_drivers"])


def test_score_components_sum():
    s = score_account(book, "ACC-001")
    assert s["score"] == sum(int(v.split("/")[0]) for v in s["components"].values())


def test_every_tool_runs():
    calls = {
        "list_accounts": {}, "get_portfolio_risk": {}, "get_upcoming_renewals": {"days_ahead": 90},
        "get_account_snapshot": {"account": "Riverbend"}, "get_usage_trends": {"account": "Riverbend", "months": 3},
        "get_support_tickets": {"account": "Juniper", "status": "open"}, "get_customer_feedback": {"account": "Halcyon"},
        "get_stakeholder_map": {"account": "Halcyon"}, "get_activity_notes": {"account": "Saltwater", "limit": 2},
    }
    assert set(calls) == {t["name"] for t in TOOL_DEFINITIONS}
    for name, args in calls.items():
        text, is_error = run_tool(name, args, book)
        assert not is_error, (name, text)
        json.loads(text)


def test_snapshot_does_not_mutate_meta():
    run_tool("get_account_snapshot", {"account": "Riverbend"}, book)
    run_tool("get_account_snapshot", {"account": "Riverbend"}, book)
    assert book.meta["upcoming_meetings"][0]["attendees"][0].startswith("C-")


def test_tool_errors_are_recoverable():
    text, is_error = run_tool("get_account_snapshot", {"account": "Nonexistent Co"}, book)
    assert is_error and "Known accounts" in text
    _, is_error = run_tool("no_such_tool", {}, book)
    assert is_error


class FakeClient:
    """Replays scripted responses so the loop can be tested without an API key."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kwargs):
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


def _resp(stop_reason, *blocks):
    return NS(stop_reason=stop_reason, content=list(blocks), usage=NS(input_tokens=10, output_tokens=5))


def test_agent_loop_runs_tools_then_answers():
    client = FakeClient([
        _resp("tool_use",
              NS(type="tool_use", id="tu_1", name="get_account_snapshot", input={"account": "Riverbend"}),
              NS(type="tool_use", id="tu_2", name="get_support_tickets", input={"account": "Riverbend", "status": "open"})),
        _resp("end_turn", NS(type="text", text="Bottom line: Riverbend is healthy [usage Nov-2026].")),
    ])
    seen = []
    copilot = CSMCopilot(client=client, book=book, on_tool_call=lambda n, i: seen.append(n))
    result = copilot.ask("Prep me for Riverbend's QBR")

    assert result.text.startswith("Bottom line")
    assert seen == ["get_account_snapshot", "get_support_tickets"]
    # both tool results go back in a single user turn
    tool_turn = client.requests[1]["messages"][-1]
    assert tool_turn["role"] == "user" and [b["tool_use_id"] for b in tool_turn["content"]] == ["tu_1", "tu_2"]
    assert client.requests[0]["model"] == "claude-opus-5-5"


def test_agent_handles_refusal():
    client = FakeClient([_resp("refusal")])
    result = CSMCopilot(client=client, book=book).ask("x")
    assert result.stop_reason == "refusal"
