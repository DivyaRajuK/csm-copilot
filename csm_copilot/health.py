"""Transparent, rules-based account health score.

Why rules and not "ask the model for a score"? A CSM has to defend a health
score in a forecast call. Every point here traces to a row in ./data, so the
agent reasons *over* the score instead of inventing one.

Score = 100 points across six components (weights reflect a typical B2B SaaS
health model; tune them in WEIGHTS):

  adoption      25  seat utilization (MAU / seats purchased), latest month
  trend         20  3-month change in monthly active users
  breadth       10  how many product areas have >= 25% of active users
  support       15  open P1/P2 tickets and recent P1 escalations
  sentiment     15  latest NPS responses, with an exec-detractor penalty
  relationship  15  champion + exec sponsor coverage and recency of contact

Tiers: Green >= 75, Yellow 55-74, Red < 55.

Accounts that haven't gone live yet (stage Onboarding or Implementation in
lifecycle.csv) get a different model, Launch Health, because usage says little
before go-live. See score_launch below. Separately, commercial risk flags (renewal soon, downgrade asked, budget cut)
are raised from opportunities and notes. They don't change the score but they
change the *urgency*.
"""

from __future__ import annotations

from datetime import date, timedelta

from .data import BookOfBusiness

WEIGHTS = dict(adoption=25, trend=20, breadth=10, support=15, sentiment=15, relationship=15)
FEATURES = ["dashboards", "workflow_automation", "integrations", "ai_insights", "mobile"]
COMMERCIAL_KEYWORDS = {
    "budget cut": "Budget cut mentioned",
    "downgrade": "Downgrade discussed",
    "evaluate alternatives": "Customer evaluating alternatives",
    "starter plan": "Downgrade discussed",
}


def _days_until(d: str, as_of: date) -> int:
    return (date.fromisoformat(d) - as_of).days


def _days_since(d: str | None, as_of: date) -> int | None:
    return None if not d else (as_of - date.fromisoformat(d)).days


PRE_LIVE_STAGES = {"Onboarding", "Implementation"}


def score_account(book: BookOfBusiness, account_id: str) -> dict:
    """Health for any account: Launch Health before go-live, account health after."""
    acct = book.resolve_account(account_id)
    if acct is None:
        raise KeyError(account_id)
    if book.stage(acct["account_id"]) in PRE_LIVE_STAGES:
        return score_launch(book, acct["account_id"])
    return _score_live(book, acct)


def _score_live(book: BookOfBusiness, acct: dict) -> dict:
    as_of = book.as_of
    aid = acct["account_id"]
    usage = sorted(book.for_account(book.usage, aid), key=lambda r: r["month"])
    latest = usage[-1]
    pos: list[str] = []
    neg: list[str] = []
    parts: dict[str, int] = {}

    # adoption --------------------------------------------------------------
    util = latest["monthly_active_users"] / latest["seats_purchased"]
    parts["adoption"] = 25 if util >= 0.85 else 18 if util >= 0.70 else 10 if util >= 0.50 else 4
    (pos if util >= 0.70 else neg).append(f"Seat utilization {util:.0%} ({latest['monthly_active_users']}/{latest['seats_purchased']}) in {latest['month']}")

    # trend -------------------------------------------------------------------
    if len(usage) >= 4:
        base = usage[-4]["monthly_active_users"]
        change = (latest["monthly_active_users"] - base) / base
        tenure_months = len(usage)
        if tenure_months < 7 and change > 0:
            parts["trend"] = 12  # still ramping; growth is expected, don't over-reward it
            neg.append(f"Still onboarding ({tenure_months} months of data); MAU +{change:.0%} over 3 months but from a low base")
        else:
            parts["trend"] = 20 if change >= 0.03 else 15 if change >= -0.03 else 8 if change >= -0.10 else 0
            (pos if change >= -0.03 else neg).append(f"MAU {change:+.0%} over the last 3 months ({base} -> {latest['monthly_active_users']})")
    else:
        parts["trend"] = 10
        neg.append("Too little usage history to judge a trend")

    # breadth -----------------------------------------------------------------
    active = max(latest["monthly_active_users"], 1)
    deep = [f for f in FEATURES if latest[f"{f}_users"] / active >= 0.25]
    parts["breadth"] = {5: 10, 4: 8, 3: 6, 2: 4}.get(len(deep), 2)
    shallow = [f for f in FEATURES if f not in deep]
    (pos if len(deep) >= 3 else neg).append(
        f"{len(deep)}/5 product areas adopted (>=25% of users): {', '.join(deep) or 'none'}"
        + (f"; low: {', '.join(shallow)}" if shallow else "")
    )

    # support -----------------------------------------------------------------
    tickets = book.for_account(book.tickets, aid)
    open_p1 = [t for t in tickets if t["status"] == "open" and t["priority"] == "P1"]
    open_p2 = [t for t in tickets if t["status"] == "open" and t["priority"] == "P2"]
    recent_p1 = [t for t in tickets if t["priority"] == "P1" and _days_since(t["opened"], as_of) <= 60]
    support = 15 - 6 * len(open_p1) - 3 * len(open_p2) - 2 * len(recent_p1)
    parts["support"] = max(0, support)
    if open_p1 or open_p2 or recent_p1:
        neg.append(f"Support: {len(open_p1)} open P1, {len(open_p2)} open P2, {len(recent_p1)} P1s in last 60 days")
    else:
        pos.append("No open high-priority tickets")

    # sentiment ---------------------------------------------------------------
    nps = book.for_account(book.nps, aid)
    contacts = book.for_account(book.contacts, aid)
    exec_roles = {"Executive sponsor", "Economic buyer"}
    if nps:
        avg = sum(r["score"] for r in nps) / len(nps)
        sentiment = 15 if avg >= 8.5 else 10 if avg >= 7 else 5 if avg >= 5 else 0
        (pos if avg >= 7 else neg).append(f"Average NPS score {avg:.1f} across {len(nps)} responses")
    else:
        sentiment = 7
        neg.append("No NPS responses on file")
    exec_detractors = [c for c in contacts if c["sentiment"] == "Detractor" and c["role"] in exec_roles]
    if exec_detractors:
        sentiment -= 5
        neg.append("Executive detractor: " + ", ".join(f"{c['name']} ({c['title']})" for c in exec_detractors))
    parts["sentiment"] = max(0, sentiment)

    # relationship ------------------------------------------------------------
    rel = 0
    champions = [c for c in contacts if c["sentiment"] == "Champion"]
    active_champs = [c for c in champions if c["status"].startswith("active")]
    departed = [c for c in contacts if c["status"].startswith("departed")]
    if active_champs:
        rel += 8
        pos.append("Active champion: " + ", ".join(c["name"] for c in active_champs))
    else:
        neg.append("No active champion")
    sponsors = [c for c in contacts if c["role"] == "Executive sponsor" and c["status"].startswith("active")]
    if sponsors:
        rel += 4
    else:
        neg.append("No active executive sponsor")
    exec_touch = [d for c in contacts if c["role"] in exec_roles and (d := _days_since(c["last_touch"], as_of)) is not None]
    if exec_touch and min(exec_touch) <= 60:
        rel += 3
    else:
        neg.append("No executive contact in the last 60 days")
    for c in departed:
        neg.append(f"Departed: {c['name']} ({c['title']}, {c['sentiment'].lower()}), {c['status']}")
    for c in contacts:
        if c["role"] in exec_roles and c["sentiment"] == "Unknown":
            neg.append(f"Unengaged decision maker: {c['name']} ({c['title']}, {c['status']})")
    parts["relationship"] = rel

    score = sum(parts.values())
    tier = "Green" if score >= 75 else "Yellow" if score >= 55 else "Red"

    # commercial flags ----------------------------------------------------------
    flags: list[str] = []
    days_to_renewal = _days_until(acct["renewal"], as_of)
    if days_to_renewal <= 90:
        flags.append(f"Renewal in {days_to_renewal} days ({acct['renewal']})")
    text = " ".join(n["summary"].lower() for n in book.for_account(book.notes, aid))
    text += " " + " ".join(r["verbatim"].lower() for r in nps)
    text += " " + " ".join(t["subject"].lower() for t in tickets)
    for kw, label in COMMERCIAL_KEYWORDS.items():
        if kw in text and label not in flags:
            flags.append(label)
    opps = book.for_account(book.opportunities, aid)
    expansion = [o for o in opps if o["type"] == "Expansion"]
    if any(o["stage"] == "At risk" for o in opps):
        flags.append("Renewal opportunity marked At risk in CRM")

    at_risk = tier == "Red" or (tier == "Yellow" and days_to_renewal <= 120) or any(
        f.startswith(("Downgrade", "Customer evaluating")) for f in flags
    )

    return {
        "account_id": aid,
        "name": acct["name"],
        "stage": book.stage(aid),
        "model": "Account health",
        "arr": acct["arr"],
        "renewal": acct["renewal"],
        "days_to_renewal": days_to_renewal,
        "score": score,
        "tier": tier,
        "at_risk": at_risk,
        "components": {k: f"{v}/{WEIGHTS[k]}" for k, v in parts.items()},
        "positive_drivers": pos,
        "negative_drivers": neg,
        "commercial_flags": flags,
        "expansion_signals": [f"{o['name']} (+${o['arr_delta']:,} ARR, {o['stage']})" for o in expansion],
    }


# ---------------------------------------------------------------------------
# Launch Health: onboarding and implementation accounts
# ---------------------------------------------------------------------------
#
#   schedule      25  forecast go-live vs the go-live date agreed at kickoff
#   milestones    20  milestones done vs milestones the baseline plan says are due by today
#   blockers      20  open blockers, who owns them, and how long they've been open
#   engagement    20  exec sponsor, implementation lead and IT contact coverage; sync recency
#   scope         15  success criteria confirmed at kickoff; unconfirmed sales commitments
#
# Same tiers as account health. A launch is at risk if it's Red, Yellow with
# go-live in the next 30 days, or carrying an unconfirmed sales commitment past kickoff.

LAUNCH_WEIGHTS = dict(schedule=25, milestones=20, blockers=20, engagement=20, scope=15)
SYNC_NOTE_TYPES = {"Implementation sync", "Kickoff"}


def launch_dates(book: BookOfBusiness, account_id: str) -> dict:
    lc = book.lifecycle_for(account_id) or {}
    as_of = book.as_of
    out = {k: lc.get(k) for k in ("stage", "contract_signed", "kickoff", "baseline_go_live", "forecast_go_live", "actual_go_live", "first_value_date")}
    if lc.get("baseline_go_live") and lc.get("forecast_go_live"):
        out["go_live_slip_days"] = (date.fromisoformat(lc["forecast_go_live"]) - date.fromisoformat(lc["baseline_go_live"])).days
        if not lc.get("actual_go_live"):
            out["days_to_forecast_go_live"] = _days_until(lc["forecast_go_live"], as_of)
    if lc.get("kickoff") and lc.get("first_value_target_days"):
        target = date.fromisoformat(lc["kickoff"]) + timedelta(days=lc["first_value_target_days"])
        out["first_value_target_date"] = target.isoformat()
        if lc.get("first_value_date"):
            out["days_to_first_value"] = (date.fromisoformat(lc["first_value_date"]) - date.fromisoformat(lc["kickoff"])).days
            out["first_value_on_time"] = date.fromisoformat(lc["first_value_date"]) <= target
        else:
            out["first_value_overdue_days"] = max(0, (as_of - target).days)
    return out


def score_launch(book: BookOfBusiness, account_id: str) -> dict:
    as_of = book.as_of
    acct = book.resolve_account(account_id)
    aid = acct["account_id"]
    lc = book.lifecycle_for(aid) or {}
    dates = launch_dates(book, aid)
    milestones = book.for_account(book.milestones, aid)
    contacts = book.for_account(book.contacts, aid)
    handoff = book.sales_handoff.get(aid, {})
    kickoff_held = bool(lc.get("kickoff")) and _days_until(lc["kickoff"], as_of) <= 0
    pos: list[str] = []
    neg: list[str] = []
    parts: dict[str, int] = {}

    # schedule ------------------------------------------------------------------
    slip = dates.get("go_live_slip_days")
    if slip is None:
        parts["schedule"] = 10
        neg.append("No go-live date agreed")
    else:
        parts["schedule"] = 25 if slip <= 0 else 18 if slip <= 14 else 10 if slip <= 30 else 0
        msg = f"Forecast go-live {lc['forecast_go_live']} vs {lc['baseline_go_live']} agreed at kickoff"
        (pos if slip <= 0 else neg).append(msg + ("" if slip <= 0 else f" (slipped {slip} days)"))

    # milestones ----------------------------------------------------------------
    due = [m for m in milestones if _days_until(m["baseline_due"], as_of) <= 0]
    done = [m for m in due if m["status"] == "Done"]
    if not milestones:
        parts["milestones"] = 5
        neg.append("No launch plan (milestones) on file")
    elif not due:
        parts["milestones"] = 20
        pos.append(f"No milestones due yet; {len(milestones)} planned")
    else:
        ratio = len(done) / len(due)
        parts["milestones"] = 20 if ratio >= 0.9 else 12 if ratio >= 0.7 else 6 if ratio >= 0.5 else 0
        late = [m for m in due if m["status"] != "Done"]
        msg = f"{len(done)}/{len(due)} milestones done that the baseline plan had due by {as_of}"
        if late:
            msg += "; late: " + ", ".join(f"{m['milestone_id']} {m['name']}" for m in late)
        (pos if ratio >= 0.9 else neg).append(msg)

    # blockers ------------------------------------------------------------------
    blocked = [m for m in milestones if m["status"] == "Blocked"]
    points = 20
    for m in blocked:
        age = _days_since(m["blocked_since"], as_of) or 0
        points -= (8 if m["owner_side"] == "Orbitly" else 6) + (4 if age > 30 else 0)
        neg.append(f"Blocked {age} days, {m['owner_side'].lower()}-owned: {m['milestone_id']} {m['name']} ({m['blocker']})")
    if not blocked:
        pos.append("No open blockers")
    parts["blockers"] = max(0, points)

    # engagement ----------------------------------------------------------------
    eng = 0
    active = [c for c in contacts if c["status"].startswith("active")]
    sponsors = [c for c in active if c["role"] == "Executive sponsor"]
    if sponsors:
        recency = min((_days_since(c["last_touch"], as_of) or 999) for c in sponsors)
        names = ", ".join(c["name"] for c in sponsors)
        if recency <= 30:
            eng += 8
            pos.append(f"Exec sponsor engaged: {names} (last touch {recency} days ago)")
        else:
            eng += 4 if recency <= 60 else 0
            neg.append(f"Exec sponsor quiet: {names}, last touch {recency} days ago")
    else:
        neg.append("No active executive sponsor")
    if any(c["role"] in {"Implementation lead", "Day-to-day admin"} for c in active):
        eng += 6
    else:
        neg.append("No customer implementation lead named")
    if any(c["role"] in {"IT/Security", "Technical owner"} for c in active):
        eng += 3
    else:
        neg.append("No IT/security contact on the stakeholder map")
    syncs = [n["date"] for n in book.for_account(book.notes, aid) if n["type"] in SYNC_NOTE_TYPES]
    if not kickoff_held:
        eng += 3
        pos.append(f"Kickoff scheduled {lc.get('kickoff')}")
    elif syncs and _days_since(max(syncs), as_of) <= 14:
        eng += 3
    else:
        neg.append("No implementation sync in the last 14 days")
    parts["engagement"] = eng

    # scope alignment -------------------------------------------------------------
    scope = 15
    flags: list[str] = []
    criteria = handoff.get("success_criteria", [])
    unconfirmed_criteria = [c for c in criteria if c.get("confirmed_at_kickoff") is False]
    if kickoff_held and unconfirmed_criteria:
        scope -= 8
        neg.append("Success criteria from the sales handoff not confirmed at kickoff: " + "; ".join(c["criterion"] for c in unconfirmed_criteria))
    elif criteria and kickoff_held:
        pos.append("Success criteria confirmed at kickoff")
    unconfirmed = [c for c in handoff.get("commitments", []) if not c.get("confirmed")]
    for c in unconfirmed:
        scope -= 7
        neg.append(f"Unconfirmed sales commitment {c['id']}: {c['commitment']} ({c['note']})")
        flags.append(f"Unconfirmed sales commitment {c['id']}" + ("" if kickoff_held else f", resolve before kickoff {lc.get('kickoff')}"))
    if not handoff:
        neg.append("No sales handoff on file")
    parts["scope"] = max(0, scope)

    score = sum(parts.values())
    tier = "Green" if score >= 75 else "Yellow" if score >= 55 else "Red"

    # commercial flags ----------------------------------------------------------
    days_to_renewal = _days_until(acct["renewal"], as_of)
    if days_to_renewal <= 90:
        flags.insert(0, f"Renewal in {days_to_renewal} days ({acct['renewal']})")
    if slip and slip > 30 and lc.get("forecast_go_live"):
        live_days = (date.fromisoformat(acct["renewal"]) - date.fromisoformat(lc["forecast_go_live"])).days
        flags.append(f"Go-live slip leaves {live_days} days of live use before renewal")

    days_to_go_live = dates.get("days_to_forecast_go_live")
    at_risk = tier == "Red" or (tier == "Yellow" and days_to_go_live is not None and days_to_go_live <= 30) or (
        kickoff_held and bool(unconfirmed)
    )

    return {
        "account_id": aid,
        "name": acct["name"],
        "stage": lc.get("stage", "Adoption"),
        "model": "Launch health",
        "arr": acct["arr"],
        "renewal": acct["renewal"],
        "days_to_renewal": days_to_renewal,
        "score": score,
        "tier": tier,
        "at_risk": at_risk,
        "components": {k: f"{v}/{LAUNCH_WEIGHTS[k]}" for k, v in parts.items()},
        "positive_drivers": pos,
        "negative_drivers": neg,
        "commercial_flags": flags,
        "expansion_signals": [],
        "launch": dates,
    }


def score_portfolio(book: BookOfBusiness) -> list[dict]:
    return sorted((score_account(book, a["account_id"]) for a in book.accounts), key=lambda r: r["score"])


def score_launches(book: BookOfBusiness) -> list[dict]:
    """Launch Health for every account that hasn't gone live, lowest first."""
    return sorted(
        (score_launch(book, a["account_id"]) for a in book.accounts if book.stage(a["account_id"]) in PRE_LIVE_STAGES),
        key=lambda r: r["score"],
    )


def renewal_window_end(book: BookOfBusiness, days: int) -> date:
    return book.as_of + timedelta(days=days)
