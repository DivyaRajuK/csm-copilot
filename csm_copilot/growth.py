"""Expansion and advocacy: rules-based, like the health score.

Code finds the signals and enforces the guardrails; the model writes the
business case and the asks. One rule runs through both halves:

    fix before you sell, and never ask an unhappy customer for a favor.

Expansion Readiness (0-100), live accounts only:

  signals       40  seat pressure, plan ceiling, module cross-sell, new team
  relationship  25  account health, active champion, promoter NPS
  timing        20  renewal 60-240 days out (co-term), a recent proven win
  friction     -15  open P1/P2 tickets, detractors

  Gate (matters more than the number):
    Not now  - account at risk or Red, or the renewal is At risk / in negotiation
    Nurture  - signals are real but something must be fixed first (open P1/P2,
               a quiet executive sponsor, unused seats to redeploy)
    Ready    - otherwise, with at least one signal

Advocacy Readiness (0-100) per contact, live accounts only:

  sentiment   30  promoter NPS (9-10, last 6 months) from this contact, champion
  proof       25  success-plan goal achieved, a quantified outcome in notes or NPS
  stability   20  live 6+ months, no open P1/P2, renewal safe
  fatigue     15  last ask > 90 days ago, fewer than 3 asks in 12 months
  permission  10  logo rights on file, contact willing

  Hard excludes (never put forward): account at risk or Red, an open P1,
  renewal At risk or in negotiation, not live yet, contact opted out or
  departed, or asked in the last 90 days.
"""

from __future__ import annotations

import math
import re
from datetime import date

from .data import BookOfBusiness
from .health import PRE_LIVE_STAGES, score_account

SEAT_PRESSURE = 0.85  # MAU / seats at or above this is a signal
SEAT_TARGET = 0.80  # size seat adds to get back to this utilization
PLAN_CEILING = 0.80  # usage at this share of a plan limit is a signal
MODULE_ADOPTION = 0.45  # share of active users on the adjacent feature
SHELFWARE = 0.60  # utilization below this is a contraction risk
FATIGUE_DAYS = 90
PROMOTER_WINDOW_DAYS = 183
VALUE_DOUBT = ["justify the cost", "not sure we use enough", "went back to spreadsheets"]
QUANTIFIED = re.compile(r"\b\d+(?:\.\d+)?%|\bin half\b|\b\d+ minutes\b|\bweeks early\b", re.I)
ASK_TYPES = ["Review", "Reference call", "Case study"]
BLOCKING_RENEWAL_STAGES = {"At risk", "Negotiation"}


def _days_since(d: str | None, as_of: date) -> int | None:
    return None if not d else (as_of - date.fromisoformat(d)).days


def _latest_usage(book: BookOfBusiness, aid: str) -> list[dict]:
    return sorted(book.for_account(book.usage, aid), key=lambda r: r["month"])


def _price_per_seat(acct: dict) -> int:
    return round(acct["arr"] / acct["seats"]) if acct["seats"] else 0


def _open_tickets(book: BookOfBusiness, aid: str, priorities=("P1", "P2")) -> list[dict]:
    return [t for t in book.for_account(book.tickets, aid) if t["status"] == "open" and t["priority"] in priorities]


def _renewal_opp(book: BookOfBusiness, aid: str) -> dict | None:
    return next((o for o in book.for_account(book.opportunities, aid) if o["type"] == "Renewal"), None)


def _text(book: BookOfBusiness, aid: str) -> list[tuple[str, str]]:
    """(citation, lowercase text) for every note and NPS verbatim on the account."""
    out = [(f"note {n['date']}", n["summary"]) for n in book.for_account(book.notes, aid)]
    out += [(f"NPS {r['respondent']}", r["verbatim"]) for r in book.for_account(book.nps, aid)]
    return out


def _match_opp(book: BookOfBusiness, aid: str, kind: str, label: str) -> dict | None:
    """Tie a signal to an open expansion opportunity in CRM, if one covers it."""
    for o in book.for_account(book.opportunities, aid):
        if o["type"] != "Expansion":
            continue
        name = o["name"].lower()
        if (kind == "Seat pressure" and "seat" in name) or (kind == "Module cross-sell" and label.lower() in name):
            return o
    return None


# ---------------------------------------------------------------------------
# Expansion
# ---------------------------------------------------------------------------

def expansion_signals(book: BookOfBusiness, aid: str) -> tuple[list[dict], list[dict]]:
    """(signals, contraction risks) for one live account."""
    acct = book.resolve_account(aid)
    usage = _latest_usage(book, aid)
    if not usage:
        return [], []
    latest = usage[-1]
    mau, seats = latest["monthly_active_users"], latest["seats_purchased"]
    util = mau / seats if seats else 0
    pps = _price_per_seat(acct)
    plans = book.price_book.get("plans", {})
    modules = book.price_book.get("modules", {})
    owned = {e["module"] for e in book.for_account(book.entitlements, aid)}
    signals: list[dict] = []
    contraction: list[dict] = []

    # seat pressure ---------------------------------------------------------
    trend_note = ""
    if len(usage) >= 4:
        slope = (mau - usage[-4]["monthly_active_users"]) / 3
        months_left = max(0, (date.fromisoformat(acct["renewal"]) - book.as_of).days / 30.4)
        projected = (mau + slope * months_left) / seats if seats else 0
        trend_note = f"; on the current 3-month trend, {projected:.0%} by renewal"
    else:
        projected = util
    if util >= SEAT_PRESSURE or projected >= 0.95:
        add = max(0, math.ceil(mau / SEAT_TARGET) - seats)
        signals.append({
            "type": "Seat pressure",
            "detail": f"{mau} of {seats} seats active ({util:.0%}) in {latest['month']}{trend_note}",
            "evidence": [f"usage {latest['month']}"],
            "motion": f"Add about {add} seats",
            "est_arr": add * pps,
            "sizing": f"{add} seats to get back to {SEAT_TARGET:.0%} use x ${pps:,} per seat (this account's price)",
        })

    # plan ceiling ----------------------------------------------------------
    plan = plans.get(acct["plan"], {})
    nxt = plan.get("next_plan")
    for key, limit in plan.get("limits", {}).items():
        used = latest.get(key, 0) or 0
        if limit and used / limit >= PLAN_CEILING and nxt:
            gap = plans[nxt]["list_per_seat"] - pps
            feature = key.replace("_users", "").replace("_", " ")
            signals.append({
                "type": "Plan ceiling",
                "detail": f"{used} users on {feature}, {used / limit:.0%} of the {acct['plan']} plan limit of {limit}",
                "evidence": [f"usage {latest['month']}", "price book"],
                "motion": f"Upgrade {acct['plan']} to {nxt}",
                "est_arr": max(0, gap) * seats,
                "sizing": f"(${plans[nxt]['list_per_seat']:,} {nxt} list - ${pps:,} current) x {seats} seats",
                "covers_feature": key.replace("_users", ""),
            })
    upgraded_features = {s["covers_feature"] for s in signals if s.get("covers_feature")}

    # module cross-sell -----------------------------------------------------
    texts = _text(book, aid)
    for mod, cfg in modules.items():
        if mod in owned or cfg["feature"] in upgraded_features:
            continue
        users = latest.get(f"{cfg['feature']}_users", 0) or 0
        share = users / mau if mau else 0
        asks = [cite for cite, t in texts if any(k in t.lower() for k in cfg["keywords"])]
        if share >= MODULE_ADOPTION or asks:
            why = f"{users} of {mau} active users ({share:.0%}) on {cfg['feature'].replace('_', ' ')}"
            signals.append({
                "type": "Module cross-sell",
                "detail": f"Not licensed for {mod}; {why}" + (f"; asked for in {', '.join(asks)}" if asks else ""),
                "evidence": [f"usage {latest['month']}", "entitlements"] + asks,
                "motion": f"Add {mod}",
                "est_arr": users * cfg["per_user"],
                "sizing": f"{users} users on the adjacent feature x ${cfg['per_user']:,} per user",
                "module": mod,
            })

    # new team (whitespace) -------------------------------------------------
    unused = max(0, seats - mau)
    for w in book.for_account(book.whitespace, aid):
        if w["status"] not in {"Interested", "Piloting"}:
            continue
        need = w["est_users"]
        redeploy = util < 0.70 and unused > 0
        buy = max(0, need - unused) if redeploy else need
        contact = next((c for c in book.contacts if c["contact_id"] == w["contact_id"]), None)
        signals.append({
            "type": "New team",
            "detail": f"{w['business_unit']}: about {need} users, {w['status'].lower()}"
                      + (f" (contact {contact['name']}, {contact['title']})" if contact else ""),
            "evidence": [e for e in [w["source"], "whitespace"] if e],
            "motion": "Redeploy unused seats first" if redeploy and buy == 0 else f"Add about {buy} seats for {w['business_unit']}",
            "est_arr": buy * pps,
            "sizing": (f"{need} users, {min(need, unused)} covered by unused seats, {buy} to buy x ${pps:,}" if redeploy
                       else f"{need} users x ${pps:,} per seat"),
            "opportunity_id": w["opportunity_id"],
        })

    # tie signals to CRM ----------------------------------------------------
    for s in signals:
        opp = None
        if s.get("opportunity_id"):
            opp = next((o for o in book.opportunities if o["opportunity_id"] == s["opportunity_id"]), None)
        opp = opp or _match_opp(book, aid, s["type"], s.get("module", ""))
        s["in_crm"] = opp["opportunity_id"] if opp else None
        if opp:
            s["crm"] = f"{opp['opportunity_id']} {opp['name']} (+${opp['arr_delta']:,}, {opp['stage']})"

    # contraction -----------------------------------------------------------
    if util < SHELFWARE:
        contraction.append({"type": "Unused seats", "detail": f"{mau} of {seats} seats active ({util:.0%}); {unused} unused",
                            "arr_exposed": unused * pps, "evidence": [f"usage {latest['month']}"]})
    for cite, t in texts:
        hit = next((k for k in VALUE_DOUBT if k in t.lower()), None)
        if hit:
            contraction.append({"type": "Value doubt", "detail": f'"{t}"', "evidence": [cite], "arr_exposed": None})
    opp = _renewal_opp(book, aid)
    if opp and "downgrade" in opp["name"].lower():
        contraction.append({"type": "Downgrade requested", "detail": f"{opp['opportunity_id']} {opp['name']} ({opp['stage']})",
                            "evidence": [opp["opportunity_id"]], "arr_exposed": None})
    return signals, contraction


def score_expansion(book: BookOfBusiness, account_id: str) -> dict:
    acct = book.resolve_account(account_id)
    if acct is None:
        raise KeyError(account_id)
    aid = acct["account_id"]
    health = score_account(book, aid)
    base = {"account_id": aid, "name": acct["name"], "plan": acct["plan"], "arr": acct["arr"], "renewal": acct["renewal"],
            "health": health["score"], "tier": health["tier"], "stage": health["stage"]}
    if health["stage"] in PRE_LIVE_STAGES:
        return {**base, "score": None, "gate": "Not live", "gate_reason": "Not live yet: land the launch before any growth motion.",
                "signals": [], "contraction": [], "est_new_arr": 0, "crm_arr": 0, "components": {}}

    signals, contraction = expansion_signals(book, aid)
    as_of = book.as_of
    contacts = book.for_account(book.contacts, aid)
    nps = book.for_account(book.nps, aid)
    open_hi = _open_tickets(book, aid)

    pts = {"Seat pressure": 12, "Plan ceiling": 12, "Module cross-sell": 10, "New team": 12}
    sig = min(40, sum(pts[s["type"]] + (3 if s["type"] == "New team" and "piloting" in s["detail"] else 0) for s in signals))
    rel = round(15 * health["score"] / 100)
    if any(c["sentiment"] == "Champion" and c["status"].startswith("active") for c in contacts):
        rel += 5
    if any(r["score"] >= 9 and (_days_since(r["date"], as_of) or 999) <= PROMOTER_WINDOW_DAYS for r in nps):
        rel += 5
    days = health["days_to_renewal"]
    timing = 12 if 60 <= days <= 240 else 6 if days > 240 else 2
    if _proof(book, aid)["achieved"] or _proof(book, aid)["quantified"]:
        timing += 8
    detractors = [c for c in contacts if c["sentiment"] == "Detractor"] + [
        r for r in nps if r["score"] <= 6 and (_days_since(r["date"], as_of) or 999) <= PROMOTER_WINDOW_DAYS]
    friction = -min(15, 5 * len(open_hi) + 5 * len(detractors))
    parts = {"signals": sig, "relationship": rel, "timing": timing, "friction": friction}
    score = max(0, min(100, sum(parts.values())))

    renewal = _renewal_opp(book, aid)
    sponsors = [c for c in contacts if c["role"] == "Executive sponsor" and c["status"].startswith("active")]
    quiet = [c for c in sponsors if (_days_since(c["last_touch"], as_of) or 999) > 60]
    blockers: list[str] = []
    if health["at_risk"] or health["tier"] == "Red":
        gate, reason = "Not now", f"Account is {health['tier']}{' and at risk' if health['at_risk'] else ''}: run the save play, not a sale."
    elif renewal and renewal["stage"] in BLOCKING_RENEWAL_STAGES:
        gate, reason = "Not now", f"Renewal {renewal['opportunity_id']} is {renewal['stage']}: secure it first."
    else:
        blockers += [f"Close {t['ticket_id']} (open {t['priority']}, {t['category']}: {t['subject']})" for t in open_hi]
        blockers += [f"Re-engage executive sponsor {c['name']} (last touch {c['last_touch']})" for c in quiet]
        if any(c["type"] == "Unused seats" for c in contraction):
            blockers.append("Redeploy unused seats before selling more")
        if not signals:
            gate, reason = "No signal", "No expansion signal in the data yet."
        elif blockers:
            gate, reason = "Nurture", "Real signals, but fix first: " + "; ".join(blockers)
        else:
            gate, reason = "Ready", "Healthy account with signals and nothing to fix first."

    crm_ids = {s["in_crm"] for s in signals if s["in_crm"]}
    crm_arr = sum(o["arr_delta"] for o in book.opportunities if o["opportunity_id"] in crm_ids)
    return {
        **base,
        "score": score,
        "components": {"signals": f"{sig}/40", "relationship": f"{rel}/25", "timing": f"{timing}/20", "friction": f"{friction}/-15"},
        "gate": gate,
        "gate_reason": reason,
        "blockers": blockers,
        "signals": signals,
        "contraction": contraction,
        "est_new_arr": sum(s["est_arr"] for s in signals if not s["in_crm"]),
        "crm_arr": crm_arr,
        "buyers": [{"name": c["name"], "title": c["title"], "role": c["role"], "sentiment": c["sentiment"]}
                   for c in contacts if c["role"] in {"Executive sponsor", "Economic buyer", "Business owner", "Owner",
                                                      "Prospective new team lead"} or c["sentiment"] == "Champion"],
        "days_to_renewal": days,
    }


GATE_ORDER = {"Ready": 0, "Nurture": 1, "No signal": 2, "Not now": 3, "Not live": 4}


def expansion_pipeline(book: BookOfBusiness) -> list[dict]:
    rows = [score_expansion(book, a["account_id"]) for a in book.accounts]
    return sorted(rows, key=lambda r: (GATE_ORDER[r["gate"]], -(r["score"] or 0)))


# ---------------------------------------------------------------------------
# Advocacy
# ---------------------------------------------------------------------------

def _proof(book: BookOfBusiness, aid: str) -> dict:
    plan = book.success_plans.get(aid, {}).get("objectives", [])
    achieved = [f"{o['goal']}: {o['metric']} ({o['status']})" for o in plan if o["status"].startswith("Achieved")]
    achieved += [f"{o['goal']}: {o['status']}" for o in plan if "on track" in o["status"].lower() and QUANTIFIED.search(o["status"])]
    quantified = [{"source": cite, "text": t} for cite, t in _text(book, aid) if QUANTIFIED.search(t)]
    return {"achieved": achieved, "quantified": quantified}


def _promoter(book: BookOfBusiness, contact: dict) -> dict | None:
    rows = [r for r in book.nps if r["account_id"] == contact["account_id"] and r["respondent"] == contact["name"]
            and r["score"] >= 9 and (_days_since(r["date"], book.as_of) or 999) <= PROMOTER_WINDOW_DAYS]
    return max(rows, key=lambda r: r["date"]) if rows else None


def _restricted_topics(book: BookOfBusiness, aid: str) -> list[str]:
    topics = [f"{t['category']} (open {t['priority']} {t['ticket_id']})" for t in _open_tickets(book, aid)]
    topics += [f"Detractor: {r['respondent']} ({r['score']}): \"{r['verbatim']}\"" for r in book.for_account(book.nps, aid)
               if r["score"] <= 6 and (_days_since(r["date"], book.as_of) or 999) <= PROMOTER_WINDOW_DAYS]
    return topics


def advocacy_profile(book: BookOfBusiness, account_id: str) -> dict:
    acct = book.resolve_account(account_id)
    if acct is None:
        raise KeyError(account_id)
    aid = acct["account_id"]
    as_of = book.as_of
    health = score_account(book, aid)
    renewal = _renewal_opp(book, aid)
    open_p1 = _open_tickets(book, aid, ("P1",))
    open_hi = _open_tickets(book, aid)
    asks = [a for a in book.advocacy if a["account_id"] == aid]
    base = {"account_id": aid, "name": acct["name"], "industry": acct["industry"], "segment": acct["segment"],
            "health": health["score"], "tier": health["tier"], "logo_rights": acct.get("logo_rights") or "Ask legal",
            "past_asks": [{k: v for k, v in a.items() if k != "account_id"} for a in sorted(asks, key=lambda a: a["date"], reverse=True)]}

    excludes: list[str] = []
    if health["stage"] in PRE_LIVE_STAGES:
        excludes.append(f"Not live yet ({health['stage']})")
    if health["at_risk"] or health["tier"] == "Red":
        excludes.append(f"Account is {health['tier']}{' and at risk' if health['at_risk'] else ''}")
    if open_p1:
        excludes.append("Open P1: " + ", ".join(t["ticket_id"] for t in open_p1))
    if renewal and renewal["stage"] in BLOCKING_RENEWAL_STAGES:
        excludes.append(f"Renewal {renewal['opportunity_id']} is {renewal['stage']}")
    if excludes:
        return {**base, "eligible": False, "excluded_because": excludes, "contacts": [], "best": None,
                "guardrails": ["No advocacy asks until this account is live, stable and happy."]}

    proof = _proof(book, aid)
    restricted = _restricted_topics(book, aid)
    live_since = (book.lifecycle_for(aid) or {}).get("actual_go_live") or acct["start"]
    live_days = _days_since(live_since, as_of) or 0
    open_deals = [o for o in book.for_account(book.opportunities, aid) if o["type"] == "Expansion"]
    logo = base["logo_rights"]

    people = []
    for c in book.for_account(book.contacts, aid):
        mine = [a for a in asks if a["contact_id"] == c["contact_id"]]
        last = max((a["date"] for a in mine), default=None)
        since_last = _days_since(last, as_of)
        in_year = [a for a in mine if (_days_since(a["date"], as_of) or 999) <= 365]
        promo = _promoter(book, c)
        why_not = []
        if (c.get("advocate") or "") == "Opted out":
            why_not.append("Opted out of advocacy")
        if not c["status"].startswith("active"):
            why_not.append(f"Not active ({c['status']})")
        if since_last is not None and since_last < FATIGUE_DAYS:
            why_not.append(f"Asked {since_last} days ago ({last}); wait until day {FATIGUE_DAYS}")
        if not promo:
            why_not.append("No promoter NPS (9-10) from this contact in the last 6 months")

        parts = {
            "sentiment": (20 if promo else 0) + (10 if c["sentiment"] == "Champion" else 5 if c["sentiment"] == "Supporter" else 0),
            "proof": (15 if proof["achieved"] else 0) + (10 if proof["quantified"] else 0),
            "stability": (7 if live_days >= 180 else 0) + (8 if not open_hi else 0) + (5 if not renewal or renewal["stage"] not in BLOCKING_RENEWAL_STAGES else 0),
            "fatigue": (10 if since_last is None or since_last >= FATIGUE_DAYS else 0) + (5 if len(in_year) < 3 else 0),
            "permission": {"Yes": 5, "Ask legal": 2}.get(logo, 0) + {"Willing": 5, "Not asked": 2}.get(c.get("advocate") or "Not asked", 0),
        }
        eligible: list[str] = []
        if not why_not and health["tier"] == "Green":
            eligible.append("Review")
            if c["sentiment"] == "Champion":
                eligible.append("Reference call")
                if (c["role"] == "Executive sponsor" and (proof["quantified"] or proof["achieved"]) and not open_hi
                        and logo in {"Yes", "Ask legal"}):
                    eligible.append("Case study")
        people.append({
            "contact_id": c["contact_id"], "name": c["name"], "title": c["title"], "role": c["role"], "sentiment": c["sentiment"],
            "advocate": c.get("advocate") or "Not asked",
            "promoter_quote": f"{promo['score']}/10 on {promo['date']}: \"{promo['verbatim']}\"" if promo else None,
            "readiness": sum(parts.values()), "components": parts, "eligible_for": eligible,
            "last_asked": last, "asks_last_12_months": len(in_year), "not_eligible_because": why_not,
        })
    people.sort(key=lambda p: (-len(p["eligible_for"]), -p["readiness"]))

    guardrails: list[str] = []
    if restricted:
        guardrails.append("Steer away from: " + "; ".join(restricted))
    for o in open_deals:
        guardrails.append(f"Expansion deal {o['opportunity_id']} is open ({o['stage']}): make the ask after it closes, unless the customer offers.")
    if logo == "Ask legal":
        guardrails.append("Logo rights not on file: confirm with the customer's legal team before any public use (case study, logo).")
    if logo == "No":
        guardrails.append("No logo rights: no public case study or logo use; private reference calls and anonymous reviews only.")

    best = next((p for p in people if p["eligible_for"]), None)
    return {
        **base,
        "eligible": best is not None,
        "excluded_because": [],
        "proof": proof,
        "restricted_topics": restricted,
        "guardrails": guardrails,
        "best": None if not best else {"contact": best["name"], "ask": best["eligible_for"][-1], "readiness": best["readiness"]},
        "contacts": people,
    }


def advocacy_bench(book: BookOfBusiness) -> list[dict]:
    """Every live account's best advocate, eligible first."""
    rows = [advocacy_profile(book, a["account_id"]) for a in book.accounts]
    return sorted(rows, key=lambda r: (not r["eligible"], -(r["best"]["readiness"] if r["best"] else 0), -r["health"]))


def advocacy_candidates(book: BookOfBusiness, ask_type: str = "any", industry: str | None = None,
                        segment: str | None = None, topic: str | None = None) -> dict:
    """Ranked advocates across the book; with industry/topic, a reference matcher."""
    wanted = None if ask_type.lower() == "any" else next((t for t in ASK_TYPES if t.lower() == ask_type.lower()), None)
    if ask_type.lower() != "any" and wanted is None:
        raise ValueError(f"ask_type must be one of: any, {', '.join(ASK_TYPES)}")
    out, held_back, excluded = [], [], []
    for prof in (advocacy_profile(book, a["account_id"]) for a in book.accounts):
        if not prof["eligible"]:
            excluded.append({"account": prof["name"], "why": prof["excluded_because"] or ["No contact clears the bar"]})
            continue
        for p in prof["contacts"]:
            if not p["eligible_for"] or (wanted and wanted not in p["eligible_for"]):
                continue
            if topic and any(topic.lower() in r.lower() for r in prof["restricted_topics"]):
                held_back.append({"account": prof["name"], "contact": p["name"],
                                  "why": f"Topic '{topic}' is a sore spot here: " + "; ".join(prof["restricted_topics"])})
                continue
            fit = 0
            fit_why = []
            if industry and any(w in prof["industry"].lower() for w in industry.lower().split() if len(w) > 3):
                fit += 15
                fit_why.append(f"same industry ({prof['industry']})")
            if segment and segment.lower() == prof["segment"].lower():
                fit += 10
                fit_why.append(f"same segment ({prof['segment']})")
            out.append({
                "account": prof["name"], "account_id": prof["account_id"], "industry": prof["industry"], "segment": prof["segment"],
                "contact": p["name"], "title": p["title"], "eligible_for": p["eligible_for"],
                "readiness": p["readiness"], "peer_fit": fit, "fit_why": fit_why, "rank_score": p["readiness"] + fit,
                "promoter_quote": p["promoter_quote"], "last_asked": p["last_asked"], "guardrails": prof["guardrails"],
                "proof": [q["text"] for q in prof["proof"]["quantified"]][:3],
            })
    out.sort(key=lambda r: -r["rank_score"])
    return {"ask_type": wanted or "any", "filters": {"industry": industry, "segment": segment, "topic": topic},
            "candidates": out, "held_back_for_topic": held_back, "excluded_accounts": excluded}
