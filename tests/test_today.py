"""Offline tests for the daily plan: the CSM's ranked to-do list (no API key needed)."""

import json
import shutil
from pathlib import Path

from streamlit.testing.v1 import AppTest

from csm_copilot.__main__ import main
from csm_copilot.data import DEFAULT_DATA_DIR, load_book
from csm_copilot.today import WHEN, daily_plan, plan_markdown
from csm_copilot.tools import run_tool

book = load_book()
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _items(plan, when=None, category=None):
    return [t for t in plan["tasks"] if (when is None or t["when"] == when) and (category is None or t["category"] == category)]


def test_tasks_load():
    assert len(book.tasks) == 11
    assert {t["status"] for t in book.tasks} == {"Open", "Done"}


def test_today_at_as_of():
    plan = daily_plan(book)
    assert plan["date"] == "2026-12-08" and plan["weekday"] == "Tuesday"
    first = plan["tasks"][0]
    assert first["id"] == "D-01" and first["account"] == "Riverbend Health"
    assert first["action"] == "Prep for the QBR tomorrow" and first["ask"]  # tomorrow's meeting is prepped today
    today = _items(plan, "Today")
    evidence = {e for t in today for e in t["evidence"]}
    assert {"T-5342", "TK-01", "TK-02", "TK-03", "TK-04", "M-0404"} <= evidence  # P1, overdue and due-today promises, long blocker
    assert plan["counts"]["Today"] == len(today) == 10
    assert plan["headline"].startswith("10 to do today") and "Riverbend Health" in plan["headline"]


def test_every_item_is_ranked_and_cited():
    plan = daily_plan(book)
    order = [(WHEN.index(t["when"]), -t["priority"]) for t in plan["tasks"]]
    assert order == sorted(order)
    assert [t["id"] for t in plan["tasks"]] == [f"D-{i:02d}" for i in range(1, len(plan["tasks"]) + 1)]
    for t in plan["tasks"]:
        assert t["when"] in WHEN and t["evidence"] and t["action"] and t["why"], t


def test_done_tasks_and_duplicates_are_left_out():
    plan = daily_plan(book)
    evidence = [e for t in plan["tasks"] for e in t["evidence"]]
    assert "TK-09" not in evidence  # already done
    assert "M-1301" not in evidence  # the kickoff call is covered by the kickoff meeting prep
    assert evidence.count("T-5455") == 1  # the POS ticket rides on the blocked milestone, not its own item
    rel = " ".join(t["action"] for t in _items(plan, category="Relationship"))
    assert "Reggie Tan" not in rel and "Gwen Halloway" not in rel  # open follow-ups already cover them


def test_at_risk_renewals_get_a_save_play():
    plan = daily_plan(book)
    saves = {t["account"]: t["when"] for t in _items(plan, category="Renewal") if t["action"].startswith("Work the save plan")}
    assert saves["Halcyon Logistics"] == "Today" and saves["Saltwater Media"] == "Today"  # renew within 60 days
    assert saves["Juniper Ridge Credit Union"] == "This week"
    assert any(t["account"] == "Riverbend Health" and "Open the renewal" in t["action"] for t in plan["tasks"])


def test_planning_another_day_moves_due_dates():
    tue, wed, sat = daily_plan(book, "2026-12-08"), daily_plan(book, "2026-12-09"), daily_plan(book, "2026-12-12")
    assert wed["tasks"][0]["action"] == "Prep for the QBR today" and wed["tasks"][0]["priority"] > tue["tasks"][0]["priority"]
    tk05 = lambda p: next(t for t in p["tasks"] if "TK-05" in t["evidence"])  # noqa: E731
    assert tk05(tue)["when"] == "This week" and tk05(sat)["when"] == "Today"
    assert "Overdue by 3 days" in tk05(sat)["why"]
    assert not any("QBR" in t["action"] for t in _items(sat, category="Meeting"))  # the QBR is in the past


def test_tool_and_bad_date():
    text, is_error = run_tool("get_daily_plan", {}, book)
    assert not is_error and json.loads(text)["counts"]["Today"] == 10
    text, is_error = run_tool("get_daily_plan", {"date": "next tuesday"}, book)
    assert is_error and "YYYY-MM-DD" in text


def test_markdown_checklist():
    md = plan_markdown(daily_plan(book))
    assert md.startswith("# My day: Tuesday, Dec 8 2026")
    assert "## Today (10)" in md and "- [ ] **Riverbend Health**: Prep for the QBR tomorrow." in md


def test_cli_today(capsys):
    assert main(["--today"]) == 0
    out = capsys.readouterr().out
    assert "Your day: Tuesday, Dec 8 2026" in out and "TODAY (10)" in out and 'Ask Copilot: "Prep me for the QBR' in out
    assert main(["--today", "--date", "2026-12-10"]) == 0
    assert "health and risk scores are as of the data (2026-12-08)" in capsys.readouterr().out


def test_without_tasks_file_still_works(tmp_path):
    d = tmp_path / "data"
    shutil.copytree(DEFAULT_DATA_DIR, d)
    (d / "tasks.csv").unlink()
    plan = daily_plan(load_book(str(d)))
    assert not _items(plan, category="Follow-up") and plan["counts"]["Today"] > 0


def test_today_tab_renders():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert next(m.value for m in at.metric if m.label == "Today") == "10"
    assert any("Prep for the QBR tomorrow" in c.label for c in at.checkbox)
    at.date_input(key="today_date").set_value("2026-12-12").run()
    assert not at.exception
    assert not any("QBR tomorrow" in c.label for c in at.checkbox)
