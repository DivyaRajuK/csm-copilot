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
Separately, commercial risk flags (renewal soon, downgrade asked, budget cut)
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


def score_account(book: BookOfBusiness, account_id: str) -> dict:
    as_of = book.as_of
    acct = book.resolve_account(account_id)
    if acct is None:
        raise KeyError(account_id)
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


def score_portfolio(book: BookOfBusiness) -> list[dict]:
    return sorted((score_account(book, a["account_id"]) for a in book.accounts), key=lambda r: r["score"])


def renewal_window_end(book: BookOfBusiness, days: int) -> date:
    return book.as_of + timedelta(days=days)
