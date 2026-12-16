"""Offline tests for the onboarding and implementation add-on (Launch Health and launch tools)."""

import json
import shutil

from csm_copilot.data import load_book
from csm_copilot.health import score_account, score_launches
from csm_copilot.tools import run_tool

book = load_book()


def _tool(name, **args):
    text, is_error = run_tool(name, args, book)
    assert not is_error, text
    return json.loads(text)


def test_stages():
    assert book.stage("ACC-004") == "Implementation"
    assert book.stage("ACC-013") == "Onboarding"
    assert book.stage("ACC-014") == "Implementation"
    assert book.stage("ACC-001") == "Adoption"
    assert [s["name"] for s in score_launches(book)] == [
        "Copperleaf Retail Group", "Lumen Ridge Insurance", "Sable Creek Dental Partners"]


def test_pre_live_accounts_use_launch_health_and_live_accounts_do_not():
    assert score_account(book, "Copperleaf")["model"] == "Launch health"
    riverbend = score_account(book, "Riverbend")
    assert riverbend["model"] == "Account health" and riverbend["score"] == 92  # v1 score unchanged


def test_launch_score_components_sum():
    for s in score_launches(book):
        assert s["score"] == sum(int(v.split("/")[0]) for v in s["components"].values())
        assert set(s["components"]) == {"schedule", "milestones", "blockers", "engagement", "scope"}


def test_copperleaf_stalled_implementation():
    s = score_account(book, "Copperleaf")
    assert s["tier"] == "Red" and s["at_risk"]
    assert s["launch"]["go_live_slip_days"] == 135
    assert any("customer-owned: M-0404" in d for d in s["negative_drivers"])
    plan = _tool("get_launch_plan", account="Copperleaf")
    assert [b["milestone_id"] for b in plan["open_blockers"]] == ["M-0404"]
    assert plan["remaining_path_to_go_live"][0] == "M-0404"


def test_trap_lumen_ridge_on_time_but_not_on_track():
    s = score_account(book, "Lumen Ridge")
    assert s["launch"]["go_live_slip_days"] == 0 and s["components"]["milestones"] == "20/20"
    assert s["tier"] == "Green"  # the model looks fine...
    drivers = " ".join(s["negative_drivers"])
    assert "Exec sponsor quiet: Victor Han" in drivers  # ...but the sponsor has gone quiet
    assert "not confirmed at kickoff" in drivers  # ...and the goals drifted from what was sold


def test_trap_sable_creek_unconfirmed_commitment_before_kickoff():
    s = score_account(book, "Sable Creek")
    assert any("CM-2" in f and "before kickoff" in f for f in s["commercial_flags"])
    assert any("No IT/security contact" in d for d in s["negative_drivers"])
    handoff = _tool("get_sales_handoff", account="Sable Creek")["handoff"]
    assert [c["id"] for c in handoff["commitments"] if not c["confirmed"]] == ["CM-2"]


def test_launch_risk_and_portfolio_views_include_launches():
    risk = _tool("get_launch_risk")
    assert risk["accounts_in_launch"] == 3 and risk["arr_in_launch"] == 298_000
    assert risk["arr_at_risk"] == 72_000
    portfolio = _tool("get_portfolio_risk")
    assert portfolio["arr_in_launch"] == 298_000
    assert "Copperleaf Retail Group" in [a["name"] for a in portfolio["at_risk_accounts"]]
    snap = _tool("get_account_snapshot", account="Lumen Ridge")
    assert snap["lifecycle"]["stage"] == "Implementation" and snap["health"]["model"] == "Launch health"


def test_live_account_has_no_launch_plan_but_a_history():
    plan = _tool("get_launch_plan", account="Riverbend")
    assert plan["milestones"] == [] and plan["lifecycle"]["first_value_on_time"] is True
    assert "No sales handoff" in _tool("get_sales_handoff", account="Riverbend")["note"]


def test_v1_data_without_lifecycle_files_still_works(tmp_path):
    from csm_copilot.data import DEFAULT_DATA_DIR
    d = tmp_path / "data"
    shutil.copytree(DEFAULT_DATA_DIR, d)
    for f in ("lifecycle.csv", "milestones.csv", "sales_handoff.json"):
        (d / f).unlink()
    old = load_book(str(d))
    assert old.stage("ACC-004") == "Adoption" and old.lifecycle == []
    s = score_account(old, "Copperleaf")
    assert s["model"] == "Account health" and s["score"] == 45  # the v1 score
    text, is_error = run_tool("get_launch_risk", {}, old)
    assert not is_error and json.loads(text)["accounts_in_launch"] == 0
