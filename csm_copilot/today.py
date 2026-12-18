"""Today: the CSM's daily to-do list, built from the book of business.

Every morning a CSM asks the same question: "what do I have to do today?" The
answer is scattered across the calendar, the support queue, CRM tasks, launch
plans, renewal dates and survey results. daily_plan() pulls it into one ranked
list, in code, so every item traces to a row in ./data:

  Meetings       prep for anything on the calendar in the next three weeks
  Follow-ups     open CRM tasks (the promises behind the activity notes), overdue first
  Support        open P1s today, P2s this week, stale P3s to close out
  Launches       blocked, overdue or due-soon milestones for accounts not live yet
  Renewals       save plays for at-risk accounts, renewals nobody has opened yet
  Relationships  quiet exec sponsors and decision makers nobody has met
  Feedback       recent NPS detractors to close the loop with
  Growth         expansion signals that are Ready and not yet in CRM
  Success plan   objectives that are off track, paused or blocked

Each item lands in one bucket (Today, This week, Coming up) and gets a priority:
a base for how much it matters, plus up to 10 points for ARR. Items carry the
evidence ids behind them and, where it helps, a ready-made ask for the Copilot
("Prep me for the QBR with Riverbend Health on Dec 9") so the CSM can go from
the list to the draft in one click.

Health and risk come from the rules-based models in health.py and growth.py,
computed as of the data's date. Pass `day` to plan a different day: due dates,
ages and windows move, the scores don't.
"""

from __future__ import annotations

from datetime import date

from .data import BookOfBusiness
from .growth import expansion_pipeline
from .health import PRE_LIVE_STAGES, score_portfolio

WHEN = ("Today", "This week", "Coming up")
THIS_WEEK_DAYS = 7
COMING_UP_DAYS = 21
EXEC_ROLES = {"Executive sponsor", "Economic buyer", "Likely decision maker", "Owner"}
QUIET_EXEC_DAYS = 45          # an exec sponsor not touched in this long needs a check-in
DETRACTOR_LOOKBACK_DAYS = 45  # close the loop on NPS detractors this recent
STALE_P3_DAYS = 30
OFF_TRACK = ("Off track", "At risk", "Paused", "Blocked")


def _d(s: str) -> date:
    return date.fromisoformat(s)


def _fmt(d: date) -> str:
    return f"{d:%b} {d.day}"


def _bucket(days_until_due: int) -> str | None:
    """Overdue or due today -> Today; within a week -> This week; within three weeks -> Coming up."""
    if days_until_due <= 0:
        return "Today"
    if days_until_due <= THIS_WEEK_DAYS:
        return "This week"
    if days_until_due <= COMING_UP_DAYS:
        return "Coming up"
    return None


def _task(acct: dict, when: str, category: str, action: str, why: str, evidence: list[str],
          base: float, due: date | None = None, ask: str | None = None) -> dict:
    return {
        "when": when,
        "priority": round(base + min(acct["arr"], 200_000) / 20_000),
        "category": category,
        "account": acct["name"],
        "account_id": acct["account_id"],
        "arr": acct["arr"],
        "action": action,
        "why": why,
        "evidence": evidence,
        "due": due.isoformat() if due else None,
        "ask": ask,
    }


# --------------------------------------------------------------------------- sources

def _meetings(book: BookOfBusiness, day: date) -> list[dict]:
    contacts = {c["contact_id"]: c for c in book.contacts}
    out = []
    for m in book.meta.get("upcoming_meetings", []):
        acct = book.resolve_account(m["account_id"])
        when_date = _d(m["date"])
        days = (when_date - day).days
        if days < 0 or days > COMING_UP_DAYS:
            continue
        # Prep for tomorrow's meeting happens today.
        when, base = ("Today", 100 if days == 0 else 90) if days <= 1 else ("This week", 65) if days <= THIS_WEEK_DAYS else ("Coming up", 35)
        label = "today" if days == 0 else "tomorrow" if days == 1 else f"on {when_date:%a} {_fmt(when_date)}"
        who = [f"{contacts[c]['name']} ({contacts[c]['title']})" for c in m["attendees"] if c in contacts]
        out.append(_task(
            acct, when, "Meeting", f"Prep for the {m['type']} {label}",
            "Attendees: " + ("; ".join(who) or "not set"), [f"meeting {m['date']}"], base, when_date,
            ask=f"Prep me for the {m['type']} with {acct['name']} on {_fmt(when_date)}",
        ))
    return out


def _crm_tasks(book: BookOfBusiness, day: date) -> list[dict]:
    out = []
    for t in book.tasks:
        if t["status"] != "Open":
            continue
        acct = book.resolve_account(t["account_id"])
        due = _d(t["due"])
        days = (due - day).days
        when = _bucket(days)
        if when is None:
            continue
        if days < 0:
            why, base = f"Overdue by {-days} days (due {_fmt(due)})", 80 + min(-days, 30) / 3
        elif days == 0:
            why, base = "Due today", 75
        else:
            why, base = f"Due {_fmt(due)}", 55 if when == "This week" else 30
        out.append(_task(acct, when, "Follow-up", t["action"], f"{why}; you promised this in {t['source']}",
                         [t["task_id"], t["source"]], base, due))
    return out


def _blocker_tickets(book: BookOfBusiness) -> set[str]:
    """Open implementation tickets at accounts with a blocked milestone: the Launch item already covers them."""
    blocked = {m["account_id"] for m in book.milestones if m["status"] == "Blocked"}
    return {t["ticket_id"] for t in book.tickets
            if t["status"] == "open" and t["account_id"] in blocked and t["category"] == "Implementation"}


def _tickets(book: BookOfBusiness, day: date) -> list[dict]:
    blocker_tickets = _blocker_tickets(book)
    out = []
    for t in book.tickets:
        if t["status"] != "open":
            continue
        acct = book.resolve_account(t["account_id"])
        age = (day - _d(t["opened"])).days
        if t["priority"] == "P1":
            out.append(_task(acct, "Today", "Support", f"Get an update on P1 {t['ticket_id']} and send the customer a status note",
                             f"{t['subject']}; open {age} days", [t["ticket_id"]], 92,
                             ask=f"Draft a status update to {acct['name']} on {t['ticket_id']}"))
        elif t["priority"] == "P2":
            verb = "Push support for a fix date on" if age > 14 else "Check progress on"
            out.append(_task(acct, "This week", "Support", f"{verb} P2 {t['ticket_id']}",
                             f"{t['subject']}; open {age} days", [t["ticket_id"]], 60 + (5 if age > 14 else 0)))
        elif age > STALE_P3_DAYS and t["ticket_id"] not in blocker_tickets:
            out.append(_task(acct, "Coming up", "Support", f"Close out or escalate {t['priority']} {t['ticket_id']}",
                             f"{t['subject']}; open {age} days", [t["ticket_id"]], 25))
    return out


def _launches(book: BookOfBusiness, day: date) -> list[dict]:
    meeting_days = {(m["account_id"], m["date"]) for m in book.meta.get("upcoming_meetings", [])}
    blocker_tickets = _blocker_tickets(book)
    out = []
    for m in book.milestones:
        aid = m["account_id"]
        if book.stage(aid) not in PRE_LIVE_STAGES or m["status"] == "Done":
            continue
        if (aid, m["due"]) in meeting_days:
            continue  # the meeting prep item already covers it (e.g. the kickoff call)
        acct = book.resolve_account(aid)
        due = _d(m["due"])
        owner = m["owner_contact"] or "no named owner"
        label = f"{m['milestone_id']} {m['name']}"
        if m["status"] == "Blocked":
            blocked = (day - _d(m["blocked_since"])).days if m["blocked_since"] else 0
            when, base = ("Today", 78) if blocked >= 30 else ("This week", 60)
            tickets = sorted(t["ticket_id"] for t in book.for_account(book.tickets, aid) if t["ticket_id"] in blocker_tickets)
            out.append(_task(acct, when, "Launch", f"Unblock {label}",
                             f"{m['blocker']}; blocked {blocked} days; owner: {owner} ({m['owner_side']})",
                             [m["milestone_id"], *tickets], base, due, ask=f"Draft the escalation for {acct['name']}'s {m['name']} blocker"))
        elif due < day:
            out.append(_task(acct, "Today", "Launch", f"Chase overdue {label}",
                             f"Was due {_fmt(due)}; owner: {owner} ({m['owner_side']})", [m["milestone_id"]], 72, due))
        elif (when := _bucket((due - day).days)) is not None:
            out.append(_task(acct, when, "Launch", f"Make sure {label} lands by {_fmt(due)}",
                             f"Owner: {owner} ({m['owner_side']}); status {m['status']}", [m["milestone_id"]],
                             55 if when == "This week" else 30, due))
    return out


def _renewals_and_risk(book: BookOfBusiness, day: date) -> list[dict]:
    out = []
    for s in score_portfolio(book):
        if s["stage"] in PRE_LIVE_STAGES:
            continue  # launches are handled above
        acct = book.resolve_account(s["account_id"])
        renewal = _d(acct["renewal"])
        days = (renewal - day).days
        opp = next((o for o in book.for_account(book.opportunities, acct["account_id"]) if o["type"] == "Renewal"), None)
        stage = opp["stage"] if opp else None
        ev = [opp["opportunity_id"]] if opp else []
        if s["at_risk"]:
            when, base = ("Today", 85) if days <= 60 else ("This week", 65)
            reasons = (s["negative_drivers"][:2] + s["commercial_flags"][:2]) or ["Flagged at risk by the health model"]
            out.append(_task(acct, when, "Renewal", f"Work the save plan ahead of the {_fmt(renewal)} renewal ({days} days)",
                             f"{s['tier']} {s['score']}/100. " + "; ".join(reasons), ev + [f"health {s['score']}"], base, renewal,
                             ask=f"Build me a save plan for the {acct['name']} renewal"))
        elif 0 <= days <= 120 and stage in (None, "Not started"):
            out.append(_task(acct, "This week", "Renewal", f"Open the renewal conversation ({_fmt(renewal)}, {days} days out)",
                             "Renewal not started in CRM" if opp else "No renewal opportunity in CRM", ev, 50, renewal))
        elif 0 <= days <= 90 and stage == "Negotiation":
            out.append(_task(acct, "This week", "Renewal", f"Move the renewal negotiation forward ({days} days out)",
                             "Renewal in negotiation", ev, 55, renewal))
        elif 0 <= days <= 90 and stage in ("Verbal commit", "Commit"):
            out.append(_task(acct, "Coming up", "Renewal", f"Get the renewal paperwork out ({_fmt(renewal)})",
                             f"Renewal stage: {stage}", ev, 30, renewal))
    return out


def _mentioned_in_open_tasks(book: BookOfBusiness, account_id: str, name: str) -> bool:
    return any(t["status"] == "Open" and name in t["action"] for t in book.for_account(book.tasks, account_id))


def _relationships(book: BookOfBusiness, day: date) -> list[dict]:
    out = []
    for c in book.contacts:
        if c["role"] not in EXEC_ROLES or not str(c["status"]).startswith("active"):
            continue
        if _mentioned_in_open_tasks(book, c["account_id"], c["name"]):
            continue  # a follow-up already covers this person
        acct = book.resolve_account(c["account_id"])
        if c["last_touch"] is None:
            out.append(_task(acct, "This week", "Relationship", f"Get an introduction to {c['name']} ({c['title']})",
                             f"{c['role']}, sentiment {c['sentiment']}, never met", [c["contact_id"]], 55))
        elif (quiet := (day - _d(c["last_touch"])).days) > QUIET_EXEC_DAYS:
            out.append(_task(acct, "This week", "Relationship", f"Check in with {c['name']} ({c['title']})",
                             f"{c['role']}; last touch {quiet} days ago ({c['last_touch']})", [c["contact_id"]], 45,
                             ask=f"Draft a short check-in email to {c['name']} at {acct['name']}"))
    return out


def _feedback(book: BookOfBusiness, day: date) -> list[dict]:
    out = []
    for r in book.nps:
        age = (day - _d(r["date"])).days
        if r["score"] > 6 or not 0 <= age <= DETRACTOR_LOOKBACK_DAYS or "anonymous" in r["respondent"].lower():
            continue
        if _mentioned_in_open_tasks(book, r["account_id"], r["respondent"]):
            continue
        acct = book.resolve_account(r["account_id"])
        out.append(_task(acct, "This week", "Feedback", f"Close the loop with {r['respondent']} on their NPS {r['score']}",
                         f"\"{r['verbatim'][:90]}\" ({_fmt(_d(r['date']))})", [f"NPS {r['respondent']}"], 50))
    return out


def _growth(book: BookOfBusiness) -> list[dict]:
    out = []
    for r in expansion_pipeline(book):
        new = [s for s in r["signals"] if not s["in_crm"]]
        if r["gate"] != "Ready" or not new:
            continue
        acct = book.resolve_account(r["account_id"])
        total = sum(s["est_arr"] for s in new)
        out.append(_task(acct, "This week", "Growth", f"Brief the AE on ~${total:,} of new expansion not in CRM",
                         "; ".join(f"{s['type']}: {s['motion']}" for s in new), [f"expansion: {s['type']}" for s in new], 40,
                         ask=f"Draft an AE business case for {acct['name']}"))
    return out


def _success_plans(book: BookOfBusiness) -> list[dict]:
    out = []
    for aid, plan in book.success_plans.items():
        acct = book.resolve_account(aid)
        if acct is None:
            continue
        off = [o for o in plan.get("objectives", []) if str(o.get("status", "")).startswith(OFF_TRACK)]
        if off:
            out.append(_task(acct, "Coming up", "Success plan", f"Agree a recovery step for {len(off)} off-track objective{'s' if len(off) > 1 else ''}",
                             "; ".join(f"{o['goal']}: {o['status']}" for o in off), ["success plan"], 20))
    return out


# --------------------------------------------------------------------------- plan

def daily_plan(book: BookOfBusiness, day: date | str | None = None) -> dict:
    """The CSM's ranked to-do list for `day` (default: the data's as-of date)."""
    day = _d(day) if isinstance(day, str) else day or book.as_of
    items = (_meetings(book, day) + _crm_tasks(book, day) + _tickets(book, day) + _launches(book, day)
             + _renewals_and_risk(book, day) + _relationships(book, day) + _feedback(book, day)
             + _growth(book) + _success_plans(book))
    items.sort(key=lambda t: (WHEN.index(t["when"]), -t["priority"], t["due"] or "9999", t["account"]))
    for i, t in enumerate(items, 1):
        t["id"] = f"D-{i:02d}"

    by_when = {w: [t for t in items if t["when"] == w] for w in WHEN}
    today = by_when["Today"]
    categories: dict[str, int] = {}
    for t in items:
        categories[t["category"]] = categories.get(t["category"], 0) + 1
    headline = (f"{len(today)} to do today, {len(by_when['This week'])} this week, {len(by_when['Coming up'])} coming up."
                + (f" Start with: {today[0]['action']} ({today[0]['account']})." if today else " Nothing urgent today."))
    return {
        "date": day.isoformat(),
        "weekday": f"{day:%A}",
        "data_as_of": book.meta["as_of"],
        "headline": headline,
        "counts": {w: len(v) for w, v in by_when.items()},
        "by_category": categories,
        "arr_touched_today": sum({t["account_id"]: t["arr"] for t in today}.values()),
        "tasks": items,
        "method": (
            "Built in code from meetings, open CRM follow-ups, support tickets, launch milestones, renewals and health, "
            "stakeholders, NPS, expansion signals and success plans. Today = overdue, due today, P1s, prep for "
            "today's or tomorrow's meetings, long-blocked launches and save plays for at-risk renewals within 60 days. "
            "This week = due within 7 days. Coming up = within 21 days. Priority = how much it matters plus up to 10 "
            "points for ARR."
        ),
    }


def plan_markdown(plan: dict, vendor: str = "Orbitly (fictional)") -> str:
    """The plan as a Markdown checklist, to paste into notes or a task app."""
    d = _d(plan["date"])
    lines = [f"# My day: {plan['weekday']}, {_fmt(d)} {d.year}", "", f"_{vendor}, synthetic data._ {plan['headline']}", ""]
    for when in WHEN:
        tasks = [t for t in plan["tasks"] if t["when"] == when]
        if not tasks:
            continue
        lines += [f"## {when} ({len(tasks)})", ""]
        for t in tasks:
            lines.append(f"- [ ] **{t['account']}**: {t['action']}. {t['why']} [{', '.join(t['evidence'])}]")
        lines.append("")
    return "\n".join(lines)
