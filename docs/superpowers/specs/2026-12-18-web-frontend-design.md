# csmcopilot.online: from Streamlit demo to product-grade web app

Date: 2026-12-18 · Status: approved in conversation (approach and design), landing page added at the owner's request.

## Intent

csmcopilot.online is how hiring managers and CS leaders meet this work. Today it is a
Streamlit app: one page of tabs, generic grids, no link to an account. It reads as a
proof of concept, and that undersells the thinking in it (the health model, the traps,
the guardrails, the agent).

The goal: someone who lands on the site understands the idea in under a minute, opens
a live demo that feels like a real customer success platform, and comes away with a
view of the author's CS and product judgment.

## Who it's for

- **Primary:** hiring managers and CS leaders. They arrive from a resume, LinkedIn or a
  shared link, often with a few minutes, sometimes on a phone. Most will not have an API
  key handy, so everything except chat must work without one.
- **Secondary:** CSMs and engineers curious how it's built (links to GitHub).

## Goals

1. A landing page that explains the product and the thinking, and leads into the demo.
2. The five existing areas rebuilt as a real app: Today, Portfolio, Accounts (each with its
   own URL), Growth, Copilot.
3. Copilot that shows its work: tool calls stream in live, answers render as clean
   Markdown with citation chips you can inspect.
4. Same numbers as today. The scoring, growth, daily-plan and agent code in `csm_copilot`
   is reused unchanged; the CLI keeps working.
5. Same deploy: one container behind the existing Caddy, shipped by the existing
   GitHub Actions pipeline on push to `main`.

## Non-goals

- Token-by-token streaming of the answer text (the three agent loops return whole
  answers; changing them is separate work). Tool calls stream; the answer arrives whole.
- Accounts, login, saved history, multi-tenant data, or editing the book of business.
- Analytics or tracking scripts.
- A mobile-first app. The landing page is fully responsive; the app is built for
  desktop, works on a tablet, and stays usable on a phone (sidebar collapses).

## Anti-goals (would be a failure even if it works)

- Looking like a template or a generic AI dashboard. It should look designed.
- Anything on the landing page that reads as a real customer claim: no fake logos,
  testimonials or usage numbers. The data is synthetic and the page says so.
- A visitor's API key ever being stored on the server, logged, or used for anyone else.
- Numbers that differ from the rules-based models (the UI must not recompute scores).

## Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| **React + TypeScript SPA (Vite), Tailwind + shadcn/ui, Recharts; FastAPI backend wrapping `csm_copilot`; one container** | Two languages in the repo, a Node build step | **Chosen.** Full design control, the stack a hiring manager expects to see, reuses all Python logic, keeps the one-container deploy |
| Next.js app with API routes calling a Python service | SSR/SEO for the landing page | Two runtimes and two services on the VPS for a landing page that a static prerender covers |
| Python UI frameworks (Reflex, NiceGUI, a re-styled Streamlit) | Stays in one language | Still looks and behaves like a Python-generated UI; doesn't fix the "POC" read |

## Design

### Visual direction

Modern B2B SaaS, in the spirit of Linear or Vitally: calm, light by default with a dark
mode, generous whitespace, Inter for text, tabular numbers in tables. One accent (the
existing blue `#257de0`). Green / amber / red are reserved for health status and always
come with a text label. Charts follow the dataviz skill's palette and mark rules.

### Site map

```
/                      Landing page
/app                   -> redirects to /app/today
/app/today             Today: the ranked to-do list
/app/portfolio         Portfolio: KPIs, health table, ARR by account
/app/accounts          Accounts: searchable list
/app/accounts/:slug    One account (e.g. /app/accounts/riverbend-health)
/app/growth            Growth: expansion pipeline and advocate bench (sub-tabs)
/app/copilot           Copilot full-page chat (same conversation as the panel)
```

### Landing page (`/`)

Owner asked for it; content is the builder's call within this outline:

1. **Hero.** One line on what it is (an AI chief of staff for Customer Success Managers),
   one line on what it does, a primary button "Open the live demo" (to `/app/today`) and a
   secondary "View on GitHub". A product screenshot or a live-looking crop of the Portfolio.
2. **The problem.** CSMs stitch five systems together before every QBR and forecast call;
   the judgment is the valuable part.
3. **How it works.** Data → rules-based health (computed in code, deterministic) →
   an agent on Claude, Gemini or OpenAI that reasons over 18 read-only tools and cites
   every claim.
4. **Where the score is wrong on purpose.** The traps, each a card linking into that
   account in the demo: Riverbend (Green, not safe), Larkspur (Yellow, just the term
   break), Halcyon (champion left), Lumen Ridge (on time, off track), Copperleaf (who to
   escalate to). This is the CS judgment hiring managers should see.
5. **The whole lifecycle.** Onboarding → implementation → adoption → expansion and
   advocacy → renewal, and which model applies where.
6. **Footer.** "All companies, people and numbers are synthetic." Built by Divya, links to
   GitHub (LinkedIn link left as a config value to fill in).

Prerendered at build time with real `<title>`, description and Open Graph tags plus an
OG image, so a shared link previews well.

### App shell

- Left sidebar: product mark, Today, Portfolio, Accounts, Growth, Copilot; collapses to
  icons, and to a drawer on small screens.
- Top bar: page title, a "Data as of Dec 8, 2026 · synthetic book" badge, ⌘K search,
  "Ask Copilot" button, theme toggle.
- ⌘K command palette: jump to any account or page, or send a suggested question to Copilot.

### Pages (content carried over from the Streamlit views)

- **Today.** Date picker (defaults to the data's as-of date). Headline, four counts
  (Today, This week, Coming up, ARR behind today's list). "Must do today" as a checklist
  of cards: action, account (linked), why, evidence ids, "Draft it" (sends the item's
  ready-made ask to Copilot). This week and Coming up as tables. "Brief me with Copilot".
  Download as Markdown checklist. Checkbox state is local to the browser.
- **Portfolio.** Five KPI cards (Book ARR, ARR at risk, Accounts at risk, Renewing in 90
  days, Expansion pipeline), each opening a detail sheet with the same content as today.
  Health table (sortable; rows link to the account). "Where the ARR sits" bar chart colored
  by tier. Method note on the health and Launch Health weights.
- **Accounts.** List with search and filters (stage, segment, tier, at risk).
- **Account page.** Header (name, industry, segment, plan, stage) with the primary action
  ("Prep my QBR" or, before go-live, "Review this launch"). Four KPI cards. Upcoming
  meetings and commercial flags. What's working / what to watch. Score breakdown by
  component. Growth and advocacy summary with "Draft the AE business case" (live accounts).
  Launch plan milestones (pre-live accounts). Usage over 12 months with the seats line;
  feature adoption with the 25% line. Tabs: Stakeholders, Support tickets, Customer
  feedback, Activity notes.
- **Growth.** Expansion pipeline (three KPIs, gate filter, table, method note, contraction
  risks) and Advocate bench (table, guardrail note).
- **Copilot.**
  - A slide-over panel available on every app page, plus a full page at `/app/copilot`;
    both show the same conversation.
  - Opened from an account page, the input is prefilled with that account's ask.
  - Engine picker (Claude, Gemini, ChatGPT) and answer depth (Fast, Thorough).
  - Suggested questions when the conversation is empty.
  - Each answer shows a collapsible "Used N data tools" list that fills in live while the
    agent works, then the answer as Markdown, token counts, copy and download buttons.
  - Citation ids in answers (`[T-5101]`, `[M-0404]`, `[note 2026-11-18]`, `[handoff CM-2]`)
    render as chips; hovering or tapping one shows the cited record.
  - Without a key, the panel explains that chat runs on the visitor's own key, links to
    where to get one, and points to the pages that work without one.

### API keys (hosted mode)

Same guarantees as the current hosted mode, now enforced in the API:

- The key is kept in the browser's `sessionStorage` (gone when the tab closes) and sent
  with each chat request in a header. The server uses it to build the API client for that
  request only. It is never written to disk, logged, put in the process environment, or
  kept after the request finishes.
- With `CSM_COPILOT_HOSTED=1` the server never falls back to an environment or saved key.
  Without it (local use), it falls back to them as the CLI does.
- "Forget key" clears it from the browser.

### Backend (FastAPI, in the `csm_copilot` package)

Read-only JSON endpoints over the existing functions, plus chat:

- `GET /api/meta` (as-of date, vendor, disclaimer, engines available)
- `GET /api/portfolio` (scored accounts, KPI figures, KPI detail lists)
- `GET /api/accounts`, `GET /api/accounts/{slug}` (everything the account page shows)
- `GET /api/today?date=YYYY-MM-DD`, `GET /api/today/markdown?date=`
- `GET /api/growth/expansion`, `GET /api/growth/advocates`
- `GET /api/sources/{ref}` (resolve a citation id to its record)
- `POST /api/chat` → Server-Sent Events: `tool_call`, then `answer` (text, model, token
  counts) or `error` (the same readable explanations the app gives today), then `done`.
  The body carries the message, engine, depth and an optional conversation id.
- `GET /api/health` for the container and deploy checks.

Conversations live in server memory keyed by a random (unguessable) id, expire after an
hour idle, and are capped in number. No endpoint returns a stored conversation; the browser
keeps the transcript it displays. A small cap on chats running at once (about 8) protects
the shared VPS; past it, chat returns a clear "busy, try again in a moment" error.
*(Builder's-check call.)* Each agent's API client is built per request from the visitor's key
and dropped when the request ends, so a stored conversation holds no key. The agent runs
in a worker thread; its `on_tool_call` callback feeds the event stream.

The built frontend is served by the same FastAPI app (static files, with SPA fallback to
`index.html` for `/app/*`, and the prerendered landing page at `/`).

### Repo, build and deploy

- `web/`: the Vite + React + TypeScript app (pnpm or npm; builder's call).
- `csm_copilot/api.py` (or an `api/` subpackage): the FastAPI app.
- Removed: `app.py`, `.streamlit/`, Streamlit from `requirements.txt` (along with `altair`
  and `pandas`, which only the Streamlit app used). Added: `fastapi`, `uvicorn`.
- Dockerfile becomes multi-stage: Node builds `web/`, the Python stage serves API and
  static files with uvicorn on port 8000. Compose maps `127.0.0.1:8094:8000`, so Caddy
  is untouched. Health checks move from `/_stcore/health` to `/api/health` in the
  Dockerfile, compose, CI and deploy workflow.
- Local dev: `uvicorn` for the API and `vite` with a proxy to it.

### Testing

- pytest for the API: every endpoint returns the numbers the models compute, the trap
  accounts come out as documented, and the key guarantees (hosted mode ignores server
  keys; a visitor key never touches disk or the environment; one visitor's conversation
  can't be read with another's id or used without a key). The existing Streamlit tests
  (`test_app.py`, `test_hosted.py`, and the Streamlit parts of
  `test_settings_and_speed.py`) are replaced by these.
- Frontend: TypeScript type-check and lint in CI; a few component tests for the parts with
  logic (citation parsing, the event-stream reader).
- End-to-end: a Playwright smoke test in the CI container job against the built image.
  Landing page loads, "Open the live demo" works, Portfolio shows $1.53M, an account page
  renders, and chat with a fake engine streams a tool call and an answer. The fake engine
  is a test-only provider switched on by an environment variable set only in CI; it is
  never listed by `/api/meta` otherwise, and the production compose file never sets it.
  *(Builder's-check call.)*

## Left to the builder

Component structure, state management (React Query for server data is the expected
default), routing library, exact copy on the landing page within the outline above, the
OG image, icon set (lucide, which shadcn uses), and fresh README screenshots.
