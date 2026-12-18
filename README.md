# CSM Copilot

**An AI account intelligence agent for Customer Success Managers. It runs on Claude, Gemini or ChatGPT (OpenAI).**

Ask it what you'd ask a sharp chief of staff:

> *"Prep me for tomorrow's QBR with Riverbend Health."*
> *"Which accounts are at risk this quarter and why?"*
> *"Halcyon just lost their champion. Build me a save plan, then draft the intro email to the interim VP."*
> *"Which launches are at risk?"* · *"Prep me for the Sable Creek kickoff."* · *"Escalate Copperleaf's POS blocker."*
> *"Draft an AE business case for Meridian Biotech."* · *"Who can I ask for a reference this quarter?"*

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

## The whole post-sale lifecycle

CSM Copilot covers the customer from signed contract to renewal, with a health model that knows what
stage the customer is in:

```
  Onboarding  ──▶  Implementation  ──▶  Adoption  ──▶  Expansion and advocacy  ──▶  Renewal
  signed to        kickoff to           live: health,    upsell signals, references,
  kickoff and      go-live              QBRs, risk       case studies, reviews
  first value
  ───────────────────────────────      ──────────────────────────────────────────────
  Launch Health                          Account health, then Expansion Readiness
  (schedule, milestones, blockers,       and Advocacy Readiness, each with a gate
   engagement, scope alignment)          that says "fix this first"
```

Usage is the wrong signal before go-live, so accounts in onboarding or implementation are scored on
whether the launch is on track instead. Once they go live, the usage-based score takes over.

## What it does

| Ask | What you get |
|---|---|
| Your day | One ranked to-do list each morning: meeting prep, overdue follow-ups you promised in a note, P1 tickets, blocked launches, save plays for at-risk renewals, quiet exec sponsors, NPS detractors, expansion to hand the AE. Today, this week, coming up, each with its evidence and a one-click draft |
| QBR prep | Bottom line, value delivered vs. the success plan, risks to handle in the room, the expansion conversation, a timed agenda, questions to ask, and a follow-up email |
| Portfolio risk | ARR at risk, a ranked table, and per account: evidence, save play, owner, next step this week |
| Renewals | Who renews in the next N days, health, CRM stage and commercial red flags |
| Kickoff prep | What sales sold and why, success criteria to confirm, stakeholder gaps (no IT contact?), sales promises to reset before kickoff, a timed agenda |
| Launch risk | Every account not yet live, ranked by Launch Health: slip vs the agreed go-live, who owns each blocker, what stands between today and go-live |
| Blocker escalations | An internal escalation when Orbitly owns the delay, or a client-ready nudge to the right customer exec when they do |
| AE business case | Signals (seat pressure, plan ceiling, cross-sell, new team) with sizing math, what's already in CRM vs new, the buying committee, objections, timing, and what the CSM needs from the AE |
| Expansion conversation prep | A value recap, discovery questions that let the customer name the need, and how to raise it without a hard sell |
| Advocacy asks | Who to ask for a review, reference call or case study, the guardrails (fatigue, logo rights, sore topics), and the ask email |
| Reference match | The best reference for a prospect's industry and topic, with the accounts held back because that topic is a sore spot |
| Client drafts | Exec recaps, intro emails, success-plan summaries, written to the customer with no internal jargon |
| Follow-ups | It's a conversation: "now make that email shorter" or "what about Juniper Ridge?" |

## How it works

```
 you ──ask──▶  Claude / Gemini / GPT    ──tool calls──▶ 18 read-only data tools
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
* **Tools** ([`csm_copilot/tools.py`](csm_copilot/tools.py)): `get_account_brief` (one call, everything about one account), `list_accounts`, `get_account_snapshot`,
  `get_usage_trends`, `get_support_tickets`, `get_customer_feedback`, `get_stakeholder_map`,
  `get_activity_notes`, `get_upcoming_renewals`, `get_portfolio_risk`, plus the lifecycle add-on:
  `get_sales_handoff`, `get_launch_plan`, `get_launch_risk`, the growth add-on, and `get_daily_plan` (the day's
  ranked to-do list). Each returns compact JSON with source IDs
  so the model can cite `[T-5101]`, `[note 2026-11-18]`, `[M-0404]` or `[handoff CM-2]`.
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

### Launch Health (accounts not live yet)

| Component | Weight | Signal |
|---|---:|---|
| Schedule | 25 | Forecast go-live vs the date agreed at kickoff |
| Milestones | 20 | Milestones done vs milestones the baseline plan had due by today |
| Blockers | 20 | Open blockers, who owns them (customer or Orbitly) and how long they've been open |
| Engagement | 20 | Exec sponsor recency, a named implementation lead and IT contact, a sync in the last 14 days |
| Scope alignment | 15 | Success criteria confirmed at kickoff; sales commitments nobody has confirmed |

Same tiers. A launch is **at risk** if it's Red, Yellow with go-live in the next 30 days, or carrying an
unconfirmed sales commitment past kickoff. Why these signals: launches rarely fail on the technical work
alone. They fail at the seams, when what sales sold isn't what gets built, or when the sponsor who signed
stops showing up.

Traps for the launch model:

* **Copperleaf Retail** is the obvious one: go-live slipped 135 days on a POS integration blocked by the
  customer's IT team for 41 days. The question is who to escalate to, and how.
* **Lumen Ridge Insurance** scores Green: every milestone is on time. But the exec sponsor hasn't joined
  a sync since kickoff, and the team is building to the sales proposal's goals while he told us at kickoff
  he'll judge it on claims cycle time. On time isn't on track.
* **Sable Creek Dental** hasn't kicked off yet, and sales promised an SMS reminder integration that isn't
  on the roadmap. A good kickoff plan resets that before the call, not after.

### Expansion and advocacy (growth)

One rule runs through both: **fix before you sell, and never ask an unhappy customer for a favor.**
Code finds the signals and enforces the guardrails; the model writes the business case and the asks.

**Expansion Readiness** (0-100): signals 40 (seat pressure, plan ceiling, module cross-sell, new team),
relationship 25, timing 20 (co-term with renewal, a recent win), minus friction up to 15. The gate matters
more than the number:

* **Ready**: healthy, with signals and nothing to fix first.
* **Nurture**: real signals, but something comes first: an open P1/P2, a quiet exec sponsor, or unused
  seats to redeploy.
* **Not now**: at risk, Red, or the renewal is at risk or in negotiation. Run the save play instead.

Each signal is sized from a fictional price book and tagged **in CRM** (an open opportunity already covers
it) or **new**, so the CSM can show the AE pipeline they don't have yet. The same view flags contraction
risk (unused seats, value doubt, downgrades) so the pipeline stays honest.

**Advocacy Readiness** (0-100) per contact: sentiment 30, proof 25, stability 20, fatigue 15, permission 10.
Each ask has its own bar: a **review** needs a promoter on a Green account; a **reference call** also needs
a champion; a **case study** also needs a quantified outcome, a promoter exec sponsor, no open P1/P2 and
logo rights. Hard excludes: at risk or Red, an open P1, a renewal at risk or in negotiation, not live,
opted out, or asked in the last 90 days.

![Growth view](docs/ui-growth.png)

Traps for the growth model:

* **Riverbend** has three expansion signals, all already in the $48K CRM deal, but an open EHR feed ticket
  makes it Nurture. It's a fine reference for dashboards, and held back for any prospect who cares about
  integrations.
* **Larkspur** wants Admissions on Orbitly, but 128 of its 300 seats are unused. Redeploy before selling.
* **Granite Peak** just acquired a water utility, but its exec sponsor hasn't joined a call since September.
* **Kestrel** is outgrowing its Growth plan, and "cut our PO exception handling time in half" is a ready-made
  case study, once legal confirms logo rights.

### The synthetic book of business

14 accounts, $1.53M ARR (12 live, 2 in onboarding or implementation), as of 2026-12-08. Generated by [`scripts/generate_data.py`](scripts/generate_data.py)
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
| `lifecycle.csv` | Stage, contract, kickoff, go-live (agreed, forecast, actual) and first-value dates |
| `milestones.csv` | Launch plan per account: owner side, baseline vs current due date, status, blockers, dependencies |
| `sales_handoff.json` | What sales sold: why they bought, success criteria, commitments and whether each is confirmed |
| `price_book.json` | Fictional list prices per plan, plan limits, and three add-on modules |
| `entitlements.csv` | Which add-on modules each account owns |
| `whitespace.csv` | Business units per account (using, interested, piloting) with a named contact |
| `advocacy.csv` | Past advocacy asks (review, reference call, case study) and their outcome |

Storylines: an expansion-ready healthy account (Riverbend), a champion departure (Halcyon), reliability
escalations with an executive detractor (Juniper Ridge), budget-driven downgrade pressure (Saltwater),
a stalled implementation (Copperleaf), a pre-kickoff account with a risky sales promise (Sable Creek),
an on-time launch that's drifting off its goals (Lumen Ridge), and a quiet SMB that may not see enough value (Willow & Finch).

## Try it

```bash
git clone https://github.com/DivyaRajuK/csm-copilot.git
cd csm-copilot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# No API key needed:
python -m csm_copilot --health        # portfolio health table
python -m csm_copilot --launch        # launches in onboarding and implementation
python -m csm_copilot --expansion     # expansion pipeline and contraction risks
python -m csm_copilot --advocates     # who to ask for a review, reference or case study
python -m csm_copilot --today         # your to-do list for the day (add --date 2026-12-10 for another day)
pytest                                # offline tests: agent loops, tools, health model, API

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

A React app (in [`web/`](web/)) on a FastAPI service (in [`csm_copilot/api/`](csm_copilot/api/)). Build the
app once, then run one server for both:

```bash
cd web && npm ci && npm run build && cd ..
uvicorn csm_copilot.api:create_app --factory --port 8000
```

Open http://localhost:8000. For frontend work, run the API as above and `cd web && npm run dev` (Vite on
port 5173, proxying `/api` to port 8000).

![The landing page](docs/ui-landing.png)

* **Landing** (`/`): what it is, how scoring and the agent split the work, and the trap accounts, each
  linking into the demo.
* **Today** (`/app/today`): your to-do list for the day. "Must do today" items as a checklist, each with
  why, evidence you can open and a **Draft it** button that hands the ready-made ask to Copilot; then This
  week and Coming up, a date picker to plan another day, **Brief me with Copilot**, and a Markdown checklist
  download.

  ![The Today view](docs/ui-today.png)

* **Portfolio** (`/app/portfolio`): book ARR, ARR at risk, accounts at risk, renewals in the next 90 days
  and the expansion pipeline. Click any number for what's behind it. Then the health table and ARR by
  account.
* **Accounts** (`/app/accounts`): search and filter by stage, segment, tier and risk; filters live in the
  URL, so a filtered list can be shared.
* **Account** (`/app/accounts/riverbend-health`): one account in depth: what's working and what to watch,
  the score breakdown, the launch plan or growth summary, usage and feature adoption, stakeholders,
  tickets, NPS verbatims and notes, plus a one-click "Prep my QBR with Copilot".
* **Growth** (`/app/growth`): the expansion pipeline (gate, readiness, signals, estimated new ARR vs ARR in
  CRM, contraction risks) and the advocate bench (best ask and contact per account, and the guardrail that
  applies).
* **Copilot** (`/app/copilot`, or the panel beside any page): pick Claude, Gemini or OpenAI and the
  depth, and ask. Data tool calls stream in as they happen, the answer renders as Markdown, and every
  citation chip opens the record it points to. Copy or download any answer.

| Account | Copilot |
|---|---|
| ![Account view](docs/ui-account.png) | ![Copilot with a cited answer](docs/ui-copilot.png) |

Everything except chat works without an API key. For chat, paste a key into the Copilot panel: it is kept
in that browser tab (sessionStorage) and sent only in the header of your chat requests. Run locally, a key
set in your environment works too. The numbers on every page come from the same rules-based code as the CLI;
the UI never computes a score.

**Depth** trades speed for reasoning: *Fast* (default) or *Thorough*. For single-account asks the agent pulls
everything in one `get_account_brief` call, so most answers need only one or two model round trips. If a
request fails, Copilot says why (bad key, quota, timeout, model not found) instead of a generic error, with
the details one click away.

| Setting | Claude | Gemini | OpenAI |
|---|---|---|---|
| Pick the engine | `--provider claude` | `--provider gemini` | `--provider openai` |
| API key | `ANTHROPIC_API_KEY` | `GEMINI_API_KEY` | `OPENAI_API_KEY` |
| Model | `CSM_COPILOT_MODEL` (default `claude-opus-5-5`) | `CSM_COPILOT_GEMINI_MODEL` (default `gemini-3.8-flash`) | `CSM_COPILOT_OPENAI_MODEL` (default `gpt-6.2-sol`) |
| Reasoning depth | `CSM_COPILOT_EFFORT` (`low` to `max`) | `CSM_COPILOT_GEMINI_THINKING` (`minimal` to `high`) | `CSM_COPILOT_OPENAI_EFFORT` (`low` to `high`) |

Without `--provider`, it uses `CSM_COPILOT_PROVIDER` if set, otherwise the first API key it finds, in the
order Claude, Gemini, OpenAI.

### Live at csmcopilot.online

The public site runs the same web app in Docker, deployed on every push to `main` by
[`.github/workflows/deploy.yml`](.github/workflows/deploy.yml). It runs in **hosted mode**
(`CSM_COPILOT_HOSTED=1`): visitors paste their own API key, which stays in their browser tab and goes to the server only in
the header of each chat request. The server never stores or logs it, never shares it with other visitors,
and never uses a server key. Setup and
operations are in [`deploy/README.md`](deploy/README.md).

## Sample output

* [`examples/portfolio-health.txt`](examples/portfolio-health.txt): the rules-based health table
* [`examples/launch-health.txt`](examples/launch-health.txt): the Launch Health table
* [`examples/expansion-pipeline.txt`](examples/expansion-pipeline.txt) and
  [`examples/advocates.txt`](examples/advocates.txt): the growth tables
* [`examples/today.txt`](examples/today.txt): the daily to-do list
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
* **Send the daily plan every morning** (email or Slack DM at 8 AM), and write completed items back to the CRM
  as closed tasks so tomorrow's list starts clean.

## Project layout

```
csm_copilot/
  agent.py      tool-use loop on the Claude API + provider switch
  gemini_agent.py  the same loop on the Gemini API
  openai_agent.py  the same loop on the OpenAI Responses API
  tools.py      18 read-only tools + JSON schemas
  settings.py   saved API keys (~/.config/csm-copilot, never in the repo)
  health.py     rules-based account health + Launch Health
  growth.py     Expansion Readiness + Advocacy Readiness, gates and guardrails
  today.py      the daily plan: one ranked to-do list across the whole book
  prompts.py    system prompt (the CSM playbook)
  data.py       loads ./data
  __main__.py   CLI
  api/          FastAPI: JSON views, chat over Server-Sent Events, serves the built web app
web/            React + TypeScript app (Vite, Tailwind, shadcn/ui, TanStack Query, Recharts)
  src/pages/    landing, Today, Portfolio, Accounts, Account, Growth
  src/copilot/  chat panel and page, citation chips, visitor keys
  e2e/          Playwright smoke test (run in CI against the container)
Dockerfile      one image: builds the web app, then serves it and the API with uvicorn (hosted mode)
deploy/         compose file, Caddy config and VPS setup for csmcopilot.online
.github/        CI (Python and web tests, container + Playwright) and deploy-on-push-to-main
data/           synthetic book of business
scripts/        data generator, example runner
tests/          offline tests
examples/       sample outputs
```

---

Built by [Divya](https://github.com/DivyaRajuK) with Claude. Synthetic data only. No real customer information.
