"""Offline tests for the expansion and advocacy add-on."""

import json

from csm_copilot.__main__ import main
from csm_copilot.data import load_book
from csm_copilot.growth import advocacy_candidates, advocacy_profile, expansion_pipeline, score_expansion
from csm_copilot.health import score_account
from csm_copilot.tools import TOOL_DEFINITIONS, run_tool

book = load_book()


def _types(account):
    return [s["type"] for s in score_expansion(book, account)["signals"]]


def _tool(name, **args):
    text, is_error = run_tool(name, args, book)
    assert not is_error, text
    return json.loads(text)


def test_health_scores_unchanged_by_the_add_on():
    assert {a: score_account(book, a)["score"] for a in ("Riverbend", "Meridian", "Kestrel", "Halcyon")} == {
        "Riverbend": 92, "Meridian": 93, "Kestrel": 93, "Halcyon": 36}


def test_seat_pressure_meridian_and_tied_to_crm():
    e = score_expansion(book, "Meridian")
    assert e["gate"] == "Ready"
    seat = next(s for s in e["signals"] if s["type"] == "Seat pressure")
    assert "211 of 220" in seat["detail"] and seat["in_crm"] == "OPP-905"
    assert e["crm_arr"] == 30_000 and e["est_new_arr"] == 0  # no double counting what the AE already has


def test_plan_ceiling_kestrel():
    e = score_expansion(book, "Kestrel")
    ceiling = next(s for s in e["signals"] if s["type"] == "Plan ceiling")
    assert ceiling["motion"] == "Upgrade Growth to Enterprise"
    assert ceiling["est_arr"] == (950 - 800) * 130 and ceiling["in_crm"] is None


def test_cross_sell_and_new_team_tallgrass():
    types = _types("Tallgrass")
    assert "Module cross-sell" in types and "New team" in types
    mods = [s["module"] for s in score_expansion(book, "Tallgrass")["signals"] if s["type"] == "Module cross-sell"]
    assert "Frontline Mobile" in mods


def test_nurture_fix_first():
    river = score_expansion(book, "Riverbend")
    assert river["gate"] == "Nurture" and any("T-5101" in b for b in river["blockers"])
    granite = score_expansion(book, "Granite Peak")
    assert granite["gate"] == "Nurture" and any("Victor Ames" in b for b in granite["blockers"])


def test_larkspur_redeploy_before_selling():
    e = score_expansion(book, "Larkspur")
    assert e["gate"] == "Nurture"
    assert any(c["type"] == "Unused seats" for c in e["contraction"])
    team = next(s for s in e["signals"] if s["type"] == "New team")
    assert team["est_arr"] == 0 and team["motion"] == "Redeploy unused seats first"


def test_at_risk_and_pre_live_never_get_a_pitch():
    gates = {r["name"]: r["gate"] for r in expansion_pipeline(book)}
    for name in ("Halcyon Logistics", "Juniper Ridge Credit Union", "Willow & Finch Legal", "Saltwater Media"):
        assert gates[name] == "Not now", name
    for name in ("Copperleaf Retail Group", "Sable Creek Dental Partners", "Lumen Ridge Insurance"):
        assert gates[name] == "Not live", name


def test_advocacy_hard_excludes():
    for name in ("Halcyon", "Juniper", "Willow", "Saltwater", "Copperleaf", "Sable Creek"):
        p = advocacy_profile(book, name)
        assert not p["eligible"] and p["excluded_because"], name


def test_advocacy_fatigue_window():
    tall = advocacy_profile(book, "Tallgrass")
    rob = next(c for c in tall["contacts"] if c["name"] == "Rob Delgado")
    assert any("Asked 36 days ago" in w for w in rob["not_eligible_because"])
    assert not tall["eligible"]


def test_case_study_kestrel_with_logo_guardrail():
    p = advocacy_profile(book, "Kestrel")
    assert p["best"]["contact"] == "Aisha Rahman" and p["best"]["ask"] == "Case study"
    assert any("Logo rights not on file" in g for g in p["guardrails"])
    assert any("52%" in q["text"] for q in p["proof"]["quantified"])


def test_riverbend_reference_limited_to_safe_topics():
    p = advocacy_profile(book, "Riverbend")
    assert p["best"]["ask"] == "Reference call"  # open P2 rules out a case study
    assert any("Integrations" in t for t in p["restricted_topics"])
    held = advocacy_candidates(book, "Reference call", industry="healthcare", topic="integrations")
    assert "Riverbend Health" not in [c["account"] for c in held["candidates"]]
    assert any(h["account"] == "Riverbend Health" for h in held["held_back_for_topic"])
    match = advocacy_candidates(book, "Reference call", industry="healthcare", topic="dashboards")
    assert match["candidates"][0]["account"] == "Riverbend Health"


def test_opted_out_contact_never_asked():
    p = advocacy_profile(book, "Riverbend")
    priya = next(c for c in p["contacts"] if c["name"] == "Priya Natarajan")
    assert priya["eligible_for"] == [] and "Opted out of advocacy" in priya["not_eligible_because"]


def test_tools_and_brief():
    names = {t["name"] for t in TOOL_DEFINITIONS}
    assert {"get_expansion_signals", "get_expansion_pipeline", "get_advocacy_profile", "get_advocacy_candidates"} <= names
    brief = _tool("get_account_brief", account="Meridian")
    assert brief["growth"]["expansion"]["gate"] == "Ready"
    assert "growth" not in _tool("get_account_brief", account="Copperleaf")
    pipe = _tool("get_expansion_pipeline")
    assert pipe["arr_in_crm_opportunities"] == 78_000
    bad, is_error = run_tool("get_advocacy_candidates", {"ask_type": "Billboard"}, book)
    assert is_error


def test_cli_flags(capsys):
    assert main(["--expansion"]) == 0
    out = capsys.readouterr().out
    assert "Kestrel Aerospace Supply" in out and "Contraction risks" in out
    assert main(["--advocates"]) == 0
    assert "Aisha Rahman" in capsys.readouterr().out
