"""Tools the agent can call. Each one is a thin, read-only query over the
synthetic book of business. Claude decides which to call and in what order.

Design choices worth calling out:
  * Tools return compact JSON with source ids (ticket ids, note dates) so the
    model can cite evidence in client-ready output.
  * The health score is computed here, in code, not by the model.
  * Unknown accounts return a helpful error listing valid names instead of
    raising, so the agent can recover on its own.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any, Callable

from .data import BookOfBusiness, load_book
from .growth import advocacy_candidates, advocacy_profile, expansion_pipeline, score_expansion
from .health import PRE_LIVE_STAGES, launch_dates, score_account, score_launches, score_portfolio
from .today import daily_plan

ACCOUNT_PARAM = {
    "type": "string",
    "description": "Account name (partial match is fine, e.g. 'Riverbend') or account id (e.g. 'ACC-001').",
}

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "get_account_brief",
        "description": (
            "Everything about ONE account in a single call: the snapshot (contract, lifecycle stage, health score and "
            "drivers, flags, success plan, opportunities, upcoming meetings), 6 months of usage, all support tickets, "
            "NPS feedback, the stakeholder map, the 10 most recent activity notes, and for accounts not yet live the "
            "launch plan and sales handoff; for live accounts a short growth summary (expansion gate and signals, advocacy "
            "eligibility and guardrails). Use this first for any single-account ask (QBR prep, save plan, kickoff "
            "prep, escalation, email draft) instead of calling the individual tools one by one."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "list_accounts",
        "description": (
            "List every account in the book of business with lifecycle stage, ARR, plan, renewal date, health score and tier. "
            "Use this first when the question is about the whole portfolio or you need to find an account."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "segment": {"type": "string", "enum": ["Enterprise", "Mid-Market", "SMB"], "description": "Optional segment filter."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_account_snapshot",
        "description": (
            "One-page snapshot of an account: lifecycle stage and launch dates, contract and commercial details, "
            "rules-based health score with the positive/negative drivers behind it (Launch Health for accounts "
            "not yet live), commercial risk flags, success plan objectives, open opportunities and any upcoming "
            "scheduled meeting."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_usage_trends",
        "description": "Monthly product usage for an account: active users vs seats, sessions, and users per product area (dashboards, workflow_automation, integrations, ai_insights, mobile).",
        "input_schema": {
            "type": "object",
            "properties": {
                "account": ACCOUNT_PARAM,
                "months": {"type": "integer", "minimum": 1, "maximum": 12, "description": "How many recent months to return (default 6)."},
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_support_tickets",
        "description": "Support tickets for an account with priority, category, status, dates and CSAT.",
        "input_schema": {
            "type": "object",
            "properties": {
                "account": ACCOUNT_PARAM,
                "status": {"type": "string", "enum": ["open", "closed", "all"], "description": "Default 'all'."},
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_customer_feedback",
        "description": "NPS survey responses (score 0-10 and verbatim comment) for an account.",
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_stakeholder_map",
        "description": "Customer contacts with title, role in the buying group, sentiment (Champion/Supporter/Neutral/Detractor/Unknown), status (active, new, departed) and last touch date.",
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_activity_notes",
        "description": "CRM activity log for an account: call notes, QBR notes, emails, escalation reviews, newest first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "account": ACCOUNT_PARAM,
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "Max notes to return (default 10)."},
            },
            "required": ["account"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_upcoming_renewals",
        "description": "Accounts renewing within the next N days, with ARR, health tier and renewal opportunity stage.",
        "input_schema": {
            "type": "object",
            "properties": {"days_ahead": {"type": "integer", "minimum": 1, "maximum": 365, "description": "Window in days (default 90)."}},
            "additionalProperties": False,
        },
    },
    {
        "name": "get_portfolio_risk",
        "description": (
            "Portfolio-wide risk view: every account flagged at risk by the health model, sorted by score, with drivers, "
            "commercial flags and ARR at stake. Also returns total ARR and ARR at risk."
        ),
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    # --- Lifecycle add-on: onboarding and implementation ------------------------
    {
        "name": "get_sales_handoff",
        "description": (
            "What sales sold to an account, as handed to CS: why they bought, success criteria as sold (and whether "
            "each was confirmed at kickoff), use cases, technical environment, and commitments made in the sale with a "
            "confirmed flag. Use for kickoff prep and to check for gaps between what was sold and what's being built. "
            "Cite as [handoff SC-1] or [handoff CM-2]."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_launch_plan",
        "description": (
            "Onboarding and implementation status for one account: lifecycle stage and dates (signed, kickoff, "
            "go-live agreed vs forecast, slip), first-value target vs actual, every milestone with owner side "
            "(Customer or Orbitly), baseline vs current due date and status, open blockers with age, what still "
            "stands between today and go-live, and open customer-owned action items. Includes Launch Health. "
            "Cite milestones as [M-0404]."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_launch_risk",
        "description": (
            "Every account that hasn't gone live yet (onboarding or implementation), ranked by Launch Health "
            "(schedule, milestones, blockers, engagement, scope alignment), with drivers, flags, days to forecast "
            "go-live and ARR in launch. Use for 'which launches are at risk?'."
        ),
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    # --- Growth add-on: expansion and advocacy ------------------------------------
    {
        "name": "get_expansion_signals",
        "description": (
            "Expansion view for ONE account: Expansion Readiness score and gate (Ready, Nurture, Not now, No signal, "
            "Not live) with the reason and what must be fixed first; each growth signal (seat pressure, plan ceiling, "
            "module cross-sell, new team) with evidence, suggested motion, estimated ARR and its sizing math from the "
            "fictional price book, and whether an open CRM opportunity already covers it; contraction risks (unused "
            "seats, value doubt, downgrade); and the buyers and champions. Use for AE business cases, the growth part "
            "of QBR prep, and 'is this account ready for an upsell?'. Cite as [expansion: Seat pressure]."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_expansion_pipeline",
        "description": (
            "Whole-book expansion pipeline: every account ranked by gate then Expansion Readiness, with top signals, "
            "estimated new ARR not yet in CRM, ARR already in CRM opportunities, and contraction risks. Use for "
            "'where is my next ARR?' or pipeline reviews with sales."
        ),
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_advocacy_profile",
        "description": (
            "Advocacy view for ONE account: whether it can be asked at all (hard excludes: at risk or Red, open P1, "
            "renewal at risk or in negotiation, not live), each contact's Advocacy Readiness and which asks they "
            "qualify for (Review, Reference call, Case study), promoter quotes, quantified proof points, past asks "
            "and fatigue, logo rights, topics to steer away from, and other guardrails. Use before drafting any "
            "reference, review or case study ask."
        ),
        "input_schema": {"type": "object", "properties": {"account": ACCOUNT_PARAM}, "required": ["account"], "additionalProperties": False},
    },
    {
        "name": "get_advocacy_candidates",
        "description": (
            "Ranked advocates across the whole book for an ask type. Give a prospect's industry, segment and the topic "
            "they care about to use it as a reference matcher: peer fit raises the rank, and accounts where that topic "
            "is a sore spot (open ticket, detractor) are held back with the reason. Also lists accounts excluded and why."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ask_type": {"type": "string", "enum": ["any", "Review", "Reference call", "Case study"],
                             "description": "Which ask. Default any."},
                "industry": {"type": "string", "description": "Prospect's industry, e.g. 'healthcare' or 'manufacturing'."},
                "segment": {"type": "string", "enum": ["Enterprise", "Mid-Market", "SMB"]},
                "topic": {"type": "string", "description": "What the prospect cares about, e.g. 'workflow automation' or 'integrations'."},
            },
            "additionalProperties": False,
        },
    },
    # --- Daily plan add-on --------------------------------------------------------
    {
        "name": "get_daily_plan",
        "description": (
            "The CSM's to-do list for a day, ranked and computed in code across the whole book: meeting prep, open CRM "
            "follow-ups (overdue first), open P1/P2 tickets, blocked or due launch milestones, save plays for at-risk "
            "renewals, renewals nobody has opened, quiet exec sponsors, recent NPS detractors, expansion signals not in "
            "CRM, and off-track success-plan objectives. Each item has a bucket (Today, This week, Coming up), priority, "
            "the reason, evidence ids and often a ready-made ask for drafting the next step. Use for 'what should I do "
            "today?', 'plan my week' or a morning briefing. Cite items by their evidence, e.g. [TK-03] or [M-0404]."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Day to plan, YYYY-MM-DD. Default: the data's as-of date (today)."},
            },
            "additionalProperties": False,
        },
    },
]


class ToolError(Exception):
    pass


def _account(book: BookOfBusiness, ref: str) -> dict:
    acct = book.resolve_account(ref)
    if acct is None:
        names = ", ".join(a["name"] for a in book.accounts)
        raise ToolError(f"No unique account matches '{ref}'. Known accounts: {names}")
    return acct


def list_accounts(book: BookOfBusiness, segment: str | None = None) -> dict:
    rows = []
    for s in score_portfolio(book):
        acct = book.resolve_account(s["account_id"])
        if segment and acct["segment"] != segment:
            continue
        rows.append({
            "account_id": acct["account_id"], "name": acct["name"], "stage": s["stage"], "segment": acct["segment"],
            "industry": acct["industry"], "plan": acct["plan"], "arr": acct["arr"], "renewal": acct["renewal"],
            "health_score": s["score"], "tier": s["tier"], "at_risk": s["at_risk"],
        })
    return {"as_of": book.meta["as_of"], "accounts": sorted(rows, key=lambda r: -r["arr"])}


def get_account_snapshot(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    aid = acct["account_id"]
    contacts = {c["contact_id"]: c for c in book.contacts}
    meetings = [
        {**m, "attendees": [f"{contacts[c]['name']} ({contacts[c]['title']})" for c in m["attendees"] if c in contacts]}
        for m in book.meta.get("upcoming_meetings", [])
        if m["account_id"] == aid
    ]
    return {
        "as_of": book.meta["as_of"],
        "account": acct,
        "lifecycle": launch_dates(book, aid) if book.lifecycle_for(aid) else {"stage": "Adoption"},
        "health": score_account(book, aid),
        "success_plan": book.success_plans.get(aid, {"objectives": [], "note": "No documented success plan"}),
        "opportunities": book.for_account(book.opportunities, aid),
        "upcoming_meetings": meetings,
    }


def get_usage_trends(book: BookOfBusiness, account: str, months: int = 6) -> dict:
    acct = _account(book, account)
    rows = sorted(book.for_account(book.usage, acct["account_id"]), key=lambda r: r["month"])[-months:]
    return {
        "account": acct["name"],
        "note": "monthly_active_users is distinct users that month; *_users columns are users active in that product area.",
        "months": [{k: v for k, v in r.items() if k != "account_id"} for r in rows],
    }


def get_support_tickets(book: BookOfBusiness, account: str, status: str = "all") -> dict:
    acct = _account(book, account)
    rows = book.for_account(book.tickets, acct["account_id"])
    if status != "all":
        rows = [t for t in rows if t["status"] == status]
    rows = sorted(rows, key=lambda t: t["opened"], reverse=True)
    rated = [t["csat"] for t in rows if t["csat"] is not None]
    return {
        "account": acct["name"],
        "count": len(rows),
        "avg_csat_1_to_5": round(sum(rated) / len(rated), 2) if rated else None,
        "tickets": [{k: v for k, v in t.items() if k != "account_id"} for t in rows],
    }


def get_customer_feedback(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    rows = book.for_account(book.nps, acct["account_id"])
    promoters = sum(r["score"] >= 9 for r in rows)
    detractors = sum(r["score"] <= 6 for r in rows)
    return {
        "account": acct["name"],
        "responses": [{k: v for k, v in r.items() if k != "account_id"} for r in rows],
        "nps": round(100 * (promoters - detractors) / len(rows)) if rows else None,
        "note": "NPS = %promoters(9-10) - %detractors(0-6). Small sample sizes; treat as directional.",
    }


def get_stakeholder_map(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    return {"account": acct["name"], "contacts": [{k: v for k, v in c.items() if k != "account_id"} for c in book.for_account(book.contacts, acct["account_id"])]}


def get_activity_notes(book: BookOfBusiness, account: str, limit: int = 10) -> dict:
    acct = _account(book, account)
    rows = sorted(book.for_account(book.notes, acct["account_id"]), key=lambda n: n["date"], reverse=True)[:limit]
    return {"account": acct["name"], "notes": [{k: v for k, v in n.items() if k != "account_id"} for n in rows]}


def get_upcoming_renewals(book: BookOfBusiness, days_ahead: int = 90) -> dict:
    end = book.as_of + timedelta(days=days_ahead)
    out = []
    for acct in book.accounts:
        r = date.fromisoformat(acct["renewal"])
        if book.as_of <= r <= end:
            s = score_account(book, acct["account_id"])
            opp = next((o for o in book.for_account(book.opportunities, acct["account_id"]) if o["type"] == "Renewal"), None)
            out.append({
                "name": acct["name"], "arr": acct["arr"], "renewal": acct["renewal"], "days_to_renewal": (r - book.as_of).days,
                "health_score": s["score"], "tier": s["tier"], "renewal_stage": opp["stage"] if opp else "No renewal opp in CRM",
                "commercial_flags": s["commercial_flags"],
            })
    out.sort(key=lambda r: r["renewal"])
    return {"as_of": book.meta["as_of"], "window_end": end.isoformat(), "renewals": out, "arr_renewing": sum(r["arr"] for r in out)}


def get_portfolio_risk(book: BookOfBusiness) -> dict:
    scored = score_portfolio(book)
    risky = [s for s in scored if s["at_risk"]]
    total = sum(a["arr"] for a in book.accounts)
    at_risk = sum(s["arr"] for s in risky)
    return {
        "as_of": book.meta["as_of"],
        "fiscal_note": book.meta.get("fiscal_note"),
        "total_arr": total,
        "arr_at_risk": at_risk,
        "pct_arr_at_risk": round(100 * at_risk / total, 1),
        "at_risk_accounts": risky,
        "healthy_accounts": [{"name": s["name"], "score": s["score"], "tier": s["tier"], "arr": s["arr"]} for s in scored if not s["at_risk"]],
        "arr_in_launch": sum(s["arr"] for s in scored if s["stage"] in PRE_LIVE_STAGES),
        "method": (
            "Live accounts: rules-based account health (adoption, usage trend, breadth, support, sentiment, relationship); "
            "at risk = Red, or Yellow renewing within 120 days, or downgrade / evaluating-alternatives signals. "
            "Accounts not yet live (onboarding, implementation): Launch Health (schedule, milestones, blockers, engagement, "
            "scope alignment); at risk = Red, Yellow with go-live within 30 days, or an unconfirmed sales commitment past kickoff."
        ),
    }


def get_sales_handoff(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    handoff = book.sales_handoff.get(acct["account_id"])
    if not handoff:
        return {"account": acct["name"], "stage": book.stage(acct["account_id"]),
                "note": "No sales handoff on file. Accounts that went live before handoffs were tracked don't have one."}
    return {"account": acct["name"], "stage": book.stage(acct["account_id"]), "handoff": handoff}


def _remaining_path(milestones: list[dict]) -> list[str]:
    """Open milestones the final go-live milestone still depends on, in due order."""
    by_id = {m["milestone_id"]: m for m in milestones}
    final = [m for m in milestones if m["phase"] == "Go-live"]
    if not final:
        return []
    seen: set[str] = set()
    stack = [max(final, key=lambda m: m["due"])["milestone_id"]]
    while stack:
        mid = stack.pop()
        if mid in seen or mid not in by_id:
            continue
        seen.add(mid)
        stack.extend((by_id[mid]["depends_on"] or "").split(";"))
    open_ = [by_id[m] for m in seen if by_id[m]["status"] != "Done"]
    return [m["milestone_id"] for m in sorted(open_, key=lambda m: m["due"])]


def get_launch_plan(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    aid = acct["account_id"]
    as_of = book.as_of
    if not book.lifecycle_for(aid):
        return {"account": acct["name"], "stage": "Adoption", "note": "No launch record on file; this account is live."}
    milestones = sorted(book.for_account(book.milestones, aid), key=lambda m: m["due"])
    rows = []
    for m in milestones:
        row = {k: v for k, v in m.items() if k != "account_id" and v is not None}
        row["is_first_value"] = bool(m["is_first_value"])
        row["slip_days"] = (date.fromisoformat(m["due"]) - date.fromisoformat(m["baseline_due"])).days
        if m["status"] != "Done" and date.fromisoformat(m["due"]) < as_of:
            row["overdue_days"] = (as_of - date.fromisoformat(m["due"])).days
        if m["blocked_since"]:
            row["blocked_days"] = (as_of - date.fromisoformat(m["blocked_since"])).days
        rows.append(row)
    return {
        "as_of": book.meta["as_of"],
        "account": acct["name"],
        "arr": acct["arr"],
        "lifecycle": launch_dates(book, aid),
        "launch_health": score_account(book, aid) if book.stage(aid) in PRE_LIVE_STAGES else None,
        "milestones": rows,
        "open_blockers": [r for r in rows if r["status"] == "Blocked"],
        "remaining_path_to_go_live": _remaining_path(milestones),
        "open_customer_actions": [r["milestone_id"] + " " + r["name"] for r in rows if r["owner_side"] == "Customer" and r["status"] != "Done"],
    }


def get_launch_risk(book: BookOfBusiness) -> dict:
    launches = score_launches(book)
    return {
        "as_of": book.meta["as_of"],
        "accounts_in_launch": len(launches),
        "arr_in_launch": sum(s["arr"] for s in launches),
        "arr_at_risk": sum(s["arr"] for s in launches if s["at_risk"]),
        "launches": launches,
        "method": "Launch Health = schedule 25 + milestones 20 + blockers 20 + engagement 20 + scope alignment 15. Green >= 75, Yellow 55-74, Red < 55.",
    }


def _compact_expansion(e: dict) -> dict:
    keep = ("gate", "gate_reason", "score", "est_new_arr", "crm_arr", "contraction")
    return {**{k: e[k] for k in keep},
            "signals": [{k: s[k] for k in ("type", "detail", "motion", "est_arr", "in_crm")} for s in e["signals"]]}


def get_expansion_signals(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    return {"as_of": book.meta["as_of"], **score_expansion(book, acct["account_id"]),
            "price_book_note": book.price_book.get("note")}


def get_expansion_pipeline(book: BookOfBusiness) -> dict:
    rows = expansion_pipeline(book)
    live = [r for r in rows if r["gate"] != "Not live"]
    return {
        "as_of": book.meta["as_of"],
        "est_new_arr_ready": sum(r["est_new_arr"] for r in live if r["gate"] == "Ready"),
        "est_new_arr_nurture": sum(r["est_new_arr"] for r in live if r["gate"] == "Nurture"),
        "arr_in_crm_opportunities": sum(r["crm_arr"] for r in live),
        "accounts": [{
            "name": r["name"], "gate": r["gate"], "score": r["score"], "health": r["health"], "tier": r["tier"],
            "arr": r["arr"], "renewal": r["renewal"], "gate_reason": r["gate_reason"],
            "est_new_arr": r["est_new_arr"], "crm_arr": r["crm_arr"],
            "signals": [f"{s['type']}: {s['motion']} (~${s['est_arr']:,}{', in CRM ' + s['in_crm'] if s['in_crm'] else ', new'})" for s in r["signals"]],
            "contraction": [f"{c['type']}: {c['detail']}" for c in r["contraction"]],
        } for r in rows],
        "method": (
            "Expansion Readiness = signals 40 + relationship 25 + timing 20 - friction up to 15. Gate: Not now if at risk, "
            "Red, or renewal At risk / in negotiation; Nurture if signals exist but an open P1/P2, a quiet exec sponsor or "
            "unused seats must be fixed first; Ready otherwise. Sizes use a fictional price book and are estimates."
        ),
    }


def get_advocacy_profile(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    return {"as_of": book.meta["as_of"], **advocacy_profile(book, acct["account_id"])}


def get_advocacy_candidates(book: BookOfBusiness, ask_type: str = "any", industry: str | None = None,
                            segment: str | None = None, topic: str | None = None) -> dict:
    try:
        return {"as_of": book.meta["as_of"], **advocacy_candidates(book, ask_type, industry, segment, topic)}
    except ValueError as e:
        raise ToolError(str(e)) from e


def get_daily_plan(book: BookOfBusiness, date: str | None = None) -> dict:
    try:
        return daily_plan(book, date)
    except ValueError as e:
        raise ToolError(f"Invalid date '{date}': use YYYY-MM-DD") from e


def get_account_brief(book: BookOfBusiness, account: str) -> dict:
    acct = _account(book, account)
    ref = acct["account_id"]
    brief = {
        "snapshot": get_account_snapshot(book, ref),
        "usage": get_usage_trends(book, ref, months=6),
        "support_tickets": get_support_tickets(book, ref),
        "customer_feedback": get_customer_feedback(book, ref),
        "stakeholders": get_stakeholder_map(book, ref),
        "activity_notes": get_activity_notes(book, ref, limit=10),
    }
    if book.stage(ref) in PRE_LIVE_STAGES:
        brief["launch_plan"] = get_launch_plan(book, ref)
        brief["sales_handoff"] = get_sales_handoff(book, ref)
    else:
        adv = advocacy_profile(book, ref)
        brief["growth"] = {
            "expansion": _compact_expansion(score_expansion(book, ref)),
            "advocacy": {"eligible": adv["eligible"], "excluded_because": adv["excluded_because"], "best": adv["best"],
                         "guardrails": adv["guardrails"]},
            "more": "Call get_expansion_signals or get_advocacy_profile for sizing math, contacts and proof points.",
        }
    return brief


_HANDLERS: dict[str, Callable[..., dict]] = {
    "get_account_brief": get_account_brief,
    "list_accounts": list_accounts,
    "get_account_snapshot": get_account_snapshot,
    "get_usage_trends": get_usage_trends,
    "get_support_tickets": get_support_tickets,
    "get_customer_feedback": get_customer_feedback,
    "get_stakeholder_map": get_stakeholder_map,
    "get_activity_notes": get_activity_notes,
    "get_upcoming_renewals": get_upcoming_renewals,
    "get_portfolio_risk": get_portfolio_risk,
    "get_sales_handoff": get_sales_handoff,
    "get_launch_plan": get_launch_plan,
    "get_launch_risk": get_launch_risk,
    "get_expansion_signals": get_expansion_signals,
    "get_expansion_pipeline": get_expansion_pipeline,
    "get_advocacy_profile": get_advocacy_profile,
    "get_advocacy_candidates": get_advocacy_candidates,
    "get_daily_plan": get_daily_plan,
}


def run_tool(name: str, tool_input: dict[str, Any], book: BookOfBusiness | None = None) -> tuple[str, bool]:
    """Execute a tool call. Returns (json_text, is_error)."""
    book = book or load_book()
    handler = _HANDLERS.get(name)
    if handler is None:
        return json.dumps({"error": f"Unknown tool '{name}'"}), True
    try:
        return json.dumps(handler(book, **(tool_input or {})), default=str), False
    except ToolError as e:
        return json.dumps({"error": str(e)}), True
    except TypeError as e:  # bad / missing arguments
        return json.dumps({"error": f"Invalid arguments for {name}: {e}"}), True
