# csmcopilot.online Web App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Streamlit app with a React + TypeScript frontend (landing page plus Today, Portfolio, Accounts, Growth and Copilot) served by a FastAPI backend over the existing `csm_copilot` logic, in one container on the existing deploy.

**Architecture:** `csm_copilot/api/` is a FastAPI app: pure view functions turn the book of business into JSON, a chat module runs the existing agents in a worker thread and streams tool calls as Server-Sent Events, and the same app serves the built SPA from `web/dist`. `web/` is a Vite React app using React Router, TanStack Query, Tailwind and shadcn/ui. A multi-stage Dockerfile builds `web/` with Node and runs uvicorn in the Python stage.

**Tech Stack:** Python 3.12, FastAPI, uvicorn, pytest + httpx (TestClient); Node 22, Vite, React, TypeScript, Tailwind CSS v4 (`@tailwindcss/vite`), shadcn/ui, React Router, TanStack Query, Recharts, react-markdown + remark-gfm, lucide-react, Vitest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-web-frontend-design.md`

## Global Constraints

- Container listens on port **8000**; compose maps **`127.0.0.1:8094:8000`**; Caddy is not changed.
- Health endpoint **`GET /api/health`** returns `{"status": "ok"}`; Dockerfile, compose, `ci.yml` and `deploy.yml` all check it (replacing `/_stcore/health`).
- `CSM_COPILOT_HOSTED=1` in the image: the server never uses an API key from the environment or `~/.config/csm-copilot`.
- The visitor key travels only in the **`X-Provider-Key`** request header, is stored in the browser in **`sessionStorage`** under `csm-copilot:key:<provider>`, and is never logged, written to disk, put in `os.environ`, or kept on a stored conversation.
- Conversations: in memory, random `uuid4().hex` ids, expire after **3600 s** idle, at most **500** kept (oldest evicted); at most **8** chats running at once, past that the stream returns an `error` event with hint "Copilot is busy right now. Try again in a moment."
- Test-only engine `fake` exists only when `CSM_COPILOT_FAKE_ENGINE=1`; the production compose file never sets it.
- Routes: `/` landing; `/app` → `/app/today`; `/app/today`, `/app/portfolio`, `/app/accounts`, `/app/accounts/:slug`, `/app/growth`, `/app/copilot`.
- Account slug: lowercase name, runs of non-alphanumerics → `-`, trimmed (`"Willow & Finch Legal"` → `willow-finch-legal`).
- Accent `#257de0`; tier colors Green `#0aac23`, Yellow `#fbb315`, Red `#dc3c3d`, always with a text label. Inter font; dark mode via a `dark` class on `<html>`, persisted in `localStorage` key `csm-copilot:theme`.
- Landing copy: no customer logos, testimonials or usage claims; footer says "All companies, people and numbers are synthetic."
- The UI never recomputes scores; every number comes from the API.
- The CLI (`python -m csm_copilot …`) keeps working unchanged.

## Review Focus

1. **Deep link or refresh on an app route** (`/app/accounts/riverbend-health` loaded directly): the server must return the SPA, not a 404. Pinned in Task 10.
2. **Unknown account slug** (`/app/accounts/nope`): API returns 404 JSON with the list of valid slugs; the page shows a friendly "No account called…" with a link back to Accounts. Pinned in Tasks 1 and 5.
3. **Visitor's key is rejected or out of quota:** the chat shows the readable hint, and the next message (after a new key) works in the same conversation. Pinned in Task 2.
4. **Stale or unknown `conversation_id`** (server restarted, or the hour passed): chat starts a fresh conversation and says so in the `done` event instead of failing. Pinned in Task 2.
5. **Phone-width visitor (375 px) on the landing page:** no horizontal scroll, CTA visible without scrolling past the hero. Pinned in Task 10's Playwright test.

---

### Task 1: Read-only API

**Files:**
- Create: `csm_copilot/api/__init__.py` (exports `create_app`)
- Create: `csm_copilot/api/app.py`
- Create: `csm_copilot/api/views.py`
- Modify: `requirements.txt` (add `fastapi>=0.115,<1`, `uvicorn[standard]>=0.32,<1`), `requirements-dev.txt` (add `httpx>=0.27`)
- Test: `tests/test_api_read.py`

**Interfaces:**
- Consumes: `load_book()`, `score_portfolio`, `score_account`, `PRE_LIVE_STAGES` (health.py); `expansion_pipeline`, `score_expansion`, `advocacy_profile`, `advocacy_bench` (growth.py); `daily_plan`, `plan_markdown` (today.py); `get_account_brief` (tools.py).
- Produces:
  - `create_app(book: BookOfBusiness | None = None, static_dir: str | Path | None = None) -> FastAPI`
  - `slugify(name: str) -> str`
  - views (each returns a JSON-able dict): `meta_view(book)`, `portfolio_view(book)`, `accounts_view(book)`, `account_view(book, slug) -> dict | None`, `today_view(book, day: date)`, `expansion_view(book)`, `advocates_view(book)`, `resolve_source(book, ref: str, account_slug: str | None) -> dict | None`
  - JSON shapes the frontend relies on:
    - `meta`: `{as_of, vendor, disclaimer, hosted: bool, engines: [{id, label, key_help}]}` with ids `claude`, `gemini`, `openai` (plus `fake` only when enabled; see Task 2)
    - `portfolio`: `{total_arr, accounts: [score_account dict + slug, segment, industry, plan, seats]}`, `kpis: {book, arr_at_risk, accounts_at_risk, renewing_90, expansion}` each `{value, label, sublabel}`, plus `renewing: [...]` with `crm_stage` and `expansion: [pipeline rows]`
    - `account`: `{account, score, upcoming_meetings, brief, expansion?, advocacy?, milestones?, usage_12m, contacts, tickets, nps, notes}` (lists sorted as the Streamlit view sorted them: tickets and notes newest first, milestones by due date, usage by month)

- [ ] **Step 1: Write the failing tests** in `tests/test_api_read.py` using `TestClient(create_app())`:

```python
def test_health(client): assert client.get("/api/health").json() == {"status": "ok"}
def test_portfolio_numbers(client):
    p = client.get("/api/portfolio").json()
    assert p["total_arr"] == 1_534_000 and len(p["accounts"]) == 14
    risky = {a["name"] for a in p["accounts"] if a["at_risk"]}
    assert risky == {"Copperleaf Retail Group", "Halcyon Logistics", "Willow & Finch Legal",
                     "Juniper Ridge Credit Union", "Saltwater Media"}
def test_trap_scores(client):
    by = {a["slug"]: a for a in client.get("/api/accounts").json()["accounts"]}
    assert (by["riverbend-health"]["score"], by["riverbend-health"]["tier"]) == (92, "Green")
    assert by["halcyon-logistics"]["score"] == 36
    assert (by["sable-creek-dental-partners"]["model"], by["sable-creek-dental-partners"]["score"]) == ("Launch health", 90)
def test_slug(): assert slugify("Willow & Finch Legal") == "willow-finch-legal"
def test_account_page(client):
    a = client.get("/api/accounts/riverbend-health").json()
    assert a["account"]["name"] == "Riverbend Health" and len(a["usage_12m"]) == 12 and a["expansion"]["gate"] == "Nurture"
    pre = client.get("/api/accounts/copperleaf-retail-group").json()
    assert pre["score"]["model"] == "Launch health" and pre["milestones"] and "expansion" not in pre
def test_unknown_account_404(client):
    r = client.get("/api/accounts/nope")
    assert r.status_code == 404 and "riverbend-health" in r.json()["detail"]["valid"]
def test_today(client):
    t = client.get("/api/today", params={"date": "2026-12-08"}).json()
    assert t["date"] == "2026-12-08" and sum(t["counts"].values()) == len(t["tasks"])
    assert client.get("/api/today", params={"date": "not-a-date"}).status_code == 422
    assert client.get("/api/today/markdown", params={"date": "2026-12-08"}).text.startswith("#")
def test_growth(client):
    gates = {r["name"]: r["gate"] for r in client.get("/api/growth/expansion").json()["rows"]}
    assert gates["Meridian Biotech"] == "Ready" and gates["Riverbend Health"] == "Nurture"
    assert client.get("/api/growth/advocates").json()["rows"]
def test_sources(client):
    t = client.get("/api/sources/T-5101").json()
    assert t["kind"] == "ticket" and t["record"]["ticket_id"] == "T-5101"
    n = client.get("/api/sources/note 2026-11-04", params={"account": "halcyon-logistics"}).json()
    assert n["kind"] == "note" and n["record"]["date"] == "2026-11-04"
    assert client.get("/api/sources/M-0401").json()["kind"] == "milestone"
    h = client.get("/api/sources/handoff CM-2", params={"account": "sable-creek-dental-partners"}).json()
    assert h["kind"] == "handoff" and h["record"]["id"] == "CM-2"
    assert client.get("/api/sources/ZZ-1").status_code == 404
    assert client.get("/api/sources/note 2026-11-04").status_code == 404  # notes need an account
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_api_read.py -q`. Expected: FAIL (module `csm_copilot.api` missing).
- [ ] **Step 3: Implement** `slugify`, the view functions and `create_app` routes: `GET /api/health`, `/api/meta`, `/api/portfolio`, `/api/accounts`, `/api/accounts/{slug}` (404 → `{"detail": {"message": "No account called …", "valid": [slugs]}}`), `/api/today?date=` (`date` typed as `datetime.date`, optional, default `book.as_of`), `/api/today/markdown?date=` (`text/markdown`), `/api/growth/expansion` (`{"rows": [...], "contraction": [...]}`), `/api/growth/advocates` (`{"rows": [...]}`), `/api/sources/{ref}?account=`. Load the book once in `create_app`. KPI figures reuse the Streamlit definitions (at risk = `score["at_risk"]`; renewing = `0 <= days_to_renewal <= 90`; expansion = gates Ready + Nurture).
- [ ] **Step 4: Run** `.venv/bin/pytest -q`. Expected: all pass (old tests included).
- [ ] **Step 5: Commit** `git add csm_copilot/api requirements*.txt tests/test_api_read.py && git commit -m "Add the read-only JSON API over the book of business"`

### Task 2: Chat API (SSE), keys and conversations

**Files:**
- Create: `csm_copilot/api/chat.py`
- Create: `csm_copilot/errors.py` (moved `explain_error` out of `app.py`)
- Modify: `csm_copilot/api/app.py` (mount `POST /api/chat`), `csm_copilot/api/views.py` (`meta_view` lists `fake` when enabled)
- Test: `tests/test_api_chat.py`

**Interfaces:**
- Consumes: `make_copilot(provider, depth=..., client=..., book=...)` from agent.py; `settings.load_keys`, `settings.ENV_VAR`.
- Produces:
  - `explain_error(e: Exception, engine_label: str, hosted: bool) -> dict` → `{"hint": str, "detail": str}` (same hint texts as today's `app.py`; hosted fix text "Click Forget key and paste a new one.")
  - `ConversationStore(ttl_s: int = 3600, max_items: int = 500)` with `get(cid) -> Conversation | None`, `create(provider, depth) -> Conversation`, `purge()`
  - `resolve_key(provider: str, header_key: str | None, hosted: bool) -> str | None`
  - `build_client(provider: str, api_key: str | None)` → SDK client with `timeout=180`, `max_retries=2` (as `app.py` does today)
  - `POST /api/chat` body `{"message": str, "provider": "claude"|"gemini"|"openai"|"fake", "depth": "fast"|"thorough", "conversation_id": str | null}`, header `X-Provider-Key`; response `text/event-stream` with events, each `event: <type>\ndata: <json>\n\n`:
    - `tool_call` `{"name": str, "args": dict}`
    - `answer` `{"text": str, "model": str, "input_tokens": int, "output_tokens": int}`
    - `error` `{"hint": str, "detail": str}`
    - `done` `{"conversation_id": str, "new_conversation": bool}`
  - Without a usable key: no agent call; one `error` event, hint "Add your {label} API key to chat.", then `done`.

- [ ] **Step 1: Write the failing tests** (`TestClient`, `monkeypatch.setenv("CSM_COPILOT_HOSTED", "1")`, and a fake agent injected by monkeypatching `csm_copilot.api.chat.make_copilot`; parse the SSE body into `[(event, data)]`):
  - `test_streams_tool_call_then_answer`: events are exactly `["tool_call", "answer", "done"]`, answer text equals the fake's.
  - `test_hosted_ignores_server_keys`: with `ANTHROPIC_API_KEY` set in env and a saved key via `settings._write`, a request without the header yields `["error", "done"]` and the fake agent was never constructed.
  - `test_visitor_key_reaches_client_only`: header `sk-visitor-4242` → the client the fake received has `.api_key == "sk-visitor-4242"`; afterwards `"sk-visitor-4242" not in os.environ.values()`, `not settings.keys_file().exists()`, and the stored conversation's copilot has `client is None`.
  - `test_followup_keeps_context`: two posts with the returned `conversation_id` reach the same fake instance (it records both questions).
  - `test_unknown_conversation_starts_fresh`: `conversation_id="deadbeef"` → succeeds, `done.new_conversation is True`.
  - `test_rejected_key_then_recovers`: fake raises an exception with `status_code=401` → `error` hint contains "was rejected" and "Forget key"; a second post with a new key in the same conversation gets an `answer`.
  - `test_busy_limit`: patch the semaphore to 0 permits → `error` hint "Copilot is busy right now. Try again in a moment."
  - `test_store_ttl_and_cap`: `ConversationStore(ttl_s=0)` purges on `get`; with `max_items=2`, creating a third evicts the oldest.
  - `test_fake_engine_gated`: `meta.engines` has no `fake` unless `CSM_COPILOT_FAKE_ENGINE=1`; posting `provider=fake` without it → 422.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_api_chat.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** Run `copilot.ask` in a worker thread (`asyncio.to_thread`) with `on_tool_call` putting events on an `asyncio.Queue` via `loop.call_soon_threadsafe`; stream with `StreamingResponse(media_type="text/event-stream")` and header `Cache-Control: no-cache`. Before each turn set `copilot.client = build_client(provider, key)`; in `finally` set `copilot.client = None` (the three agents keep the SDK client on `self.client`; check each). On exception: `explain_error`, drop the conversation's copilot (as `app.py` does), keep the conversation id. Log exceptions with `logging.exception` but never the request headers. The `fake` provider is a class in `chat.py` that calls `on_tool_call("get_portfolio_risk", {})` and answers `"**Bottom line:** 5 accounts at risk. [T-5101]"`, registered only when `CSM_COPILOT_FAKE_ENGINE=1`.
- [ ] **Step 4: Run** `.venv/bin/pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `git add csm_copilot/api csm_copilot/errors.py tests/test_api_chat.py && git commit -m "Add streaming chat API with per-request visitor keys"`

### Task 3: Web app scaffold, design system and app shell

**Files:**
- Create: `web/` via `npm create vite@latest web -- --template react-ts`; add Tailwind v4 (`@tailwindcss/vite`), shadcn/ui (`npx shadcn@latest init`, then add `button card badge table tabs sheet dialog command input select tooltip popover separator skeleton dropdown-menu checkbox scroll-area sonner`), `react-router`, `@tanstack/react-query`, `lucide-react`, `recharts`, `react-markdown`, `remark-gfm`, `vitest`, `@fontsource-variable/inter`
- Create: `web/src/lib/api.ts`, `web/src/lib/types.ts`, `web/src/lib/format.ts`, `web/src/components/shell/{AppShell,Sidebar,TopBar,CommandPalette,ThemeToggle}.tsx`, `web/src/components/TierBadge.tsx`, `web/src/router.tsx`
- Modify: `web/vite.config.ts` (proxy `/api` → `http://127.0.0.1:8000`), `.gitignore` (`web/node_modules/`, `web/dist/`)
- Test: `web/src/lib/format.test.ts`

**Interfaces:**
- Produces:
  - `api.get<T>(path: string): Promise<T>`; hooks `useMeta()`, `usePortfolio()`, `useAccounts()`, `useAccount(slug)`, `useToday(date)`, `useExpansion()`, `useAdvocates()` (TanStack Query, `staleTime: Infinity`; the data is static)
  - TS types mirroring Task 1 shapes: `Meta`, `Portfolio`, `AccountScore`, `AccountDetail`, `DailyPlan`, `PlanTask`, `ExpansionRow`, `AdvocateRow`
  - `money(x: number): string` (`$186K`, `$1.53M`, same rule as Streamlit's `money`), `pct(x: number): string`, `shortDate(iso: string): string` (`Dec 9, 2026`)
  - `<TierBadge tier="Green"|"Yellow"|"Red" />` (colored dot + label)
  - `<AppShell>` with sidebar (Today, Portfolio, Accounts, Growth, Copilot; collapsible; drawer below `md`), top bar (page title, "Data as of Dec 8, 2026 · synthetic book" from `useMeta`, ⌘K button, "Ask Copilot" button calling `useCopilot().open()` from Task 8, theme toggle)
  - `CommandPalette`: ⌘K / Ctrl-K; groups Pages, Accounts (navigate to `/app/accounts/:slug`)

- [ ] **Step 1: Write the failing test** `format.test.ts`: `money(186000) === "$186K"`, `money(1530000) === "$1.53M"`, `shortDate("2026-12-09") === "Dec 9, 2026"`.
- [ ] **Step 2: Run** `cd web && npx vitest run`. Expected: FAIL.
- [ ] **Step 3: Implement** the scaffold, theme tokens in `web/src/index.css` (Inter, accent, tier colors as CSS variables, dark palette), `format.ts`, API hooks and the shell. Routes render placeholder pages for now; `/` renders a placeholder landing.
- [ ] **Step 4: Run** `cd web && npx vitest run && npx tsc -b && npm run build`. Expected: tests pass, no type errors, `web/dist/index.html` exists. Then run the API (`.venv/bin/uvicorn csm_copilot.api:create_app --factory --port 8000`) and `npm run dev`; open `http://localhost:5173/app/portfolio` in the browser pane: shell renders, the as-of badge shows "Dec 8, 2026", ⌘K lists 14 accounts, theme toggle works.
- [ ] **Step 5: Commit** `git add web .gitignore && git commit -m "Scaffold the React web app: design system, app shell, API client"`

### Task 4: Portfolio and Accounts list

**Files:**
- Create: `web/src/pages/PortfolioPage.tsx`, `web/src/pages/AccountsPage.tsx`, `web/src/components/KpiCard.tsx`, `web/src/components/KpiDetailSheet.tsx`, `web/src/components/charts/ArrByAccountChart.tsx`, `web/src/components/HealthBar.tsx`
- Test: `web/src/pages/accountsFilter.test.ts` (filter logic in `web/src/lib/filters.ts`)

**Interfaces:**
- Consumes: `usePortfolio()`, `useAccounts()`, `money`, `TierBadge`.
- Produces: `filterAccounts(rows: AccountScore[], f: {q?: string, stage?: string, segment?: string, tier?: string, atRisk?: boolean}): AccountScore[]`; `<HealthBar score={n} tier=…/>` (reused by Tasks 5 and 7).

- [ ] **Step 1: Write the failing test**: `filterAccounts(rows, {q: "river"})` returns only Riverbend; `{atRisk: true}` returns 5 rows; `{stage: "Implementation"}` returns Copperleaf and Lumen Ridge.
- [ ] **Step 2: Run** `cd web && npx vitest run`. Expected: FAIL.
- [ ] **Step 3: Implement.** Portfolio: five `KpiCard`s (Book ARR, ARR at risk, Accounts at risk, Renewing in 90 days, Expansion pipeline) each opening `KpiDetailSheet` (shadcn `Sheet`) with the same content as Streamlit's `show_kpi_details` for that kind; health table (sortable by any column; row click → account page; `HealthBar` in the Health column; Launch Health accounts marked with "Launch" next to the score); `ArrByAccountChart` (Recharts horizontal bars sorted by ARR, colored by tier, value labels, tooltip with tier, health and days to renewal); the method caption from the Streamlit Portfolio tab verbatim. Accounts page: search box and filters for stage, segment, tier and at risk, as a table linking to each account.
- [ ] **Step 4: Run** `cd web && npx vitest run && npx tsc -b`, then check `/app/portfolio` in the browser pane against the Streamlit numbers: Book ARR $1.53M, 5 accounts at risk; each KPI sheet opens.
- [ ] **Step 5: Commit** `git commit -am "Add Portfolio and Accounts pages"` (after `git add web/src`).

### Task 5: Account page

**Files:**
- Create: `web/src/pages/AccountPage.tsx`, `web/src/components/account/{AccountHeader,ScoreBreakdown,GrowthSummary,LaunchPlan,UsageChart,FeatureAdoptionChart,AccountTabs}.tsx`, `web/src/pages/NotFound.tsx`

**Interfaces:**
- Consumes: `useAccount(slug)` (Task 3), `HealthBar`, `TierBadge`; `useCopilot().ask(text: string)` from Task 8 (until Task 8 lands, the buttons call a stub that navigates to `/app/copilot?q=…`).

- [ ] **Step 1: Implement** the page section by section in the spec's order: header with primary action ("Prep my QBR with Copilot", or "Review this launch with Copilot" for pre-live accounts, sending the same ask texts `app.py` uses); four KPI cards (ARR + seats, Renewal + days, Health or Launch health + tier + at risk, Avg NPS + responses); upcoming meetings and commercial flags as callouts; What's working / What to watch; score breakdown (component, points / max, bar); growth and advocacy summary with "Draft the AE business case with Copilot" (live accounts with signals); launch plan milestones table (pre-live); 12-month usage line with a dashed "Seats purchased" line; feature adoption bars with a dashed 25% line; tabs Stakeholders, Support tickets, Customer feedback, Activity notes. Unknown slug → `NotFound` "No account called "{slug}"" with a link to `/app/accounts`.
- [ ] **Step 2: Verify** in the browser pane: `/app/accounts/riverbend-health` shows 92 / Green and the Nurture gate; `/app/accounts/copperleaf-retail-group` shows Launch health 35 and the milestones table; `/app/accounts/halcyon-logistics` shows 36; `/app/accounts/nope` shows the not-found page. `npx tsc -b` passes.
- [ ] **Step 3: Commit** `git add web/src && git commit -m "Add the account page"`

### Task 6: Today

**Files:**
- Create: `web/src/pages/TodayPage.tsx`, `web/src/components/today/{TaskCard,TaskTable}.tsx`, `web/src/lib/checklist.ts`
- Test: `web/src/lib/checklist.test.ts`

**Interfaces:**
- Consumes: `useToday(date)`, `api.get` for `/api/today/markdown`, `useCopilot().ask`.
- Produces: `loadDone(date: string): Set<string>`, `toggleDone(date: string, id: string): Set<string>` (localStorage key `csm-copilot:done:<date>`).

- [ ] **Step 1: Write the failing test**: toggling `D-01` twice for `2026-12-08` leaves it not done; toggling it once survives a fresh `loadDone`; a different date is independent.
- [ ] **Step 2: Run** `cd web && npx vitest run`. Expected: FAIL.
- [ ] **Step 3: Implement**: date picker (default `meta.as_of`, kept in the URL as `?date=`); heading "Your day: Tuesday, Dec 8"; the plan headline; four counts; "Must do today" `TaskCard`s (checkbox, action, linked account, category icon, why, evidence ids as citation chips from Task 8 once available, "Draft it" when `task.ask`); This week and Coming up as `TaskTable`s; "Brief me with Copilot" (same ask text as `app.py`); "Download checklist" (Markdown from the API); the `method` caption. Empty Today → "Nothing urgent today. Use the time for the This week list."
- [ ] **Step 4: Run** `npx vitest run && npx tsc -b`; check `/app/today` and `/app/today?date=2026-12-10` in the browser pane: counts match `python -m csm_copilot --today` and `--today --date 2026-12-10`.
- [ ] **Step 5: Commit** `git add web/src && git commit -m "Add the Today page"`

### Task 7: Growth

**Files:**
- Create: `web/src/pages/GrowthPage.tsx`, `web/src/components/growth/{ExpansionTable,AdvocateTable}.tsx`

- [ ] **Step 1: Implement** two sub-tabs. Expansion: three KPIs (Ready now new ARR est., After a fix new ARR est., Already in CRM), gate filter (Ready, Nurture, Not now; default Ready + Nurture), table (account link, gate badge, readiness bar, health, ARR, new ARR est., in CRM, signals, next step), the method caption and contraction risks from `app.py`. Advocate bench: table (account, health, best ask, contact, readiness, logo rights, guardrail) and its caption. The lead line "Fix before you sell, and never ask an unhappy customer for a favor." at the top.
- [ ] **Step 2: Verify** in the browser pane: Meridian Biotech is Ready, Riverbend is Nurture, figures match `python -m csm_copilot --expansion` and `--advocates`. `npx tsc -b` passes.
- [ ] **Step 3: Commit** `git add web/src && git commit -m "Add the Growth page"`

### Task 8: Copilot

**Files:**
- Create: `web/src/lib/sse.ts`, `web/src/lib/citations.ts`, `web/src/copilot/{CopilotProvider,CopilotPanel,CopilotPage,ChatThread,Message,KeyForm,CitationChip,Suggestions}.tsx`
- Modify: `web/src/router.tsx` (wrap in `CopilotProvider`; `/app/copilot` → `CopilotPage`), Tasks 5 and 6 call sites (replace the stub with `useCopilot().ask`)
- Test: `web/src/lib/sse.test.ts`, `web/src/lib/citations.test.ts`

**Interfaces:**
- Consumes: `POST /api/chat` and event types from Task 2; `GET /api/sources/{ref}?account=`; `useMeta().engines`.
- Produces:
  - `readEvents(res: Response): AsyncGenerator<ChatEvent>` with `type ChatEvent = {type: "tool_call", name: string, args: Record<string, unknown>} | {type: "answer", text: string, model: string, input_tokens: number, output_tokens: number} | {type: "error", hint: string, detail: string} | {type: "done", conversation_id: string, new_conversation: boolean}`
  - `splitCitations(text: string): Array<{kind: "text", text: string} | {kind: "cite", ref: string}>` matching `[T-1234]`, `[M-0404]`, `[note 2026-11-18]`, `[handoff CM-2]` (and comma-separated groups like `[T-5101, T-5102]` → two cites)
  - `useCopilot(): {open(): void, close(): void, ask(text: string, opts?: {accountSlug?: string}): void, isOpen: boolean}`

- [ ] **Step 1: Write the failing tests**: `readEvents` over a `Response` built from a chunked stream that splits an event across two chunks yields `tool_call`, `answer`, `done` in order; `splitCitations("Risk [T-5101] and [note 2026-11-18].")` gives text, cite `T-5101`, text, cite `note 2026-11-18`, text; `[T-5101, T-5102]` gives two cites; `[not a cite]` stays text.
- [ ] **Step 2: Run** `cd web && npx vitest run`. Expected: FAIL.
- [ ] **Step 3: Implement.** `CopilotProvider` holds one conversation (messages, `conversation_id`, engine, depth) in React state shared by the panel (shadcn `Sheet`, right side, from any app page) and `/app/copilot`. `KeyForm`: per engine, stores in `sessionStorage` `csm-copilot:key:<provider>`, shows `…last4`, "Forget key"; copy: "Chat runs on your own API key. It stays in this browser tab and is sent only with your questions. Today, Portfolio, Accounts and Growth need none." with `key_help` links. `ask()` opens the panel and sends (or, with no key, prefills the input and focuses the key form). While streaming, the assistant message shows "Pulling account data with {engine}…" and fills the "Used N data tools" list live; then the answer as Markdown (`react-markdown` + `remark-gfm`, tables styled) with citations as `CitationChip` (popover fetching `/api/sources/{ref}?account=<slug if known>`), model and token counts, Copy and Download (.md). `error` events render as an error message with the hint and a collapsible detail. `done.new_conversation` after a follow-up shows a small "Started a new conversation" note. Engine picker and depth (Fast default) in the panel header; "New conversation" resets. Suggestions: the ten `SUGGESTED` asks from `app.py`.
- [ ] **Step 4: Run** `npx vitest run && npx tsc -b`. Then with the API started with `CSM_COPILOT_FAKE_ENGINE=1`, pick the Fake engine in the browser pane, enter any key, ask a question: the tool call appears, the answer renders with a `T-5101` chip whose popover shows the ticket. Click "Prep my QBR with Copilot" on Riverbend: the panel opens with that ask.
- [ ] **Step 5: Commit** `git add web/src && git commit -m "Add Copilot: streaming chat panel, citations, visitor keys"`

### Task 9: Landing page

**Files:**
- Create: `web/src/pages/LandingPage.tsx`, `web/src/components/landing/{Hero,Problem,HowItWorks,Traps,Lifecycle,Footer}.tsx`, `web/src/config.ts` (`GITHUB_URL = "https://github.com/DivyaRajuK/csm-copilot"`, `LINKEDIN_URL = ""` rendered only when set, `AUTHOR = "Divya"`), `web/public/og.png` (1200×630, product name + tagline + a Portfolio crop; capture from the running app with Playwright and compose, or design in HTML and screenshot)
- Modify: `web/index.html` (`<title>CSM Copilot · AI account intelligence for Customer Success</title>`, meta description, `og:title`, `og:description`, `og:image` = `https://csmcopilot.online/og.png`, `og:url`, `twitter:card` = `summary_large_image`)

Link previews only need the meta tags, which live statically in `index.html`; the page body renders client-side. This satisfies the spec's "real title, description and Open Graph tags" without a prerender step.

- [ ] **Step 1: Implement** the six sections from the spec's landing outline. Hero: headline about an AI chief of staff for CSMs, the sub-line, "Open the live demo" → `/app/today`, "View on GitHub", and a real screenshot of the Portfolio page (light and dark variants chosen by theme). Traps: five cards (Riverbend, Larkspur, Halcyon, Lumen Ridge, Copperleaf) with the one-line story from the README and a link to `/app/accounts/<slug>`. How it works: the three-step pipeline with the 18-tools and three-engines facts. Lifecycle: the five stages, which model applies where. Footer: synthetic-data line, built by Divya, GitHub (and LinkedIn when set). Responsive from 375 px up; the CTA must be visible in the first viewport at 375×812.
- [ ] **Step 2: Verify** in the browser pane at desktop and with `resize_window` preset `mobile`: no horizontal scroll, CTA visible, every trap card opens the right account. `npx tsc -b` passes.
- [ ] **Step 3: Commit** `git add web && git commit -m "Add the landing page"`

### Task 10: Serve the SPA, container, CI, end-to-end, remove Streamlit

**Files:**
- Modify: `csm_copilot/api/app.py` (serve `static_dir`: `/assets` static, `/og.png` and other public files, `/` and any non-`/api` path → `index.html`; `create_app` defaults `static_dir` to `CSM_COPILOT_STATIC_DIR` env or `<repo>/web/dist` when it exists), `Dockerfile` (multi-stage: `node:22-slim` runs `npm ci && npm run build` in `web/`; Python stage copies `web/dist` to `/app/web/dist`, `CMD ["uvicorn", "csm_copilot.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]`, `EXPOSE 8000`, healthcheck on `/api/health`), `.dockerignore` (drop `web/node_modules`, `web/dist`; keep `web/`), `deploy/docker-compose.yml` (`127.0.0.1:8094:8000`), `.github/workflows/ci.yml` (add a `web` job: `npm ci`, `npx tsc -b`, `npx vitest run`, `npm run build`; container job: health on `/api/health`, then Playwright), `.github/workflows/deploy.yml` (health paths), `requirements.txt` (remove `streamlit`), `README.md` (web app section, run instructions, layout, screenshots), `deploy/README.md` (port 8000 inside, health path)
- Create: `web/e2e/smoke.spec.ts`, `web/playwright.config.ts`, `deploy/docker-compose.ci.yml` (override adding `CSM_COPILOT_FAKE_ENGINE=1`, used only by CI)
- Delete: `app.py`, `.streamlit/`, `tests/test_app.py`, `tests/test_hosted.py`, and the Streamlit tests in `tests/test_settings_and_speed.py` (`test_save_key_from_sidebar`, `test_api_error_is_explained_not_hidden`; keep the settings and depth tests)
- Test: `tests/test_api_static.py`

- [ ] **Step 1: Write the failing tests** `tests/test_api_static.py` with a temp `static_dir` holding `index.html` and `assets/app.js`: `/` → 200 HTML; `/app/accounts/riverbend-health` → 200 same HTML (deep-link fallback); `/assets/app.js` → the file; `/api/nope` → 404 JSON, not HTML. And `web/e2e/smoke.spec.ts` (against `http://127.0.0.1:8094`): landing shows "Open the live demo" and, at 375×812, `document.documentElement.scrollWidth <= 375` and the CTA is in the viewport; clicking the CTA lands on `/app/today`; `/app/portfolio` shows "$1.53M"; `/app/accounts/riverbend-health` loaded directly shows "Riverbend Health" and "92"; Copilot with the Fake engine and key `test` shows the `get_portfolio_risk` tool call and "5 accounts at risk".
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_api_static.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** the static serving, then the Dockerfile, compose, CI override and workflow changes; delete the Streamlit files and tests; update both READMEs (new screenshots of Landing, Today, Portfolio, Account and Copilot into `docs/`, replacing the Streamlit ones).
- [ ] **Step 4: Run** `.venv/bin/pytest -q` (all pass, no Streamlit imports left: `grep -rn streamlit --include=*.py .` is empty), `cd web && npx vitest run && npx tsc -b && npm run build`, and `python -m csm_copilot --health` still prints the table. Docker isn't available on this Mac, so the container and Playwright run in CI: push the branch (not `main`) and the CI run must be green.
- [ ] **Step 5: Commit** `git add -A -- csm_copilot tests web Dockerfile .dockerignore deploy .github requirements.txt README.md docs app.py .streamlit && git commit -m "Serve the React app from FastAPI in one container; remove Streamlit"`

### Task 11: Ship

- [ ] **Step 1:** Merge to `main` and push (with the owner's go-ahead). Watch the Deploy run: CI, deploy and both health checks (VPS and through Caddy via `PUBLIC_URL`) green.
- [ ] **Step 2:** On the live site, check in the browser pane: `https://csmcopilot.online/` landing, `/app/accounts/riverbend-health` loaded directly, dark mode, and a link preview (`og:image` URL returns 200).
- [ ] **Step 3:** Report the result with the run link. No commit.
