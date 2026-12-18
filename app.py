"""CSM Copilot web app.

    streamlit run app.py

Five views over the same synthetic book of business:
  * Ask Copilot  - chat with the agent (Claude, Gemini or ChatGPT/OpenAI); see which tools it called
  * Today        - the CSM's to-do list for the day: meetings, follow-ups, tickets, launches, renewals
  * Portfolio    - ARR, risk, renewals and the rules-based health table, with lifecycle stage
  * Growth       - expansion pipeline (signals, gate, sizing) and the advocate bench (who to ask for what)
  * Account      - one account in depth, with a one-click QBR prep (or, before go-live, its launch plan)
The Today, Portfolio, Growth and Account views need no API key.
"""

from __future__ import annotations

import os
import traceback
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from csm_copilot.agent import make_copilot
from csm_copilot.data import load_book
from csm_copilot.growth import advocacy_bench, advocacy_profile, expansion_pipeline, score_expansion
from csm_copilot.health import PRE_LIVE_STAGES, score_account, score_portfolio
from csm_copilot.today import WHEN, daily_plan, plan_markdown
from csm_copilot.settings import apply_saved_keys, load_keys, mask, remove_key, save_key

st.set_page_config(page_title="CSM Copilot", page_icon=":material/support_agent:", layout="wide")

book = load_book()
AS_OF = book.as_of
# Hosted mode (the public site): each visitor brings their own API key. It lives only in that
# visitor's session and goes straight to the API client: never written to disk, never put in
# os.environ (which every session shares), and server-side keys are ignored.
HOSTED = os.environ.get("CSM_COPILOT_HOSTED", "").strip().lower() in ("1", "true", "yes")
if not HOSTED:
    apply_saved_keys()  # keys saved in Settings load on every start
REQUEST_TIMEOUT_S = 180  # a stuck API call fails with a clear message instead of spinning forever

# Status palette (reserved for health tiers; always shown with a text label too)
TIER_COLORS = {"Green": "#0aac23", "Yellow": "#fbb315", "Red": "#dc3c3d"}
TIER_ICON = {"Green": "🟢", "Yellow": "🟡", "Red": "🔴"}
GATE_ICON = {"Ready": "🟢", "Nurture": "🟡", "No signal": "⚪", "Not now": "🔴", "Not live": "⚪"}
SERIES_BLUE = "#257de0"
MUTED = "#9c9c9c"
FEATURE_LABELS = {"dashboards": "Dashboards", "workflow_automation": "Workflow automation",
                  "integrations": "Integrations", "ai_insights": "AI insights", "mobile": "Mobile"}

ENGINES = {
    "Claude": dict(provider="claude", env=("ANTHROPIC_API_KEY",), key_help="console.anthropic.com"),
    "Gemini": dict(provider="gemini", env=("GEMINI_API_KEY", "GOOGLE_API_KEY"), key_help="aistudio.google.com/apikey"),
    "ChatGPT": dict(provider="openai", env=("OPENAI_API_KEY",), key_help="platform.openai.com/api-keys", label="OpenAI"),
}

SUGGESTED = [
    "What should I do today?",
    "Prep me for tomorrow's QBR with Riverbend Health",
    "Which accounts are at risk this quarter and why?",
    "Halcyon Logistics just lost their champion. Build me a save plan for the renewal.",
    "Who renews in the next 90 days, and what should I do this week for each?",
    "Draft an exec update email to Owen Pratt at Juniper Ridge about the sync fixes.",
    "Which launches are at risk, and what should I do this week?",
    "Prep me for the Sable Creek Dental kickoff on Dec 15.",
    "Draft an AE business case for Meridian Biotech",
    "Who can I ask for a reference this quarter?",
]


def money(x: float) -> str:
    return f"${x / 1000:,.0f}K" if x < 1_000_000 else f"${x / 1_000_000:,.2f}M"


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("CSM Copilot")
    st.caption(f"Account intelligence for Customer Success · data as of **{AS_OF:%b %d, %Y}**")

    engine = st.segmented_control("AI engine", list(ENGINES), default="Claude", key="engine") or "Claude"
    cfg = ENGINES[engine]
    key_name = cfg.get("label", engine)
    if HOSTED:
        saved = {}
        session_keys = st.session_state.setdefault("session_keys", {})
        env_key = session_keys.get(cfg["provider"])
        has_env_key = bool(env_key)
    else:
        saved = load_keys()
        env_key = next((os.environ[k] for k in cfg["env"] if os.environ.get(k)), None)
        claude_login = engine == "Claude" and os.path.exists(os.path.expanduser("~/.config/anthropic"))
        has_env_key = bool(env_key or claude_login)

    if HOSTED and env_key:
        st.success(f"Using your {key_name} key ({mask(env_key)}) for this session only", icon=":material/check_circle:")
        if st.button("Forget key", icon=":material/key_off:", width="stretch", key="forget_key"):
            session_keys.pop(cfg["provider"], None)
            st.session_state.pop("copilots", None)
            st.rerun()
    elif HOSTED:
        with st.form(f"key_form_{engine}", clear_on_submit=True, border=False):
            new_key = st.text_input(
                f"Your {key_name} API key", type="password",
                help=(f"Used only to send your questions to {key_name}. Held in memory for this browser session, "
                      f"never saved to disk or shared with other visitors; closing the tab forgets it. "
                      f"Get one at {cfg['key_help']}."),
            )
            if st.form_submit_button("Use key", icon=":material/key:", type="primary", width="stretch"):
                if new_key.strip():
                    session_keys[cfg["provider"]] = new_key.strip()
                    st.session_state.pop("copilots", None)
                    st.rerun()
                else:
                    st.error("Paste a key first.")
        st.caption("Chat runs on your own API key. The Today, Portfolio, Growth and Account tabs need none.")
    elif env_key and saved.get(cfg["provider"]) == env_key:
        st.success(f"{key_name} key saved on this computer ({mask(env_key)})", icon=":material/check_circle:")
    elif has_env_key:
        st.success(f"{key_name} key found in your environment", icon=":material/check_circle:")
    else:
        with st.form(f"key_form_{engine}", clear_on_submit=True, border=False):
            new_key = st.text_input(
                f"{key_name} API key", type="password",
                help=f"Saved only on this computer, outside the project folder, and never committed. Get one at {cfg['key_help']}.",
            )
            if st.form_submit_button("Save key", icon=":material/save:", type="primary", width="stretch"):
                if new_key.strip():
                    save_key(cfg["provider"], new_key)
                    st.session_state.pop("copilots", None)
                    st.toast(f"{key_name} key saved", icon=":material/check_circle:")
                    st.rerun()
                else:
                    st.error("Paste a key first.")

    depth_label = st.segmented_control(
        "Answer depth", ["Fast", "Thorough"], default="Fast", key="depth",
        help="Fast: quicker answers with less reasoning per step. Thorough: the model thinks harder; slower.",
    ) or "Fast"

    if not HOSTED:
        with st.expander("Settings", icon=":material/settings:"):
            st.caption("Saved API keys live in ~/.config/csm-copilot/keys.json on this computer (only you can read it).")
            if not saved:
                st.caption("No keys saved yet.")
            for eng, ecfg in ENGINES.items():
                k = saved.get(ecfg["provider"])
                if not k:
                    continue
                c1, c2 = st.columns([3, 2], vertical_alignment="center")
                c1.markdown(f"**{ecfg.get('label', eng)}** {mask(k)}")
                if c2.button("Remove", key=f"rm_{eng}", width="stretch"):
                    remove_key(ecfg["provider"])
                    st.session_state.pop("copilots", None)
                    st.rerun()

    if st.button("New conversation", icon=":material/refresh:", width="stretch"):
        st.session_state.pop("chat", None)
        st.session_state.pop("copilots", None)
        st.rerun()

    st.divider()
    st.caption(
        "All companies, people and numbers are **synthetic**. "
        "Orbitly is a fictional SaaS vendor. "
        "[Source on GitHub](https://github.com/DivyaRajuK/csm-copilot)"
    )


# --------------------------------------------------------------------------- agent helpers
def get_copilot():
    """One agent per engine, kept for the session so follow-up questions have context."""
    copilots = st.session_state.setdefault("copilots", {})
    depth = depth_label.lower()
    sig = (cfg["provider"], env_key, depth)
    if sig not in copilots:
        # Pass the key explicitly so a hosted session never falls back to anything in the server environment.
        key_kw = {"api_key": env_key} if env_key else {}
        if cfg["provider"] == "claude":
            import anthropic

            client = anthropic.Anthropic(timeout=REQUEST_TIMEOUT_S, max_retries=2, **key_kw)
        elif cfg["provider"] == "gemini":
            from google import genai
            from google.genai import types

            client = genai.Client(http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_S * 1000), **key_kw)
        else:
            from openai import OpenAI

            client = OpenAI(timeout=REQUEST_TIMEOUT_S, max_retries=2, **key_kw)
        copilots[sig] = make_copilot(cfg["provider"], depth=depth, client=client, book=book)
    return copilots[sig]


def ready() -> bool:
    return has_env_key


def explain_error(e: Exception) -> str:
    """Turn an API exception into something a CSM can act on, keeping the raw message for debugging."""
    raw = f"{type(e).__name__}: {e}"
    text = raw.lower()
    code = getattr(e, "status_code", None) or getattr(e, "code", None) or getattr(e, "status", None)
    if code in (401, 403) or "api key not valid" in text or "invalid api key" in text or "authentication" in text or "permission" in text:
        fix = "Click Forget key and paste a new one." if HOSTED else "Remove it under Settings and save a new one."
        hint = f"The {key_name} API key was rejected. {fix}"
    elif code == 429 or "resource_exhausted" in text or "rate limit" in text or "quota" in text:
        hint = (f"{key_name} rate limit or quota reached. Free-tier keys allow only a few requests per minute; "
                "wait a minute and try again, or switch engines.")
    elif code == 404 or "not found" in text:
        hint = f"The {key_name} model wasn't found for this key. Check the model name or your account's access."
    elif "timeout" in text or "timed out" in text or "deadline" in text:
        hint = f"{key_name} didn't answer within {REQUEST_TIMEOUT_S} seconds. Try again, or pick Fast answer depth."
    elif code in (500, 502, 503) or "unavailable" in text or "overloaded" in text:
        hint = f"{key_name} is temporarily overloaded. Try again in a moment, or switch engines."
    else:
        hint = "The request failed. The details below say why."
    return f"**{hint}**\n\n`{raw[:600]}`"


def run_ask(question: str) -> None:
    """Ask the agent, streaming its tool calls into a status box, and record the turn."""
    chat = st.session_state.setdefault("chat", [])
    chat.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant", avatar=":material/support_agent:"):
        copilot = get_copilot()
        calls: list[str] = []
        with st.status(f"Pulling account data with {engine}...", expanded=True) as status:
            def on_tool(name: str, args: dict) -> None:
                label = f"`{name}`" + (f" · {', '.join(str(v) for v in args.values())}" if args else "")
                calls.append(label)
                status.write(label)

            copilot.on_tool_call = on_tool
            try:
                result = copilot.ask(question)
            except Exception as e:  # surface API/auth errors in the UI instead of a stack trace
                traceback.print_exc()  # full details in the terminal running streamlit
                status.update(label=f"{engine} request failed", state="error", expanded=False)
                error = explain_error(e)
                failed = True
            else:
                failed = False
        if failed:
            st.error(error, icon=":material/error:")
            chat.append({"role": "error", "content": error, "engine": engine})
            st.session_state.pop("copilots", None)  # start the agent fresh; a half-finished turn can't be resumed
            return
        status.update(
            label=f"Used {len(calls)} data tools · {result.input_tokens:,} in / {result.output_tokens:,} out tokens",
            state="complete", expanded=False,
        )
        st.markdown(result.text)
    chat.append({"role": "assistant", "content": result.text, "tools": calls, "engine": f"{engine} · {copilot.model}"})
    st.rerun()


def render_chat() -> None:
    for i, msg in enumerate(st.session_state.get("chat", [])):
        if msg["role"] == "user":
            with st.chat_message("user"):
                st.markdown(msg["content"])
            continue
        if msg["role"] == "error":
            with st.chat_message("assistant", avatar=":material/support_agent:"):
                st.error(msg["content"], icon=":material/error:")
            continue
        with st.chat_message("assistant", avatar=":material/support_agent:"):
            with st.expander(f"{msg['engine']} · used {len(msg['tools'])} data tools"):
                for t in msg["tools"]:
                    st.markdown(f"- {t}")
            st.markdown(msg["content"])
            st.download_button(
                "Download as Markdown", msg["content"], file_name=f"csm-copilot-{i}.md",
                icon=":material/download:", key=f"dl_{i}",
            )


# --------------------------------------------------------------------------- KPI details
def _kpi_rows(rows: list[dict], total_arr: int, extra) -> pd.DataFrame:
    accounts = {a["account_id"]: a for a in book.accounts}
    out = []
    for s in rows:
        a = accounts[s["account_id"]]
        out.append({
            "Account": s["name"], "Stage": s["stage"], "Segment": a["segment"], "ARR": s["arr"],
            "Share of book": s["arr"] / total_arr * 100, "Health": s["score"], "Tier": f"{TIER_ICON[s['tier']]} {s['tier']}",
            "Renewal": date.fromisoformat(s["renewal"]), "Days to renewal": s["days_to_renewal"], **extra(s),
        })
    return pd.DataFrame(out)


KPI_COLUMNS = {
    "ARR": st.column_config.NumberColumn(format="dollar"),
    "Share of book": st.column_config.NumberColumn(format="%.1f%%"),
    "Health": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
    "Renewal": st.column_config.DateColumn(format="MMM D, YYYY"),
    "Why": st.column_config.TextColumn(width="large"),
    "Flags": st.column_config.TextColumn(width="large"),
}


GROWTH_COLUMNS = {
    "ARR": st.column_config.NumberColumn(format="dollar"),
    "New ARR (est.)": st.column_config.NumberColumn(format="dollar"),
    "In CRM": st.column_config.NumberColumn(format="dollar"),
    "Health": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
    "Readiness": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
    "Signals": st.column_config.TextColumn(width="large"),
    "Next step": st.column_config.TextColumn(width="large"),
    "Guardrail": st.column_config.TextColumn(width="large"),
}


def expansion_frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{
        "Account": r["name"], "Gate": f"{GATE_ICON[r['gate']]} {r['gate']}", "Readiness": r["score"] or 0,
        "Health": r["health"], "ARR": r["arr"], "New ARR (est.)": r["est_new_arr"], "In CRM": r["crm_arr"],
        "Signals": "; ".join(f"{s['type']}: {s['motion']}" + (f" ({s['in_crm']})" if s["in_crm"] else "") for s in r["signals"]),
        "Next step": r["gate_reason"],
    } for r in rows])


@st.dialog("Details", width="large")
def show_kpi_details(kind: str, scored: list[dict], renewing: list[dict]) -> None:
    total_arr = sum(a["arr"] for a in book.accounts)
    risky = [s for s in scored if s["at_risk"]]
    if kind == "book":
        st.subheader(f"Book ARR · {money(total_arr)} across {len(scored)} accounts")
        rows = sorted(scored, key=lambda s: -s["arr"])
        by = pd.DataFrame([{"Segment": book.resolve_account(s["account_id"])["segment"], "Tier": s["tier"], "ARR": s["arr"]} for s in rows])
        c1, c2 = st.columns(2)
        c1.caption("ARR by segment")
        c1.dataframe(by.groupby("Segment", as_index=False)["ARR"].sum().sort_values("ARR", ascending=False),
                     hide_index=True, width="stretch", column_config=KPI_COLUMNS)
        c2.caption("ARR by health tier")
        c2.dataframe(by.groupby("Tier", as_index=False)["ARR"].sum().sort_values("ARR", ascending=False),
                     hide_index=True, width="stretch", column_config=KPI_COLUMNS)
        df = _kpi_rows(rows, total_arr, lambda s: {})
    elif kind == "arr_risk":
        arr = sum(s["arr"] for s in risky)
        st.subheader(f"ARR at risk · {money(arr)} ({arr / total_arr:.0%} of book)")
        st.caption("Largest exposure first. At risk = Red, Yellow renewing within 120 days, or a downgrade or "
                   "competitive signal (Launch Health rules for accounts not live yet).")
        df = _kpi_rows(sorted(risky, key=lambda s: -s["arr"]), total_arr,
                       lambda s: {"Why": s["negative_drivers"][0] if s["negative_drivers"] else ""})
    elif kind == "acct_risk":
        st.subheader(f"Accounts at risk · {len(risky)} of {len(scored)}")
        st.caption("Lowest health first. Open an account to see everything behind its score.")
        for s in sorted(risky, key=lambda s: s["score"]):
            with st.expander(f"{TIER_ICON[s['tier']]} **{s['name']}** · {s['score']}/100 · {money(s['arr'])} · "
                             f"renews {date.fromisoformat(s['renewal']):%b %d, %Y} ({s['days_to_renewal']} days)"):
                for f in s["commercial_flags"]:
                    st.markdown(f":red[:material/flag:] {f}")
                for d in s["negative_drivers"]:
                    st.markdown(f":orange[:material/error:] {d}")
                for d in s["positive_drivers"]:
                    st.markdown(f":green[:material/check_circle:] {d}")
        return
    elif kind == "expansion":
        pipe = [r for r in expansion_pipeline(book) if r["gate"] in {"Ready", "Nurture"}]
        new = sum(r["est_new_arr"] for r in pipe)
        crm = sum(r["crm_arr"] for r in pipe)
        st.subheader(f"Expansion pipeline · {money(new)} new, {money(crm)} in CRM")
        st.caption("Ready and Nurture accounts. New = signals no CRM opportunity covers yet; estimates from a fictional "
                   "price book. Nurture accounts need a fix before anyone sells.")
        df = expansion_frame(pipe)
        st.dataframe(df, hide_index=True, width="stretch", column_config=GROWTH_COLUMNS)
        return
    else:
        arr = sum(s["arr"] for s in renewing)
        st.subheader(f"Renewing in the next 90 days · {money(arr)} across {len(renewing)} accounts")
        opps = {o["account_id"]: o["stage"] for o in book.opportunities if o["type"] == "Renewal"}
        df = _kpi_rows(sorted(renewing, key=lambda s: s["days_to_renewal"]), total_arr,
                       lambda s: {"CRM stage": opps.get(s["account_id"], "No renewal opp"),
                                  "Flags": "; ".join(f for f in s["commercial_flags"] if not f.startswith("Renewal in"))})
    st.dataframe(df, hide_index=True, width="stretch", column_config=KPI_COLUMNS)


# --------------------------------------------------------------------------- tabs
tab_ask, tab_today, tab_portfolio, tab_growth, tab_account = st.tabs([
    ":material/chat: Ask Copilot", ":material/checklist: Today", ":material/monitoring: Portfolio", ":material/trending_up: Growth",
    ":material/apartment: Account",
])

# ---- Ask Copilot -----------------------------------------------------------
with tab_ask:
    if not st.session_state.get("chat"):
        st.subheader("What do you need for your book today?")
        st.caption(
            "CSM Copilot pulls usage, support, NPS, stakeholder and CRM data, reasons over it, and drafts "
            "client-ready output. Every claim is cited back to the data."
        )
        picked = st.pills("Try one", SUGGESTED, key="suggested", label_visibility="collapsed")
        if picked:
            st.session_state["pending"] = picked
    render_chat()
    if not ready():
        st.info(f"Add a {key_name} API key in the sidebar to chat. The Today, Portfolio, Growth and Account tabs work without one.", icon=":material/key:")

question = st.chat_input("Ask about an account or your portfolio...", disabled=not ready())
pending = question or st.session_state.pop("pending", None)
if pending and ready():
    st.session_state.pop("suggested", None)
    with tab_ask:
        run_ask(pending)

# ---- Portfolio -------------------------------------------------------------
with tab_portfolio:
    scored = score_portfolio(book)
    accounts = {a["account_id"]: a for a in book.accounts}
    total = sum(a["arr"] for a in book.accounts)
    risky = [s for s in scored if s["at_risk"]]
    at_risk_arr = sum(s["arr"] for s in risky)
    renewing = [s for s in scored if 0 <= s["days_to_renewal"] <= 90]

    cards = [
        ("book", "Book ARR", money(total), f"{len(book.accounts)} accounts", f"See all {len(book.accounts)} accounts"),
        ("arr_risk", "ARR at risk", money(at_risk_arr), f"{at_risk_arr / total:.0%} of book", "See where it sits"),
        ("acct_risk", "Accounts at risk", len(risky), f"of {len(book.accounts)}", f"See why {len(risky)} are at risk"),
        ("renewing", "Renewing in 90 days", money(sum(s["arr"] for s in renewing)), f"{len(renewing)} accounts", "See the renewals"),
    ]
    pipe = [r for r in expansion_pipeline(book) if r["gate"] in {"Ready", "Nurture"}]
    cards.append(("expansion", "Expansion pipeline", money(sum(r["est_new_arr"] for r in pipe)),
                  f"new · {money(sum(r['crm_arr'] for r in pipe))} in CRM", "See the signals"))
    for col, (kind, label, value, delta, cta) in zip(st.columns(len(cards)), cards):
        with col.container(border=True):
            st.metric(label, value, delta, delta_color="off", delta_arrow="off")
            if st.button(cta, key=f"kpi_{kind}", type="tertiary", icon=":material/open_in_full:"):
                show_kpi_details(kind, scored, renewing)

    st.subheader("Account health")
    st.caption("Rules-based score out of 100: adoption 25, usage trend 20, breadth 10, support 15, sentiment 15, relationship 15. "
               "Accounts not live yet (onboarding, implementation) get Launch Health instead: schedule 25, milestones 20, "
               "blockers 20, engagement 20, scope alignment 15. Green ≥ 75, Yellow 55–74, Red < 55.")
    rows = []
    for s in scored:
        a = accounts[s["account_id"]]
        rows.append({
            "Account": s["name"], "Stage": s["stage"], "Segment": a["segment"], "ARR": s["arr"],
            "Health": s["score"], "Tier": f"{TIER_ICON[s['tier']]} {s['tier']}",
            "At risk": "Yes" if s["at_risk"] else "",
            "Renewal": date.fromisoformat(s["renewal"]), "Days to renewal": s["days_to_renewal"],
            "Top concern": s["negative_drivers"][0] if s["negative_drivers"] else "",
        })
    df = pd.DataFrame(rows)
    st.dataframe(
        df, hide_index=True, width="stretch",
        column_config={
            "ARR": st.column_config.NumberColumn(format="dollar"),
            "Health": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
            "Renewal": st.column_config.DateColumn(format="MMM D, YYYY"),
            "Top concern": st.column_config.TextColumn(width="large"),
        },
    )

    st.subheader("Where the ARR sits")
    st.caption("ARR by account, colored by health tier. Hover a bar for details.")
    chart_df = df.assign(TierName=[s["tier"] for s in scored]).sort_values("ARR", ascending=False)
    bars = (
        alt.Chart(chart_df)
        .mark_bar(cornerRadiusEnd=4, height=18)
        .encode(
            y=alt.Y("Account:N", sort=list(chart_df["Account"]), title=None,
                    axis=alt.Axis(labelLimit=220)),
            x=alt.X("ARR:Q", title="ARR", axis=alt.Axis(format="$,.0f", grid=True, gridOpacity=0.3)),
            color=alt.Color("TierName:N", title="Health tier",
                            scale=alt.Scale(domain=list(TIER_COLORS), range=list(TIER_COLORS.values())),
                            legend=alt.Legend(orient="top")),
            tooltip=[alt.Tooltip("Account:N"), alt.Tooltip("ARR:Q", format="$,.0f"), alt.Tooltip("Tier:N"),
                     alt.Tooltip("Health:Q"), alt.Tooltip("Days to renewal:Q")],
        )
        .properties(height=36 * len(chart_df))
    )
    labels = bars.mark_text(align="left", dx=6).encode(
        text=alt.Text("ARR:Q", format="$,.0f"), color=alt.value("#666666"))
    st.altair_chart(bars + labels, width="stretch")

# ---- Growth ----------------------------------------------------------------
with tab_growth:
    st.caption("Fix before you sell, and never ask an unhappy customer for a favor. Signals, gates and guardrails are "
               "rules computed from the data; Copilot writes the business case and the asks.")
    g_exp, g_adv = st.tabs(["Expansion pipeline", "Advocate bench"])
    with g_exp:
        pipe_all = [r for r in expansion_pipeline(book) if r["gate"] != "Not live"]
        e1, e2, e3 = st.columns(3)
        e1.metric("Ready now (new ARR, est.)", money(sum(r["est_new_arr"] for r in pipe_all if r["gate"] == "Ready")),
                  f"{sum(r['gate'] == 'Ready' for r in pipe_all)} accounts", delta_color="off", delta_arrow="off", border=True)
        e2.metric("After a fix (new ARR, est.)", money(sum(r["est_new_arr"] for r in pipe_all if r["gate"] == "Nurture")),
                  f"{sum(r['gate'] == 'Nurture' for r in pipe_all)} accounts", delta_color="off", delta_arrow="off", border=True)
        e3.metric("Already in CRM", money(sum(r["crm_arr"] for r in pipe_all)), "open expansion opportunities",
                  delta_color="off", delta_arrow="off", border=True)
        gates = st.pills("Gate", ["Ready", "Nurture", "Not now"], selection_mode="multi", default=["Ready", "Nurture"], key="gate_filter")
        shown = [r for r in pipe_all if not gates or r["gate"] in gates]
        st.dataframe(expansion_frame(shown), hide_index=True, width="stretch", column_config=GROWTH_COLUMNS)
        st.caption("Expansion Readiness = signals 40 + relationship 25 + timing 20 − friction up to 15. "
                   "Gate: Not now if at risk, Red or the renewal is at risk; Nurture if something must be fixed first; "
                   "Ready otherwise. Sizes use a fictional price book.")
        shrink = [(r["name"], c) for r in pipe_all for c in r["contraction"]]
        if shrink:
            st.markdown("**Contraction risks**")
            for name, c in shrink:
                st.markdown(f":orange[:material/trending_down:] **{name}** · {c['type']}: {c['detail']}")
    with g_adv:
        bench = advocacy_bench(book)
        rows = []
        for r in bench:
            best = r["best"]
            reason = r["excluded_because"] or [next((p["not_eligible_because"][0] for p in r["contacts"] if p["not_eligible_because"]), "")]
            rows.append({
                "Account": r["name"], "Health": r["health"],
                "Best ask": best["ask"] if best else ("Not now" if r["excluded_because"] else "Nurture"),
                "Contact": best["contact"] if best else "", "Readiness": best["readiness"] if best else 0,
                "Logo rights": r["logo_rights"],
                "Guardrail": "; ".join(r["guardrails"]) if best else reason[0],
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config=GROWTH_COLUMNS)
        st.caption("Review < Reference call < Case study, each with a higher bar. Never put forward: at risk or Red, open P1, "
                   "renewal at risk or in negotiation, not live, opted out, or asked in the last 90 days.")

# ---- Account ---------------------------------------------------------------
with tab_account:
    names = [a["name"] for a in sorted(book.accounts, key=lambda a: a["name"])]
    name = st.selectbox("Account", names, index=names.index("Riverbend Health"))
    acct = book.resolve_account(name)
    aid = acct["account_id"]
    s = score_account(book, aid)
    nps = book.for_account(book.nps, aid)
    pre_live = s["stage"] in PRE_LIVE_STAGES

    head_l, head_r = st.columns([3, 1], vertical_alignment="bottom")
    head_l.markdown(f"### {acct['name']}")
    head_l.caption(f"{acct['industry']} · {acct['segment']} · {acct['plan']} plan · customer since {acct['start']} · stage: {s['stage']}")
    label, ask = ("Review this launch with Copilot", f"Review the {acct['name']} launch: risks, blockers and what I should do this week") \
        if pre_live else ("Prep my QBR with Copilot", f"Prep me for my next QBR with {acct['name']}")
    if head_r.button(label, icon=":material/auto_awesome:", type="primary",
                     width="stretch", disabled=not ready()):
        st.session_state["pending"] = ask
        st.toast("Working on it in the Ask Copilot tab", icon=":material/auto_awesome:")
        st.rerun()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ARR", money(acct["arr"]), f"{acct['seats']} seats", delta_color="off", delta_arrow="off", border=True)
    m2.metric("Renewal", f"{date.fromisoformat(acct['renewal']):%b %d, %Y}", f"in {s['days_to_renewal']} days", delta_color="off", delta_arrow="off", border=True)
    m3.metric("Launch health" if pre_live else "Health", f"{s['score']} / 100", f"{TIER_ICON[s['tier']]} {s['tier']}" + (" · at risk" if s["at_risk"] else ""), delta_color="off", delta_arrow="off", border=True)
    avg_nps = sum(r["score"] for r in nps) / len(nps) if nps else None
    m4.metric("Avg NPS score", f"{avg_nps:.1f}" if avg_nps is not None else "n/a", f"{len(nps)} responses", delta_color="off", delta_arrow="off", border=True)

    meetings = [m for m in book.meta.get("upcoming_meetings", []) if m["account_id"] == aid]
    for m in meetings:
        st.info(f"**Upcoming:** {m['type']} on {date.fromisoformat(m['date']):%a %b %d}", icon=":material/event:")
    for f in s["commercial_flags"]:
        st.warning(f, icon=":material/flag:")

    left, right = st.columns(2)
    with left:
        st.markdown("**What's working**")
        for d in s["positive_drivers"]:
            st.markdown(f":green[:material/check_circle:] {d}")
        for e in s["expansion_signals"]:
            st.markdown(f":blue[:material/trending_up:] Expansion: {e}")
    with right:
        st.markdown("**What to watch**")
        for d in s["negative_drivers"]:
            st.markdown(f":orange[:material/error:] {d}")

    st.markdown("**Health score breakdown**")
    comp = pd.DataFrame([
        {"Component": k.title(), "Points": int(v.split("/")[0]), "Max": int(v.split("/")[1])}
        for k, v in s["components"].items()
    ])
    st.dataframe(comp.assign(Score=comp.Points / comp.Max * 100)[["Component", "Score", "Points", "Max"]],
                 hide_index=True, width="stretch",
                 column_config={"Score": st.column_config.ProgressColumn("Share of max", min_value=0, max_value=100, format="%.0f%%")})

    if not pre_live:
        exp = score_expansion(book, aid)
        adv = advocacy_profile(book, aid)
        st.markdown("**Growth and advocacy**")
        g_l, g_r = st.columns(2)
        with g_l:
            st.markdown(f"Expansion: {GATE_ICON[exp['gate']]} **{exp['gate']}** · readiness {exp['score']}/100  \n"
                        f"{exp['gate_reason']}")
            for sg in exp["signals"]:
                crm = f" · in CRM {sg['in_crm']}" if sg["in_crm"] else ""
                st.markdown(f":blue[:material/trending_up:] **{sg['type']}:** {sg['detail']}  \n"
                            f"{sg['motion']} · ~{money(sg['est_arr'])}{crm}")
            for c in exp["contraction"]:
                st.markdown(f":orange[:material/trending_down:] **{c['type']}:** {c['detail']}")
        with g_r:
            if adv["best"]:
                st.markdown(f"Advocacy: **{adv['best']['ask']}** with {adv['best']['contact']} · readiness {adv['best']['readiness']}/100")
            elif adv["excluded_because"]:
                st.markdown("Advocacy: **Not now** · " + "; ".join(adv["excluded_because"]))
            else:
                st.markdown("Advocacy: **Nurture** · no contact clears the bar yet")
            for g in adv["guardrails"]:
                st.markdown(f":orange[:material/shield:] {g}")
        if st.button("Draft the AE business case with Copilot", icon=":material/auto_awesome:", disabled=not ready() or not exp["signals"]):
            st.session_state["pending"] = f"Draft an AE business case for {acct['name']}"
            st.toast("Working on it in the Ask Copilot tab", icon=":material/auto_awesome:")
            st.rerun()

    if pre_live:
        lc = s["launch"]
        st.markdown("**Launch plan**")
        st.caption(f"Go-live agreed at kickoff: {lc.get('baseline_go_live')} · forecast: {lc.get('forecast_go_live')} "
                   f"({lc.get('go_live_slip_days', 0)} days of slip)")
        ms = book.for_account(book.milestones, aid)
        if ms:
            ms_df = pd.DataFrame(sorted(ms, key=lambda m: m["due"]))[
                ["milestone_id", "phase", "name", "owner_side", "owner_contact", "baseline_due", "due", "status", "blocker"]]
            ms_df.columns = ["Milestone", "Phase", "Name", "Owner side", "Owner", "Due (baseline)", "Due (now)", "Status", "Blocker"]
            st.dataframe(ms_df, hide_index=True, width="stretch")

    usage = pd.DataFrame(sorted(book.for_account(book.usage, aid), key=lambda r: r["month"]))
    if not usage.empty:
        st.markdown("**Usage over the last 12 months**")
        usage["Month"] = pd.to_datetime(usage["month"])
        u_l, u_r = st.columns([3, 2])
        with u_l:
            base = alt.Chart(usage).encode(x=alt.X("Month:T", title=None, axis=alt.Axis(format="%b %y")))
            line = base.mark_line(color=SERIES_BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=60, filled=True)).encode(
                y=alt.Y("monthly_active_users:Q", title="Monthly active users", scale=alt.Scale(zero=True)),
                tooltip=[alt.Tooltip("Month:T", format="%b %Y"), alt.Tooltip("monthly_active_users:Q", title="Active users"),
                         alt.Tooltip("seats_purchased:Q", title="Seats")],
            )
            seats = alt.Chart(usage.tail(1)).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(y="seats_purchased:Q")
            seats_lbl = (alt.Chart(usage.tail(1)).mark_text(align="right", dy=-8, color=MUTED)
                         .encode(x="Month:T", y="seats_purchased:Q", text=alt.value("Seats purchased")))
            st.altair_chart(line + seats + seats_lbl, width="stretch")
        with u_r:
            latest = usage.iloc[-1]
            feats = pd.DataFrame([
                {"Product area": FEATURE_LABELS[f], "Share": latest[f"{f}_users"] / max(latest["monthly_active_users"], 1)}
                for f in FEATURE_LABELS
            ])
            fbars = alt.Chart(feats).mark_bar(color=SERIES_BLUE, cornerRadiusEnd=4, height=16).encode(
                y=alt.Y("Product area:N", sort=alt.EncodingSortField("Share", order="descending"), title=None,
                        axis=alt.Axis(labelLimit=200)),
                x=alt.X("Share:Q", title=f"Share of active users, {latest['month']}", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
                tooltip=[alt.Tooltip("Product area:N"), alt.Tooltip("Share:Q", format=".0%")],
            )
            rule = alt.Chart(pd.DataFrame({"x": [0.25]})).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x="x:Q")
            st.altair_chart(fbars + rule, width="stretch")
            st.caption("Dashed line: 25% adoption, the bar for counting an area as adopted.")

    t1, t2, t3, t4 = st.tabs(["Stakeholders", "Support tickets", "Customer feedback", "Activity notes"])
    with t1:
        contacts_df = pd.DataFrame(book.for_account(book.contacts, aid)).drop(columns=["account_id", "contact_id"])
        contacts_df = contacts_df.rename(columns={
            "name": "Name", "title": "Title", "sentiment": "Sentiment", "role": "Role", "status": "Status",
            "last_touch": "Last touch", "advocate": "Advocate"})
        st.dataframe(contacts_df, hide_index=True, width="stretch")
    with t2:
        tickets = sorted(book.for_account(book.tickets, aid), key=lambda t: t["opened"], reverse=True)
        if not tickets:
            st.caption("No support tickets yet.")
        else:
            tk = pd.DataFrame(tickets).drop(columns=["account_id"])
            tk.columns = ["Ticket", "Opened", "Closed", "Priority", "Category", "Subject", "Status", "CSAT (1-5)"]
            st.dataframe(tk, hide_index=True, width="stretch")
    with t3:
        for r in nps:
            st.markdown(f"**{r['score']}/10** · {r['respondent']} · {r['date']}  \n> {r['verbatim']}")
    with t4:
        for n in sorted(book.for_account(book.notes, aid), key=lambda n: n["date"], reverse=True):
            st.markdown(f"**{n['date']} · {n['type']}** ({n['author']})  \n{n['summary']}")

# ---- Today -----------------------------------------------------------------
# Rendered last in the script so the other tabs keep their element order; it shows as the second tab.
CATEGORY_ICON = {"Meeting": ":material/event:", "Follow-up": ":material/reply:", "Support": ":material/support:",
                 "Launch": ":material/rocket_launch:", "Renewal": ":material/autorenew:", "Relationship": ":material/handshake:",
                 "Feedback": ":material/sentiment_dissatisfied:", "Growth": ":material/trending_up:",
                 "Success plan": ":material/flag:"}

with tab_today:
    plan_day = st.columns([1, 3])[0].date_input("Plan for", value=AS_OF, key="today_date", format="YYYY-MM-DD",
                             help="Defaults to the data's as-of date. Due dates and windows move with the day; health scores don't.")
    plan = daily_plan(book, plan_day)
    head_l, head_r = st.columns([3, 1], vertical_alignment="bottom")
    head_l.markdown(f"### Your day: {plan_day:%A, %b} {plan_day.day}")
    head_l.caption(plan["headline"])
    if head_r.button("Brief me with Copilot", icon=":material/auto_awesome:", type="primary", width="stretch",
                     disabled=not ready(), key="today_brief"):
        st.session_state["pending"] = f"What should I do today ({plan_day:%b} {plan_day.day})? Give me my plan for the day."
        st.toast("Working on it in the Ask Copilot tab", icon=":material/auto_awesome:")
        st.rerun()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Today", plan["counts"]["Today"], "must do", delta_color="off", delta_arrow="off", border=True)
    c2.metric("This week", plan["counts"]["This week"], "within 7 days", delta_color="off", delta_arrow="off", border=True)
    c3.metric("Coming up", plan["counts"]["Coming up"], "within 21 days", delta_color="off", delta_arrow="off", border=True)
    c4.metric("ARR behind today's list", money(plan["arr_touched_today"]), "accounts touched today",
              delta_color="off", delta_arrow="off", border=True)

    st.subheader("Must do today")
    today_items = [t for t in plan["tasks"] if t["when"] == "Today"]
    if not today_items:
        st.success("Nothing urgent today. Use the time for the This week list.", icon=":material/check_circle:")
    for t in today_items:
        with st.container(border=True):
            left, right = st.columns([5, 1], vertical_alignment="center")
            done = left.checkbox(f"**{t['action']}** · {t['account']}", key=f"done_{plan['date']}_{t['id']}")
            left.caption(f"{CATEGORY_ICON.get(t['category'], '')} {t['category']} · {t['why']} · "
                         f"evidence: {', '.join(t['evidence'])}" + (" · done" if done else ""))
            if t["ask"] and right.button("Draft it", key=f"ask_{t['id']}", icon=":material/auto_awesome:",
                                         disabled=not ready(), width="stretch"):
                st.session_state["pending"] = t["ask"]
                st.toast("Working on it in the Ask Copilot tab", icon=":material/auto_awesome:")
                st.rerun()

    for when in WHEN[1:]:
        rows = [t for t in plan["tasks"] if t["when"] == when]
        if not rows:
            continue
        st.subheader(when)
        st.dataframe(
            pd.DataFrame([{
                "Account": t["account"], "Type": t["category"], "To do": t["action"], "Why": t["why"],
                "Due": date.fromisoformat(t["due"]) if t["due"] else None, "ARR": t["arr"],
                "Evidence": ", ".join(t["evidence"]),
            } for t in rows]),
            hide_index=True, width="stretch",
            column_config={
                "ARR": st.column_config.NumberColumn(format="dollar"),
                "Due": st.column_config.DateColumn(format="MMM D"),
                "To do": st.column_config.TextColumn(width="large"),
                "Why": st.column_config.TextColumn(width="large"),
            },
        )

    st.download_button("Download as a checklist (Markdown)", plan_markdown(plan, book.meta["vendor"]),
                       file_name=f"csm-day-{plan['date']}.md", mime="text/markdown", icon=":material/download:")
    st.caption(plan["method"])
