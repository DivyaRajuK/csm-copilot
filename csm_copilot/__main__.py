"""Command-line entry point.

  python -m csm_copilot "Prep me for tomorrow's QBR with Riverbend Health"
  python -m csm_copilot                      # interactive chat
  python -m csm_copilot --health             # portfolio health table, no API key needed
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from .data import load_book
from .health import score_portfolio

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def print_health_table() -> None:
    book = load_book()
    print(f"\nPortfolio health as of {book.meta['as_of']}  ({book.meta['vendor']}, synthetic data)\n")
    print(f"{'Account':28} {'ARR':>10} {'Renewal':>11} {'Score':>5}  {'Tier':6} {'Risk':4}  Weakest areas")
    print("-" * 120)
    for s in score_portfolio(book):
        ratios = {k: int(v.split("/")[0]) / int(v.split("/")[1]) for k, v in s["components"].items()}
        top = ", ".join(f"{k} {s['components'][k]}" for k in sorted(ratios, key=ratios.get)[:2] if ratios[k] < 0.7)
        print(f"{s['name'][:28]:28} {s['arr']:>10,} {s['renewal']:>11} {s['score']:>5}  {s['tier']:6} {'YES' if s['at_risk'] else '':4}  {top[:52]}")
    print()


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
    p.add_argument("--provider", choices=["claude", "gemini", "openai"], help="Model provider (default: CSM_COPILOT_PROVIDER, else the first API key found (Claude, Gemini, OpenAI)).")
    p.add_argument("--no-save", action="store_true", help="Don't write answers to outputs/.")
    args = p.parse_args(argv)

    if args.health:
        print_health_table()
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
    print("     Which accounts are at risk this quarter and why?\n")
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
