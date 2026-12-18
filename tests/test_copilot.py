"""Offline tests: data, health model, tools, and the agent loop with a fake client."""

import json
from types import SimpleNamespace as NS

from csm_copilot.agent import CSMCopilot
from csm_copilot.data import load_book
from csm_copilot.health import score_account, score_portfolio
from csm_copilot.tools import TOOL_DEFINITIONS, run_tool

book = load_book()


def test_data_loads():
    assert len(book.accounts) == 14  # 12 live accounts + 2 in onboarding/implementation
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
        "get_account_brief": {"account": "Copperleaf"}, "get_account_snapshot": {"account": "Riverbend"}, "get_usage_trends": {"account": "Riverbend", "months": 3},
        "get_support_tickets": {"account": "Juniper", "status": "open"}, "get_customer_feedback": {"account": "Halcyon"},
        "get_stakeholder_map": {"account": "Halcyon"}, "get_activity_notes": {"account": "Saltwater", "limit": 2},
        "get_sales_handoff": {"account": "Sable Creek"}, "get_launch_plan": {"account": "Copperleaf"}, "get_launch_risk": {},
        "get_expansion_signals": {"account": "Meridian"}, "get_expansion_pipeline": {},
        "get_advocacy_profile": {"account": "Kestrel"},
        "get_advocacy_candidates": {"ask_type": "Reference call", "industry": "healthcare", "topic": "integrations"},
        "get_daily_plan": {"date": "2026-12-09"},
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


# --- Gemini engine ------------------------------------------------------------

from google.genai import types as gtypes  # noqa: E402

from csm_copilot.agent import default_provider, make_copilot  # noqa: E402
from csm_copilot.gemini_agent import GeminiCopilot  # noqa: E402


class FakeGemini:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.models = NS(generate_content=self._generate)

    def _generate(self, **kwargs):
        self.requests.append({**kwargs, "contents": list(kwargs["contents"])})
        return self.responses.pop(0)


def _gresp(finish, parts, calls=None, text=None):
    content = gtypes.Content(role="model", parts=parts)
    return NS(
        candidates=[NS(content=content, finish_reason=NS(name=finish))],
        function_calls=calls,
        text=text,
        usage_metadata=NS(prompt_token_count=10, candidates_token_count=5, thoughts_token_count=3),
    )


def test_gemini_loop_runs_tools_then_answers():
    fc1 = gtypes.FunctionCall(id="c1", name="get_account_snapshot", args={"account": "Riverbend"})
    fc2 = gtypes.FunctionCall(id="c2", name="get_account_snapshot", args={"account": "Nope Inc"})
    model_turn = [gtypes.Part(function_call=fc1, thought_signature=b"sig"), gtypes.Part(function_call=fc2)]
    client = FakeGemini([
        _gresp("STOP", model_turn, calls=[fc1, fc2]),
        _gresp("STOP", [gtypes.Part(text="Bottom line: healthy.")], text="Bottom line: healthy."),
    ])
    copilot = GeminiCopilot(client=client, book=book)
    result = copilot.ask("Prep me for Riverbend")

    assert result.text == "Bottom line: healthy."
    assert [c.name for c in result.tool_calls] == ["get_account_snapshot", "get_account_snapshot"]
    assert [c.is_error for c in result.tool_calls] == [False, True]
    second = client.requests[1]["contents"]
    assert second[1].parts[0].thought_signature == b"sig"  # model turn kept intact
    replies = second[2].parts
    assert [p.function_response.id for p in replies] == ["c1", "c2"]
    assert "error" in replies[1].function_response.response
    assert result.input_tokens == 20 and result.output_tokens == 16


def test_gemini_safety_block():
    client = FakeGemini([_gresp("SAFETY", [])])
    assert "declined" in GeminiCopilot(client=client, book=book).ask("x").text


def test_provider_selection(monkeypatch):
    for k in ("CSM_COPILOT_PROVIDER", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert default_provider() == "claude"
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert default_provider() == "gemini"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert default_provider() == "claude"
    monkeypatch.setenv("CSM_COPILOT_PROVIDER", "gemini")
    assert default_provider() == "gemini"
    assert make_copilot("gemini", client=FakeGemini([]), book=book).provider == "gemini"


# --- OpenAI engine ------------------------------------------------------------

from csm_copilot.openai_agent import OpenAICopilot  # noqa: E402


class FakeOpenAI:
    def __init__(self, scripted):
        self._queue = list(scripted)
        self.requests = []
        self.responses = NS(create=self._create)  # client.responses.create(...)

    def _create(self, **kwargs):
        self.requests.append({**kwargs, "input": list(kwargs["input"])})
        return self._queue.pop(0)


def _oresp(output, text="", status="completed"):
    return NS(output=output, output_text=text, status=status, incomplete_details=None,
              usage=NS(input_tokens=10, output_tokens=5))


def test_openai_loop_runs_tools_then_answers():
    reasoning = NS(type="reasoning", id="rs_1")
    c1 = NS(type="function_call", name="get_portfolio_risk", arguments="{}", call_id="call_1")
    c2 = NS(type="function_call", name="get_stakeholder_map", arguments='{"account": "Halcyon"}', call_id="call_2")
    c3 = NS(type="function_call", name="get_usage_trends", arguments="{not json", call_id="call_3")
    final = NS(type="message", content=[NS(type="output_text", text="Five accounts are at risk.")])
    client = FakeOpenAI([_oresp([reasoning, c1, c2, c3]), _oresp([final], text="Five accounts are at risk.")])
    seen = []
    copilot = OpenAICopilot(client=client, book=book, on_tool_call=lambda n, i: seen.append(n))
    result = copilot.ask("Which accounts are at risk?")

    assert result.text == "Five accounts are at risk."
    assert seen == ["get_portfolio_risk", "get_stakeholder_map"]
    assert [c.is_error for c in result.tool_calls] == [False, False, True]
    first = client.requests[0]
    assert first["input"][0]["role"] == "developer" and "temperature" not in first
    second = client.requests[1]["input"]
    assert second[2] is reasoning  # reasoning item passed back unchanged
    outputs = [i for i in second if isinstance(i, dict) and i.get("type") == "function_call_output"]
    assert [o["call_id"] for o in outputs] == ["call_1", "call_2", "call_3"]
    assert first["tools"][0]["type"] == "function" and "parameters" in first["tools"][0]


def test_openai_provider_selection(monkeypatch):
    for k in ("CSM_COPILOT_PROVIDER", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    assert default_provider() == "openai"
    assert make_copilot("openai", client=FakeOpenAI([]), book=book).provider == "openai"
