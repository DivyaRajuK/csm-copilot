"""Command-line entry point.

  python -m csm_copilot "Prep me for tomorrow's QBR with Riverbend Health"
  python -m csm_copilot                      # interactive chat
  python -m csm_copilot --health             # portfolio health table, no API key needed
  python -m csm_copilot --launch             # onboarding and implementation launches, no API key needed
  python -m csm_copilot --expansion          # expansion pipeline and contraction risks, no API key needed
  python -m csm_copilot --advocates          # who can be asked for a review, reference or case study, no API key needed
  python -m csm_copilot --today              # today's to-do list for the CSM, no API key needed
  python -m csm_copilot --today --date 2026-12-10   # plan another day
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from .data import load_book
from .growth import advocacy_bench, expansion_pipeline
from .health import score_launches, score_portfolio
from .today import daily_plan

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def print_health_table() -> None:
    book = load_book()
    print(f"\nPortfolio health as of {book.meta['as_of']}  ({book.meta['vendor']}, synthetic data)\n")
    print(f"{'Account':28} {'Stage':14} {'ARR':>10} {'Renewal':>11} {'Score':>5}  {'Tier':6} {'Risk':4}  Weakest areas")
    print("-" * 120)
    for s in score_portfolio(book):
        mark = "*" if s["model"] == "Launch health" else " "
        print(f"{s['name'][:28]:28} {s['stage']:14} {s['arr']:>10,} {s['renewal']:>11} {s['score']:>4}{mark}  {s['tier']:6} {'YES' if s['at_risk'] else '':4}  {_weakest(s)[:40]}")
    print("\n* Launch Health: account not live yet, scored on schedule, milestones, blockers, engagement and scope.\n")


def _weakest(s: dict) -> str:
    ratios = {k: int(v.split("/")[0]) / int(v.split("/")[1]) for k, v in s["components"].items()}
    return ", ".join(f"{k} {s['components'][k]}" for k in sorted(ratios, key=ratios.get)[:2] if ratios[k] < 0.7)


def print_launch_table() -> None:
    book = load_book()
    launches = score_launches(book)
    print(f"\nLaunches (onboarding and implementation) as of {book.meta['as_of']}  ({book.meta['vendor']}, synthetic data)\n")
    print(f"{'Account':28} {'Stage':14} {'ARR':>9} {'Go-live':>11} {'Slip':>5} {'Score':>5}  {'Tier':6} {'Risk':4}  Weakest areas")
    print("-" * 120)
    for s in launches:
        lc = s["launch"]
        print(f"{s['name'][:28]:28} {s['stage']:14} {s['arr']:>9,} {lc.get('forecast_go_live') or '':>11} {lc.get('go_live_slip_days', 0):>4}d {s['score']:>5}  {s['tier']:6} {'YES' if s['at_risk'] else '':4}  {_weakest(s)[:36]}")
    print(f"\nARR in launch: ${sum(s['arr'] for s in launches):,}. Slip = forecast go-live vs the date agreed at kickoff.\n")


def print_expansion_table() -> None:
    book = load_book()
    rows = [r for r in expansion_pipeline(book) if r["gate"] != "Not live"]
    print(f"\nExpansion pipeline as of {book.meta['as_of']}  ({book.meta['vendor']}, synthetic data, fictional price book)\n")
    print(f"{'Account':28} {'Gate':9} {'Score':>5} {'Health':>6} {'New ARR':>9} {'In CRM':>8}  Signals / why")
    print("-" * 120)
    for r in rows:
        sig = "; ".join(f"{s['type']}" + (f" ({s['in_crm']})" if s["in_crm"] else "") for s in r["signals"])
        why = sig if r["gate"] == "Ready" else r["gate_reason"]
        print(f"{r['name'][:28]:28} {r['gate']:9} {r['score']:>5} {r['health']:>6} {r['est_new_arr']:>9,} {r['crm_arr']:>8,}  {why[:52]}")
    ready = sum(r["est_new_arr"] for r in rows if r["gate"] == "Ready")
    nurture = sum(r["est_new_arr"] for r in rows if r["gate"] == "Nurture")
    crm = sum(r["crm_arr"] for r in rows)
    print(f"\nNew ARR not in CRM: ${ready:,} ready, ${nurture:,} after a fix. Already in CRM opportunities: ${crm:,}.")
    shrink = [(r["name"], c) for r in rows for c in r["contraction"]]
    if shrink:
        print("\nContraction risks:")
        for name, c in shrink:
            print(f"  {name[:28]:28} {c['type']}: {c['detail'][:80]}")
    print()


def print_advocates_table() -> None:
    book = load_book()
    print(f"\nAdvocate bench as of {book.meta['as_of']}  ({book.meta['vendor']}, synthetic data)\n")
    print(f"{'Account':28} {'Best contact':18} {'Best ask':15} {'Ready':>5}  Guardrail / why not")
    print("-" * 120)
    for r in advocacy_bench(book):
        if r["best"]:
            note = r["guardrails"][0] if r["guardrails"] else ""
            print(f"{r['name'][:28]:28} {r['best']['contact'][:18]:18} {r['best']['ask']:15} {r['best']['readiness']:>5}  {note[:52]}")
        else:
            why = r["excluded_because"] or [next((p["not_eligible_because"][0] for p in r["contacts"] if p["not_eligible_because"]),
                                                 "No contact clears the bar")]
            label = "Not now" if r["excluded_because"] else "Nurture"
            print(f"{r['name'][:28]:28} {'':18} {label:15} {'':>5}  {why[0][:52]}")
    print("\nAsks: Review < Reference call < Case study, each with a higher bar. Excluded: at risk or Red, open P1,")
    print("renewal at risk or in negotiation, not live, opted out, or asked in the last 90 days.\n")


def print_today(day: str | None = None) -> None:
    book = load_book()
    plan = daily_plan(book, day)
    d = datetime.fromisoformat(plan["date"])
    print(f"\nYour day: {plan['weekday']}, {d:%b} {d.day} {d.year}  ({book.meta['vendor']}, synthetic data)")
    print(plan["headline"])
    print(f"ARR behind today's list: ${plan['arr_touched_today']:,}\n")
    for when in ("Today", "This week", "Coming up"):
        tasks = [t for t in plan["tasks"] if t["when"] == when]
        if not tasks:
            continue
        print(f"{when.upper()} ({len(tasks)})")
        print("-" * 120)
        for t in tasks:
            print(f"[ ] {t['id']}  {t['category'][:12]:12} {t['account'][:26]:26} {t['action'][:76]}")
            if when == "Today":  # the detail is worth reading for today's items
                print(f"{'':45}{t['why'][:75]}  [{', '.join(t['evidence'])}]")
                if t["ask"]:
                    print(f"{'':45}Ask Copilot: \"{t['ask']}\"")
        print()
    if plan["date"] != plan["data_as_of"]:
        print(f"Planned for {plan['date']}; health and risk scores are as of the data ({plan['data_as_of']}).\n")


def _trace(name: str, tool_input: dict) -> None:
    args = ", ".join(f"{k}={v!r}" for k, v in tool_input.items())
    print(f"  → {name}({args})", file=sys.stderr)


def _save(question: str, answer: str, label: str) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:60]
    path = OUTPUT_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{slug}.md"
    path.write_text(f"> **Ask:** {question}\n>\n> _Model: {label}_\n\n{answer}\n")
    return path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="csm-copilot", description="AI account intelligence for Customer Success (Claude, Gemini or OpenAI).")
    p.add_argument("question", nargs="*", help="What you want help with. Omit for an interactive session.")
    p.add_argument("--health", action="store_true", help="Print the rules-based portfolio health table (no API call).")
    p.add_argument("--launch", action="store_true", help="Print Launch Health for accounts in onboarding or implementation (no API call).")
    p.add_argument("--expansion", action="store_true", help="Print the expansion pipeline and contraction risks (no API call).")
    p.add_argument("--advocates", action="store_true", help="Print who can be asked for a review, reference or case study (no API call).")
    p.add_argument("--today", action="store_true", help="Print today's to-do list: meetings, follow-ups, tickets, launches, renewals (no API call).")
    p.add_argument("--date", metavar="YYYY-MM-DD", help="With --today: plan this day instead of the data's as-of date.")
    p.add_argument("--provider", choices=["claude", "gemini", "openai"], help="Model provider (default: CSM_COPILOT_PROVIDER, else the first API key found (Claude, Gemini, OpenAI)).")
    p.add_argument("--no-save", action="store_true", help="Don't write answers to outputs/.")
    args = p.parse_args(argv)

    from .settings import apply_saved_keys

    apply_saved_keys()  # keys saved from the web app's Settings work here too

    if args.health:
        print_health_table()
        return 0
    if args.launch:
        print_launch_table()
        return 0
    if args.expansion:
        print_expansion_table()
        return 0
    if args.advocates:
        print_advocates_table()
        return 0
    if args.today:
        print_today(args.date)
        return 0

    from .agent import make_copilot  # imported late so --health works without an SDK configured

    copilot = make_copilot(args.provider, on_tool_call=_trace)
    print(f"[{copilot.provider}: {copilot.model}]", file=sys.stderr)

    def handle(q: str) -> None:
        print("\nThinking and pulling account data...", file=sys.stderr)
        result = copilot.ask(q)
        print(f"  ({len(result.tool_calls)} tool calls, {result.input_tokens:,} in / {result.output_tokens:,} out tokens)\n", file=sys.stderr)
        print(result.text)
        if not args.no_save:
            label = f"{copilot.provider} / {copilot.model}"
            print(f"\n[saved to {_save(q, result.text, label)}]", file=sys.stderr)

    if args.question:
        handle(" ".join(args.question))
        return 0

    print("CSM Copilot (synthetic data). Ask about an account or your portfolio. Ctrl-D to quit.")
    print("Try: Prep me for tomorrow's QBR with Riverbend Health")
    print("     Which accounts are at risk this quarter and why?")
    print("     Which launches are at risk? / Prep me for the Sable Creek kickoff")
    print("     What should I do today? / Plan my week")
    print("     Draft an AE business case for Meridian Biotech / Who can I ask for a reference this quarter?\n")
    while True:
        try:
            q = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if q:
            handle(q)
            print()


if __name__ == "__main__":
    raise SystemExit(main())
