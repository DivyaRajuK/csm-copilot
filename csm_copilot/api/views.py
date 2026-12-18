"""Pure functions that turn the book of business into the JSON the web app shows.

Nothing here scores anything: every number comes from health.py, growth.py and
today.py, so the web app, the CLI and the agent always agree.
"""

from __future__ import annotations

import re
from datetime import date

from ..data import BookOfBusiness
from ..growth import advocacy_bench, advocacy_profile, expansion_pipeline, score_expansion
from ..health import PRE_LIVE_STAGES, score_account, score_portfolio
from ..today import daily_plan
from ..tools import get_account_brief

ENGINES = [
    {"id": "claude", "label": "Claude", "key_help": "https://console.anthropic.com/settings/keys"},
    {"id": "gemini", "label": "Gemini", "key_help": "https://aistudio.google.com/apikey"},
    {"id": "openai", "label": "ChatGPT", "key_help": "https://platform.openai.com/api-keys"},
]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _slugs(book: BookOfBusiness) -> dict[str, dict]:
    return {slugify(a["name"]): a for a in book.accounts}


def account_by_slug(book: BookOfBusiness, slug: str) -> dict | None:
    return _slugs(book).get(slug)


def valid_slugs(book: BookOfBusiness) -> list[str]:
    return sorted(_slugs(book))


def _row(book: BookOfBusiness, s: dict) -> dict:
    a = book.resolve_account(s["account_id"])
    return {**s, "slug": slugify(a["name"]), "segment": a["segment"], "industry": a["industry"],
            "plan": a["plan"], "seats": a["seats"]}


def meta_view(book: BookOfBusiness, hosted: bool = False, engines: list[dict] | None = None) -> dict:
    return {
        "as_of": book.meta["as_of"],
        "vendor": book.meta["vendor"],
        "disclaimer": book.meta.get("disclaimer", ""),
        "hosted": hosted,
        "engines": engines if engines is not None else ENGINES,
    }


def accounts_view(book: BookOfBusiness) -> dict:
    return {"accounts": [_row(book, s) for s in score_portfolio(book)]}


def _pipeline(book: BookOfBusiness) -> list[dict]:
    return [{**r, "slug": slugify(r["name"])} for r in expansion_pipeline(book)]


def _arr_by(rows: list[dict], key: str) -> list[dict]:
    """ARR summed by one field, largest first, as [{key: value, "arr": n}]."""
    sums: dict[str, int] = {}
    for r in rows:
        sums[r[key]] = sums.get(r[key], 0) + r["arr"]
    return [{key: k, "arr": v} for k, v in sorted(sums.items(), key=lambda kv: -kv[1])]


def portfolio_view(book: BookOfBusiness) -> dict:
    rows = accounts_view(book)["accounts"]
    total = sum(a["arr"] for a in book.accounts)
    risky = [r for r in rows if r["at_risk"]]
    at_risk_arr = sum(r["arr"] for r in risky)
    renewal_stage = {o["account_id"]: o["stage"] for o in book.opportunities if o["type"] == "Renewal"}
    renewing = [
        {**r, "crm_stage": renewal_stage.get(r["account_id"], "No renewal opp")}
        for r in sorted(rows, key=lambda r: r["days_to_renewal"]) if 0 <= r["days_to_renewal"] <= 90
    ]
    pipe = [r for r in _pipeline(book) if r["gate"] in {"Ready", "Nurture"}]
    new_arr = sum(r["est_new_arr"] for r in pipe)
    crm_arr = sum(r["crm_arr"] for r in pipe)
    n = len(book.accounts)
    return {
        "total_arr": total,
        "arr_by_segment": _arr_by(rows, "segment"),
        "arr_by_tier": _arr_by(rows, "tier"),
        "accounts": rows,
        "renewing": renewing,
        "expansion": pipe,
        "kpis": {
            "book": {"value": total, "label": "Book ARR", "sublabel": f"{n} accounts"},
            "arr_at_risk": {"value": at_risk_arr, "label": "ARR at risk", "sublabel": f"{at_risk_arr / total:.0%} of book"},
            "accounts_at_risk": {"value": len(risky), "label": "Accounts at risk", "sublabel": f"of {n}"},
            "renewing_90": {"value": sum(r["arr"] for r in renewing), "label": "Renewing in 90 days",
                            "sublabel": f"{len(renewing)} accounts"},
            "expansion": {"value": new_arr, "label": "Expansion pipeline", "sublabel": f"new, ${crm_arr:,} in CRM",
                          "crm_arr": crm_arr},
        },
    }


FEATURE_LABELS = {"dashboards": "Dashboards", "workflow_automation": "Workflow automation",
                  "integrations": "Integrations", "ai_insights": "AI insights", "mobile": "Mobile"}


def _feature_adoption(usage: list[dict]) -> list[dict]:
    """Share of last month's active users in each product area, highest first."""
    if not usage:
        return []
    latest = usage[-1]
    mau = max(latest["monthly_active_users"], 1)
    rows = [{"area": k, "label": v, "users": latest[f"{k}_users"], "share": round(latest[f"{k}_users"] / mau, 3),
             "month": latest["month"]} for k, v in FEATURE_LABELS.items()]
    return sorted(rows, key=lambda r: -r["share"])


def account_view(book: BookOfBusiness, slug: str) -> dict | None:
    acct = account_by_slug(book, slug)
    if acct is None:
        return None
    aid = acct["account_id"]
    score = _row(book, score_account(book, aid))
    out = {
        "account": acct,
        "slug": slug,
        "score": score,
        "upcoming_meetings": [m for m in book.meta.get("upcoming_meetings", []) if m["account_id"] == aid],
        "brief": get_account_brief(book, aid),
        "usage_12m": sorted(book.for_account(book.usage, aid), key=lambda r: r["month"]),
        "contacts": book.for_account(book.contacts, aid),
        "tickets": sorted(book.for_account(book.tickets, aid), key=lambda t: t["opened"], reverse=True),
        "nps": book.for_account(book.nps, aid),
        "notes": sorted(book.for_account(book.notes, aid), key=lambda n: n["date"], reverse=True),
    }
    nps = out["nps"]
    out["avg_nps"] = round(sum(r["score"] for r in nps) / len(nps), 1) if nps else None
    out["feature_adoption"] = _feature_adoption(out["usage_12m"])
    out["components"] = [
        {"component": k, "points": int(v.split("/")[0]), "max": int(v.split("/")[1])} for k, v in score["components"].items()
    ]
    if score["stage"] in PRE_LIVE_STAGES:
        out["milestones"] = sorted(book.for_account(book.milestones, aid), key=lambda m: m["due"])
    else:
        out["expansion"] = score_expansion(book, aid)
        out["advocacy"] = advocacy_profile(book, aid)
    return out


def today_view(book: BookOfBusiness, day: date) -> dict:
    plan = daily_plan(book, day)
    names = {a["account_id"]: slugify(a["name"]) for a in book.accounts}
    plan["tasks"] = [{**t, "slug": names.get(t.get("account_id"))} for t in plan["tasks"]]
    return plan


def expansion_view(book: BookOfBusiness) -> dict:
    rows = [r for r in _pipeline(book) if r["gate"] != "Not live"]
    contraction = [{"name": r["name"], "slug": r["slug"], **c} for r in rows for c in r["contraction"]]

    def gate_total(gate: str) -> dict:
        hits = [r for r in rows if r["gate"] == gate]
        return {"new_arr": sum(r["est_new_arr"] for r in hits), "accounts": len(hits)}

    totals = {"ready": gate_total("Ready"), "nurture": gate_total("Nurture"), "crm_arr": sum(r["crm_arr"] for r in rows)}
    return {"rows": rows, "contraction": contraction, "totals": totals}


def _bench_summary(r: dict) -> dict:
    """The one line the advocate bench shows per account (best ask, or why the account is held back)."""
    best = r["best"]
    if best:
        return {"ask": best["ask"], "contact": best["contact"], "readiness": best["readiness"],
                "guardrail": "; ".join(r["guardrails"])}
    reasons = r["excluded_because"] or [
        next((c["not_eligible_because"][0] for c in r["contacts"] if c["not_eligible_because"]), "")]
    return {"ask": "Not now" if r["excluded_because"] else "Nurture", "contact": None, "readiness": 0,
            "guardrail": reasons[0]}


def advocates_view(book: BookOfBusiness) -> dict:
    return {"rows": [{**r, "slug": slugify(r["name"]), "summary": _bench_summary(r)} for r in advocacy_bench(book)]}


def resolve_source(book: BookOfBusiness, ref: str, account_slug: str | None = None) -> dict | None:
    """Turn a citation id from an answer ([T-5101], [M-0404], [note 2026-11-18], [handoff CM-2]) into its record."""
    ref = ref.strip()
    acct = account_by_slug(book, account_slug) if account_slug else None
    if re.fullmatch(r"T-\d+", ref, re.I):
        rec = next((t for t in book.tickets if t["ticket_id"].upper() == ref.upper()), None)
        return {"kind": "ticket", "ref": ref, "record": rec} if rec else None
    if re.fullmatch(r"M-\d+", ref, re.I):
        rec = next((m for m in book.milestones if m["milestone_id"].upper() == ref.upper()), None)
        return {"kind": "milestone", "ref": ref, "record": rec} if rec else None
    # Notes and handoff commitments are numbered per account. Without an account (a portfolio-wide answer),
    # take the one account that has a match; if several do, the citation is ambiguous.
    m = re.fullmatch(r"note (\d{4}-\d{2}-\d{2})", ref, re.I)
    if m:
        hits = [n for n in book.notes if n["date"] == m.group(1) and (not acct or n["account_id"] == acct["account_id"])]
        return _sourced(book, "note", ref, hits)
    m = re.fullmatch(r"handoff (CM-\d+)", ref, re.I)
    if m:
        hits = [{**c, "account_id": aid} for aid, h in book.sales_handoff.items() if not acct or aid == acct["account_id"]
                for c in h.get("commitments", []) if c["id"].upper() == m.group(1).upper()]
        return _sourced(book, "handoff", ref, hits)
    return None


def _sourced(book: BookOfBusiness, kind: str, ref: str, hits: list[dict]) -> dict | None:
    """The one matching record and the account it belongs to, or None when there are none or several."""
    if len({h["account_id"] for h in hits}) != 1:
        return None
    rec = hits[0]
    name = next(a["name"] for a in book.accounts if a["account_id"] == rec["account_id"])
    if kind == "handoff":
        rec = {k: v for k, v in rec.items() if k != "account_id"}
    return {"kind": kind, "ref": ref, "record": rec, "account": {"name": name, "slug": slugify(name)}}
