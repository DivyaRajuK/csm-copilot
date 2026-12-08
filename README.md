# CSM Copilot

**An AI account intelligence agent for Customer Success Managers. It runs on Claude, Gemini or ChatGPT (OpenAI).**

Ask it what you'd ask a sharp chief of staff:

> *"Prep me for tomorrow's QBR with Riverbend Health."*
> *"Which accounts are at risk this quarter and why?"*
> *"Halcyon just lost their champion. Build me a save plan, then draft the intro email to the interim VP."*

CSM Copilot pulls usage, support, NPS, stakeholder and CRM data, reasons over it, and writes
**client-ready output**: QBR briefs, risk reviews, save plans and customer emails, with every claim
cited back to the data.

> All companies, people and numbers in this repo are **synthetic**. "Orbitly" is a fictional SaaS vendor.

---

## Why I built this

<!-- Divya: personalize this paragraph in your own voice. -->
Strategic CSMs spend hours before every QBR and forecast call stitching together five systems:
the product analytics tool, the support queue, survey results, the CRM and their own notes. The
judgment is the valuable part; the stitching is not. CSM Copilot does the stitching and drafts the
first version, so the CSM's time goes to the conversation, not the prep.

It's also a working example of how I think about customer health: what signals matter, how to weigh
them, and where a model's score should be overruled by context.

![CSM Copilot portfolio view](docs/ui-portfolio.png)

## What it does

| Ask | What you get |
|---|---|
| QBR prep | Bottom line, value delivered vs. the success plan, risks to handle in the room, the expansion conversation, a timed agenda, questions to ask, and a follow-up email |
| Portfolio risk | ARR at risk, a ranked table, and per account: evidence, save play, owner, next step this week |
| Renewals | Who renews in the next N days, health, CRM stage and commercial red flags |
| Client drafts | Exec recaps, intro emails, success-plan summaries, written to the customer with no internal jargon |
| Follow-ups | It's a conversation: "now make that email shorter" or "what about Juniper Ridge?" |

## How it works

```
 you ──ask──▶  Claude / Gemini / GPT    ──tool calls──▶  9 read-only data tools
                    ▲      reasons,                          │
                    │      cites, drafts                     ▼
                    └──────── JSON results ◀──── synthetic book of business (csv/json)
                                                 + rules-based health score (Python)
```

* **Three engines, one agent**: the same tools, prompt and health model run on **Claude**
  ([`agent.py`](csm_copilot/agent.py), `claude-opus-5-5`), **Google Gemini**
  ([`gemini_agent.py`](csm_copilot/gemini_agent.py), `gemini-3.8-flash`) or **OpenAI**, the models behind
  ChatGPT ([`openai_agent.py`](csm_copilot/openai_agent.py), `gpt-6.2-sol`). Each is a small, readable
  tool-use loop on that vendor's own SDK, so you can compare how the models handle the same CSM asks. Claude decides which tools to call (in parallel when it can), reads the results,
  and keeps going until it can answer. Adaptive thinking is on; the conversation is kept so follow-ups work.
* **Tools** ([`csm_copilot/tools.py`](csm_copilot/tools.py)): `list_accounts`, `get_account_snapshot`,
  `get_usage_trends`, `get_support_tickets`, `get_customer_feedback`, `get_stakeholder_map`,
  `get_activity_notes`, `get_upcoming_renewals`, `get_portfolio_risk`. Each returns compact JSON with
  source IDs so the model can cite `[T-5101]` or `[note 2026-11-18]`.
* **Health model** ([`csm_copilot/health.py`](csm_copilot/health.py)): computed in code, not by the LLM,
  so the numbers are deterministic and defensible in a forecast call.
* **Prompt** ([`csm_copilot/prompts.py`](csm_copilot/prompts.py)): this is where the CSM craft is written
  down. It covers what a great QBR brief contains, how to triage risk, and the rule that the model must
  never invent a fact.

### The health score

| Component | Weight | Signal |
|---|---:|---|
| Adoption | 25 | Seat utilization (monthly active users ÷ seats purchased) |
| Usage trend | 20 | 3-month change in active users (new accounts judged as onboarding) |
| Breadth | 10 | Product areas used by ≥ 25% of active users |
| Support | 15 | Open P1/P2 tickets and recent P1 escalations |
| Sentiment | 15 | NPS responses, with a penalty for an executive detractor |
| Relationship | 15 | Active champion, active exec sponsor, exec contact in the last 60 days |

**Green ≥ 75, Yellow 55–74, Red < 55.** Commercial flags (renewal within 90 days, downgrade asked,
budget cut, evaluating alternatives) don't move the score but do raise urgency. An account counts as
**at risk** if it's Red, Yellow and renewing within 120 days, or showing a downgrade or competitive signal.

The agent is told to treat the score as a starting point, not a verdict. The data has traps built in to
test that:

* **Larkspur University** scores Yellow on a usage drop, but the notes explain it as the normal
  end-of-term dip. A good CSM doesn't escalate that.
* **Riverbend Health** scores 92 (Green), yet a new CFO is reviewing all vendor spend and hasn't met
  you, and the renewal opportunity hasn't been started. Green isn't the same as safe.
* **Halcyon Logistics** has no open tickets and decent NPS, but its champion left and nobody with budget
  authority is engaged, 54 days before renewal.

### The synthetic book of business

12 accounts, $1.31M ARR, as of 2026-12-08. Generated by [`scripts/generate_data.py`](scripts/generate_data.py)
(seeded, reproducible) into [`data/`](data/):

| File | Contents |
|---|---|
| `accounts.csv` | Segment, industry, ARR, seats, plan, start and renewal dates |
| `usage_monthly.csv` | 12 months of active users, sessions and per-feature users |
| `support_tickets.csv` | Priority, category, status, CSAT |
| `nps_responses.csv` | Scores and verbatims |
| `contacts.csv` | Stakeholder map with role, sentiment and status (incl. departures) |
| `activity_notes.jsonl` | Call, QBR, escalation and email notes |
| `success_plans.json` | Customer objectives, metrics and status |
| `opportunities.csv` | Renewals and expansions with stage |

Storylines: an expansion-ready healthy account (Riverbend), a champion departure (Halcyon), reliability
escalations with an executive detractor (Juniper Ridge), budget-driven downgrade pressure (Saltwater),
a stalled onboarding (Copperleaf), and a quiet SMB that may not see enough value (Willow & Finch).

## Try it

```bash
git clone https://github.com/DivyaRajuK/csm-copilot.git
cd csm-copilot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# No API key needed:
python -m csm_copilot --health        # portfolio health table
pytest                                # offline tests: agent loops, tools, health model, web app

# With Claude:
ant auth login                        # or: export ANTHROPIC_API_KEY=...
python -m csm_copilot "Prep me for tomorrow's QBR with Riverbend Health"
python -m csm_copilot                 # interactive chat

# With Gemini (key from https://aistudio.google.com/apikey):
export GEMINI_API_KEY=...
python -m csm_copilot --provider gemini "Which accounts are at risk this quarter and why?"

# With OpenAI (key from https://platform.openai.com/api-keys):
export OPENAI_API_KEY=...
python -m csm_copilot --provider openai "Prep me for tomorrow's QBR with Riverbend Health"
```

Answers print to the terminal and are saved as Markdown in `outputs/`.

### Web app

```bash
streamlit run app.py
```

Opens at http://localhost:8501 with three views:

* **Ask Copilot**: chat with the agent, pick Claude, Gemini or ChatGPT in the sidebar, see which data tools it used,
  and download any answer as Markdown. Suggested asks get you started.
* **Portfolio**: book ARR, ARR at risk, renewals in the next 90 days, the health table and ARR by tier.
* **Account**: one account in depth, with health drivers, score breakdown, usage trend, feature adoption,
  stakeholders, tickets, NPS verbatims and notes, plus a one-click "Prep my QBR with Copilot".

Portfolio and Account work without an API key. For chat, the app uses the key in your environment, or you
can paste one in the sidebar (kept only for that browser session).

| Ask Copilot | Account |
|---|---|
| ![Ask view](docs/ui-ask.png) | ![Account view](docs/ui-account.png) |

| Setting | Claude | Gemini | OpenAI |
|---|---|---|---|
| Pick the engine | `--provider claude` | `--provider gemini` | `--provider openai` |
| API key | `ANTHROPIC_API_KEY` | `GEMINI_API_KEY` | `OPENAI_API_KEY` |
| Model | `CSM_COPILOT_MODEL` (default `claude-opus-5-5`) | `CSM_COPILOT_GEMINI_MODEL` (default `gemini-3.8-flash`) | `CSM_COPILOT_OPENAI_MODEL` (default `gpt-6.2-sol`) |
| Reasoning depth | `CSM_COPILOT_EFFORT` (`low` to `max`) | `CSM_COPILOT_GEMINI_THINKING` (`minimal` to `high`) | `CSM_COPILOT_OPENAI_EFFORT` (`low` to `high`) |

Without `--provider`, it uses `CSM_COPILOT_PROVIDER` if set, otherwise the first API key it finds, in the
order Claude, Gemini, OpenAI.

## Sample output

* [`examples/portfolio-health.txt`](examples/portfolio-health.txt): the rules-based health table
* Live agent runs (QBR brief, risk review, save plan + email): generate them with
  `python scripts/run_examples.py` (add `--provider gemini` or `--provider openai` for the other engines),
  which writes them to `examples/`.

## How I'd take this into a real CS org

* **Swap the CSVs for real systems** through connectors (CRM, product analytics, support desk, survey
  tool). The tools layer is the only thing that changes.
* **Calibrate the health model** against actual churn and expansion outcomes, and let CS leadership own
  the weights.
* **Keep a human in the loop**: the agent drafts, the CSM sends. Nothing customer-facing goes out
  automatically.
* **Add a weekly run** that posts the risk review to the team channel every Monday before forecast.

## Project layout

```
csm_copilot/
  agent.py      tool-use loop on the Claude API + provider switch
  gemini_agent.py  the same loop on the Gemini API
  openai_agent.py  the same loop on the OpenAI Responses API
  tools.py      9 read-only tools + JSON schemas
  health.py     rules-based health score
  prompts.py    system prompt (the CSM playbook)
  data.py       loads ./data
  __main__.py   CLI
app.py          Streamlit web app
data/           synthetic book of business
scripts/        data generator, example runner
tests/          offline tests
examples/       sample outputs
```

---

Built by [Divya](https://github.com/DivyaRajuK) with Claude. Synthetic data only. No real customer information.
