"""Generate the synthetic book of business used by CSM Copilot.

Every company, person, ticket and note here is fictional. The data is
deterministic (fixed seed) so the demo and the tests are reproducible.

The vendor is "Orbitly", a made-up B2B workflow and analytics platform.
A handful of accounts carry deliberate storylines so the agent has
something real to reason about:

  * Riverbend Health      - healthy, QBR tomorrow, expansion-ready, one open integration ticket
  * Halcyon Logistics     - champion left, usage sliding, renewal in ~8 weeks
  * Juniper Ridge CU      - P1 escalations on data sync, exec detractor
  * Saltwater Media       - budget cuts, asking about a downgrade
  * Copperleaf Retail     - never fully onboarded, low seat activation
  * Meridian Biotech      - strong adoption, new team asking for access

Run:  python scripts/generate_data.py
"""

from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
AS_OF = date(2026, 12, 8)
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

FEATURES = ["dashboards", "workflow_automation", "integrations", "ai_insights", "mobile"]

# --------------------------------------------------------------------------
# Accounts. usage_trend: monthly multiplier applied to active users over the
# last few months; feature_mix: share of active users touching each feature.
# --------------------------------------------------------------------------
ACCOUNTS = [
    dict(
        account_id="ACC-001", name="Riverbend Health", industry="Healthcare (regional hospital network)",
        segment="Enterprise", arr=186_000, seats=250, plan="Enterprise", start="2024-04-01",
        renewal="2027-03-31", csm="You", region="US-Central", hq="Riverbend (fictional), US",
        base_users=205, trend=[1.00, 1.01, 1.02, 1.03, 1.03, 1.04, 1.05, 1.06, 1.08, 1.10, 1.12, 1.14],
        feature_mix=dict(dashboards=0.92, workflow_automation=0.38, integrations=0.55, ai_insights=0.41, mobile=0.30),
        next_meeting=dict(type="QBR", date="2026-12-09", attendees=["C-101", "C-102", "C-104"]),
    ),
    dict(
        account_id="ACC-002", name="Halcyon Logistics", industry="Logistics & freight",
        segment="Enterprise", arr=142_000, seats=180, plan="Enterprise", start="2023-02-01",
        renewal="2027-01-31", csm="You", region="US-East", hq="Fictional, US",
        base_users=150, trend=[1.00, 1.00, 0.99, 1.00, 0.98, 0.97, 0.96, 0.95, 0.86, 0.78, 0.70, 0.64],
        feature_mix=dict(dashboards=0.80, workflow_automation=0.22, integrations=0.40, ai_insights=0.10, mobile=0.35),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-003", name="Juniper Ridge Credit Union", industry="Financial services",
        segment="Mid-Market", arr=96_000, seats=120, plan="Growth", start="2024-08-15",
        renewal="2027-02-15", csm="You", region="US-West", hq="Fictional, US",
        base_users=98, trend=[1.00, 1.02, 1.03, 1.03, 1.02, 1.02, 1.01, 1.00, 0.99, 0.98, 0.98, 0.97],
        feature_mix=dict(dashboards=0.85, workflow_automation=0.30, integrations=0.70, ai_insights=0.15, mobile=0.12),
        next_meeting=dict(type="Escalation review", date="2026-12-11", attendees=["C-301", "C-302"]),
    ),
    dict(
        account_id="ACC-004", name="Copperleaf Retail Group", industry="Retail",
        segment="Mid-Market", arr=72_000, seats=150, plan="Growth", start="2026-07-01",
        renewal="2027-06-30", csm="You", region="US-South", hq="Fictional, US",
        base_users=30, trend=[None, None, None, None, None, None, 1.00, 1.40, 1.75, 1.90, 1.95, 2.00],
        feature_mix=dict(dashboards=0.75, workflow_automation=0.05, integrations=0.15, ai_insights=0.05, mobile=0.20),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-005", name="Meridian Biotech", industry="Life sciences",
        segment="Enterprise", arr=210_000, seats=220, plan="Enterprise", start="2023-09-01",
        renewal="2027-08-31", csm="You", region="US-East", hq="Fictional, US",
        base_users=190, trend=[1.00, 1.01, 1.02, 1.03, 1.04, 1.04, 1.05, 1.06, 1.07, 1.08, 1.09, 1.10],
        feature_mix=dict(dashboards=0.88, workflow_automation=0.62, integrations=0.66, ai_insights=0.58, mobile=0.25),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-006", name="Saltwater Media", industry="Media & publishing",
        segment="Mid-Market", arr=64_000, seats=90, plan="Growth", start="2024-01-15",
        renewal="2027-01-15", csm="You", region="US-West", hq="Fictional, US",
        base_users=70, trend=[1.00, 1.00, 0.99, 0.98, 0.97, 0.96, 0.95, 0.94, 0.92, 0.90, 0.88, 0.86],
        feature_mix=dict(dashboards=0.82, workflow_automation=0.18, integrations=0.30, ai_insights=0.20, mobile=0.40),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-007", name="Tallgrass Manufacturing", industry="Manufacturing",
        segment="Mid-Market", arr=88_000, seats=110, plan="Growth", start="2023-11-01",
        renewal="2027-04-30", csm="You", region="US-Central", hq="Fictional, US",
        base_users=88, trend=[1.00] * 12,
        feature_mix=dict(dashboards=0.86, workflow_automation=0.45, integrations=0.50, ai_insights=0.22, mobile=0.55),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-008", name="Larkspur University", industry="Higher education",
        segment="Enterprise", arr=124_000, seats=300, plan="Enterprise", start="2024-06-01",
        renewal="2027-05-31", csm="You", region="US-East", hq="Fictional, US",
        base_users=190, trend=[1.00, 1.05, 1.08, 0.80, 0.78, 1.10, 1.12, 1.10, 1.08, 1.05, 1.02, 0.92],
        feature_mix=dict(dashboards=0.78, workflow_automation=0.28, integrations=0.35, ai_insights=0.30, mobile=0.50),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-009", name="Bluefin Hospitality", industry="Hospitality",
        segment="SMB", arr=28_000, seats=40, plan="Starter", start="2025-03-01",
        renewal="2027-02-28", csm="You", region="US-South", hq="Fictional, US",
        base_users=33, trend=[1.00, 1.00, 1.01, 1.01, 1.02, 1.02, 1.03, 1.03, 1.04, 1.04, 1.05, 1.05],
        feature_mix=dict(dashboards=0.90, workflow_automation=0.20, integrations=0.10, ai_insights=0.12, mobile=0.70),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-010", name="Granite Peak Energy", industry="Energy & utilities",
        segment="Enterprise", arr=158_000, seats=200, plan="Enterprise", start="2024-10-01",
        renewal="2027-09-30", csm="You", region="US-West", hq="Fictional, US",
        base_users=150, trend=[1.00, 1.00, 1.01, 1.00, 1.01, 1.02, 1.01, 1.02, 1.03, 1.02, 1.03, 1.04],
        feature_mix=dict(dashboards=0.84, workflow_automation=0.40, integrations=0.62, ai_insights=0.33, mobile=0.18),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-011", name="Willow & Finch Legal", industry="Legal services",
        segment="SMB", arr=36_000, seats=45, plan="Starter", start="2025-05-01",
        renewal="2027-04-30", csm="You", region="US-East", hq="Fictional, US",
        base_users=30, trend=[1.00, 1.00, 0.98, 0.97, 0.97, 0.96, 0.95, 0.95, 0.94, 0.94, 0.93, 0.93],
        feature_mix=dict(dashboards=0.88, workflow_automation=0.12, integrations=0.08, ai_insights=0.25, mobile=0.15),
        next_meeting=None,
    ),
    dict(
        account_id="ACC-012", name="Kestrel Aerospace Supply", industry="Aerospace supply chain",
        segment="Mid-Market", arr=104_000, seats=130, plan="Growth", start="2024-03-01",
        renewal="2027-03-01", csm="You", region="US-West", hq="Fictional, US",
        base_users=105, trend=[1.00, 1.01, 1.01, 1.02, 1.02, 1.03, 1.03, 1.03, 1.04, 1.04, 1.05, 1.05],
        feature_mix=dict(dashboards=0.80, workflow_automation=0.52, integrations=0.58, ai_insights=0.30, mobile=0.22),
        next_meeting=None,
    ),
]

# --------------------------------------------------------------------------
# Stakeholders. All names are invented.
# --------------------------------------------------------------------------
CONTACTS = [
    # Riverbend Health
    ("C-101", "ACC-001", "Dana Whitfield", "VP, Clinical Operations", "Champion", "Executive sponsor", "active", "2026-11-18"),
    ("C-102", "ACC-001", "Marcus Ellery", "Director, Revenue Cycle", "Supporter", "Business owner", "active", "2026-11-25"),
    ("C-103", "ACC-001", "Priya Natarajan", "IT Integration Lead", "Neutral", "Technical owner", "active", "2026-12-02"),
    ("C-104", "ACC-001", "Gwen Halloway", "Chief Financial Officer", "Unknown", "Economic buyer", "new (joined 2026-10)", None),
    # Halcyon Logistics
    ("C-201", "ACC-002", "Tom Brennick", "VP, Operations", "Champion", "Executive sponsor", "departed 2026-10-03", "2026-09-22"),
    ("C-202", "ACC-002", "Alicia Moreno", "Ops Analytics Manager", "Supporter", "Day-to-day admin", "active", "2026-11-04"),
    ("C-203", "ACC-002", "Reggie Tan", "Interim VP, Operations", "Unknown", "Likely decision maker", "active (interim)", None),
    ("C-204", "ACC-002", "Lena Fischer", "Procurement Lead", "Neutral", "Procurement", "active", "2026-08-30"),
    # Juniper Ridge
    ("C-301", "ACC-003", "Owen Pratt", "COO", "Detractor", "Executive sponsor", "active", "2026-11-30"),
    ("C-302", "ACC-003", "Sasha Kim", "Data Engineering Manager", "Supporter", "Technical owner", "active", "2026-12-04"),
    ("C-303", "ACC-003", "Ben Adeyemi", "Member Experience Director", "Champion", "Business owner", "active", "2026-11-12"),
    # Copperleaf
    ("C-401", "ACC-004", "Carla Jimenez", "Director, Store Operations", "Supporter", "Executive sponsor", "active", "2026-10-20"),
    ("C-402", "ACC-004", "Hugo Lindqvist", "BI Analyst", "Neutral", "Day-to-day admin", "active", "2026-11-28"),
    # Meridian
    ("C-501", "ACC-005", "Ingrid Solberg", "SVP, R&D Operations", "Champion", "Executive sponsor", "active", "2026-11-20"),
    ("C-502", "ACC-005", "Theo Marsh", "Lab Systems Manager", "Champion", "Business owner", "active", "2026-12-01"),
    ("C-503", "ACC-005", "Nadia Farouk", "Head of Quality", "Unknown", "Prospective new team lead", "active", None),
    # Saltwater
    ("C-601", "ACC-006", "Jules Okafor", "Head of Audience Insights", "Supporter", "Executive sponsor", "active", "2026-11-14"),
    ("C-602", "ACC-006", "Mia Castellano", "Finance Director", "Neutral", "Economic buyer", "active", "2026-11-14"),
    # Tallgrass
    ("C-701", "ACC-007", "Rob Delgado", "Plant Operations Director", "Champion", "Executive sponsor", "active", "2026-10-28"),
    ("C-702", "ACC-007", "Erin Vasquez", "Continuous Improvement Lead", "Supporter", "Day-to-day admin", "active", "2026-11-19"),
    # Larkspur
    ("C-801", "ACC-008", "Dr. Helen Osei", "Associate Provost, Analytics", "Champion", "Executive sponsor", "active", "2026-10-15"),
    ("C-802", "ACC-008", "Sam Whitaker", "Institutional Research Manager", "Supporter", "Day-to-day admin", "active", "2026-11-30"),
    # Bluefin
    ("C-901", "ACC-009", "Rosa Lindgren", "General Manager", "Champion", "Owner", "active", "2026-11-05"),
    # Granite Peak
    ("C-1001", "ACC-010", "Victor Ames", "Director, Grid Analytics", "Supporter", "Executive sponsor", "active", "2026-09-10"),
    ("C-1002", "ACC-010", "Kim Le", "Analytics Engineer", "Champion", "Technical owner", "active", "2026-11-26"),
    # Willow & Finch
    ("C-1101", "ACC-011", "Patrick Finch", "Managing Partner", "Neutral", "Owner", "active", "2026-08-12"),
    # Kestrel
    ("C-1201", "ACC-012", "Aisha Rahman", "VP, Supply Chain", "Champion", "Executive sponsor", "active", "2026-11-10"),
    ("C-1202", "ACC-012", "Glen Porter", "Planning Systems Lead", "Supporter", "Day-to-day admin", "active", "2026-12-03"),
]

# --------------------------------------------------------------------------
# Hand-written tickets for storyline accounts; the rest are generated.
# (id, account, opened, closed, priority, category, subject, status, csat)
# --------------------------------------------------------------------------
STORY_TICKETS = [
    ("T-5101", "ACC-001", "2026-11-20", None, "P2", "Integrations", "EHR scheduling feed drops encounters with missing provider IDs", "open", None),
    ("T-5074", "ACC-001", "2026-10-02", "2026-10-06", "P3", "How-to", "Building a denial-rate dashboard for revenue cycle", "closed", 5),
    ("T-5060", "ACC-001", "2026-09-11", "2026-09-12", "P3", "Access", "SSO group mapping for new nursing managers", "closed", 5),
    ("T-5203", "ACC-002", "2026-11-09", "2026-11-21", "P3", "Billing", "Request for seat count and contract terms ahead of renewal", "closed", 3),
    ("T-5190", "ACC-002", "2026-10-14", "2026-10-15", "P3", "Access", "Transfer admin rights from departed VP", "closed", 4),
    ("T-5301", "ACC-003", "2026-11-03", "2026-11-10", "P1", "Data sync", "Core banking nightly sync failed; dashboards stale for member services", "closed", 2),
    ("T-5318", "ACC-003", "2026-11-17", "2026-11-19", "P1", "Data sync", "Nightly sync failed again after vendor patch", "closed", 1),
    ("T-5342", "ACC-003", "2026-12-01", None, "P1", "Data sync", "Partial sync: loan accounts missing since 11/30", "open", None),
    ("T-5345", "ACC-003", "2026-12-02", None, "P2", "Performance", "Member dashboard load times > 20s", "open", None),
    ("T-5401", "ACC-004", "2026-08-02", "2026-08-09", "P3", "Onboarding", "POS integration setup questions", "closed", 4),
    ("T-5422", "ACC-004", "2026-10-11", None, "P3", "Onboarding", "Store managers can't find their regional dashboards", "open", None),
    ("T-5502", "ACC-005", "2026-11-15", "2026-11-16", "P3", "Access", "Provision access for Quality team pilot (8 users)", "closed", 5),
    ("T-5605", "ACC-006", "2026-11-12", "2026-11-14", "P3", "Billing", "Asked for pricing on moving from Growth to Starter plan", "closed", 3),
]

NPS = [
    # (account, contact_or_role, date, score, verbatim)
    ("ACC-001", "Dana Whitfield", "2026-10-15", 9, "Orbitly is how we finally got one view of throughput across all three hospitals. Would love more automation for the revenue cycle team."),
    ("ACC-001", "Priya Natarajan", "2026-10-15", 5, "The EHR feed is fragile. Every time it hiccups my team spends a day reconciling."),
    ("ACC-001", "Nurse manager (anonymous)", "2026-10-15", 10, "The mobile census view saves me 30 minutes every shift."),
    ("ACC-002", "Alicia Moreno", "2026-10-20", 7, "Good tool, but since Tom left nobody upstairs is pushing adoption and my team is stretched."),
    ("ACC-002", "Dispatcher (anonymous)", "2026-10-20", 4, "We went back to spreadsheets for lane planning, it was faster."),
    ("ACC-003", "Owen Pratt", "2026-11-25", 2, "Two sync failures in one month directly hit our member service. We're reviewing whether this platform is reliable enough."),
    ("ACC-003", "Ben Adeyemi", "2026-11-25", 8, "When it works the member dashboards are excellent. Reliability is the issue."),
    ("ACC-004", "Carla Jimenez", "2026-11-01", 6, "Promising, but rollout to stores has been slow and managers aren't sure what to look at."),
    ("ACC-005", "Ingrid Solberg", "2026-10-10", 10, "Orbitly is core to how we run lab operations. Quality team wants in."),
    ("ACC-005", "Theo Marsh", "2026-10-10", 9, "AI insights flagged an instrument drift two weeks early. Huge."),
    ("ACC-006", "Jules Okafor", "2026-11-05", 7, "We like it, but leadership cut our tools budget 20% for next year."),
    ("ACC-007", "Rob Delgado", "2026-09-30", 8, "Solid. Shift supervisors use it daily on the floor tablets."),
    ("ACC-008", "Sam Whitaker", "2026-10-01", 8, "Great for enrollment reporting; usage dips between terms, which is expected."),
    ("ACC-009", "Rosa Lindgren", "2026-09-15", 9, "Simple, and my front desk team actually uses it."),
    ("ACC-010", "Kim Le", "2026-10-22", 8, "Integrations are strong. Would like better alerting."),
    ("ACC-011", "Patrick Finch", "2026-08-20", 6, "Fine for reports. Not sure we use enough of it to justify the cost."),
    ("ACC-012", "Aisha Rahman", "2026-11-02", 9, "Workflow automation cut our PO exception handling time in half."),
]

NOTES = [
    # (account, date, type, author, summary)
    ("ACC-001", "2026-09-10", "QBR", "You", "Q3 QBR with Dana and Marcus. Reviewed throughput dashboards across 3 hospitals; ED wait-time visibility credited with 11% reduction in boarding time (customer-reported). Marcus wants to automate denial follow-up workflows in revenue cycle; asked for a scoping session. Success plan goals reaffirmed."),
    ("ACC-001", "2026-10-21", "Email", "You", "Dana mentioned new CFO Gwen Halloway started in October and is reviewing all vendor spend ahead of FY27 budgeting. Dana offered to introduce us at the December QBR."),
    ("ACC-001", "2026-11-18", "Call", "You", "Prep call with Dana for December QBR. She wants the QBR to show measurable ROI for the CFO, and a plan for revenue cycle automation. Concerned about EHR feed reliability raised by IT."),
    ("ACC-001", "2026-11-25", "Workshop", "Solutions Engineer", "Revenue cycle automation scoping with Marcus. Identified 3 workflows (denial triage, prior-auth follow-up, write-off approvals). Estimated 40 additional seats for revenue cycle staff and Workflow Automation Pro add-on. Draft proposal ~$48k ARR uplift."),
    ("ACC-001", "2026-12-02", "Call", "Support Engineer", "Reviewed T-5101 with Priya. Root cause: upstream EHR sends encounters without provider IDs after a template change on their side. Fix options: validation rule + quarantine queue in Orbitly (ETA 2 weeks), or upstream fix by their EHR team."),
    ("ACC-002", "2026-09-22", "Call", "You", "Check-in with Tom Brennick. Discussed lane-planning automation pilot. Tom very bought in."),
    ("ACC-002", "2026-10-05", "Email", "You", "Learned Tom Brennick left Halcyon on 10/03. Alicia is acting admin. No exec sponsor identified yet."),
    ("ACC-002", "2026-11-04", "Call", "You", "Alicia says team is stretched; interim VP Reggie Tan hasn't engaged with Orbitly. Lane-planning pilot paused. Procurement asked for contract terms (T-5203). Tried to get a meeting with Reggie, no response yet."),
    ("ACC-003", "2026-11-10", "Escalation", "Support Manager", "Post-incident review for T-5301. Root cause: change in core banking vendor's export format. Hotfix deployed."),
    ("ACC-003", "2026-11-30", "Call", "You", "Owen Pratt (COO) called after second failure. Said directly they'll evaluate alternatives if reliability doesn't improve before renewal. Asked for an executive-level remediation plan. Ben still a strong supporter."),
    ("ACC-003", "2026-12-04", "Call", "Support Engineer", "Working session with Sasha on T-5342. Engineering building a schema-change detector for the connector; target release 12/18."),
    ("ACC-004", "2026-07-15", "Kickoff", "You", "Onboarding kickoff. Goal: all 150 store managers using regional dashboards by end of Q3. POS integration first."),
    ("ACC-004", "2026-10-20", "Call", "You", "Rollout behind plan: 60 of 150 managers activated. Carla's team lacks training bandwidth during holiday season. Suggested train-the-trainer program in January."),
    ("ACC-005", "2026-11-20", "Call", "You", "Ingrid confirmed Quality team pilot (8 users) going well. Nadia Farouk (Head of Quality) wants a 35-seat rollout in Q1. Potential ~$30k expansion."),
    ("ACC-006", "2026-11-14", "Call", "You", "Jules and Mia (Finance): 20% tools budget cut for 2027. Asked about moving to Starter plan, which would drop workflow automation. Usage of automation is low (~18% of users) so they may not see value in it."),
    ("ACC-007", "2026-10-28", "QBR", "You", "Steady state. Shift-supervisor adoption strong. Rob interested in AI insights for predictive maintenance but no budget until FY27."),
    ("ACC-008", "2026-11-30", "Call", "You", "Sam noted the usual end-of-term dip. Planning spring admissions dashboards."),
    ("ACC-010", "2026-09-10", "QBR", "You", "Victor happy with grid dashboards. Has not attended last two check-ins; Kim Le is the day-to-day voice now."),
    ("ACC-011", "2026-08-12", "Call", "You", "Patrick asked what else the firm could use Orbitly for. Sent matter-profitability template. No reply since."),
    ("ACC-012", "2026-11-10", "Call", "You", "Aisha shared PO exception metrics: handling time down 52%. Open to being a reference customer."),
]

SUCCESS_PLANS = {
    "ACC-001": {
        "objectives": [
            {"goal": "Single operational view across all 3 hospitals", "metric": "Throughput dashboards live at all sites", "status": "Achieved (2026-06)"},
            {"goal": "Reduce ED boarding time", "metric": "-10% vs 2025 baseline", "status": "On track: -11% customer-reported (Q3)"},
            {"goal": "Automate revenue cycle follow-up", "metric": "3 workflows live; 20% faster denial resolution", "status": "Scoped (2026-11), not started"},
            {"goal": "Reliable EHR data feed", "metric": "<1 data incident per quarter", "status": "At risk: open P2 T-5101"},
        ],
    },
    "ACC-002": {
        "objectives": [
            {"goal": "Lane-planning automation pilot", "metric": "Pilot live in 2 regions", "status": "Paused after sponsor departure"},
            {"goal": "Dispatcher adoption", "metric": "80% weekly active dispatchers", "status": "Off track (~45%)"},
        ],
    },
    "ACC-003": {
        "objectives": [
            {"goal": "Real-time member service dashboards", "metric": "Data fresh by 7am daily", "status": "Off track: 3 sync incidents in Nov"},
            {"goal": "Loan portfolio analytics", "metric": "Live by Q1 2027", "status": "Blocked by sync issues"},
        ],
    },
    "ACC-004": {
        "objectives": [
            {"goal": "Store manager activation", "metric": "150 managers active", "status": "Off track: 60 active"},
        ],
    },
    "ACC-005": {
        "objectives": [
            {"goal": "Lab ops visibility", "metric": "All labs on dashboards", "status": "Achieved"},
            {"goal": "Predictive instrument maintenance", "metric": "AI insights alerts in use", "status": "Achieved"},
            {"goal": "Expand to Quality team", "metric": "35 seats in Q1 2027", "status": "Pilot in progress"},
        ],
    },
}

OPPORTUNITIES = [
    # (id, account, type, name, arr_delta, stage, close_date)
    ("OPP-901", "ACC-001", "Expansion", "Revenue cycle automation (40 seats + Workflow Automation Pro)", 48_000, "Proposal", "2027-03-31"),
    ("OPP-902", "ACC-001", "Renewal", "FY27 renewal", 186_000, "Not started", "2027-03-31"),
    ("OPP-903", "ACC-002", "Renewal", "FY27 renewal", 142_000, "At risk", "2027-01-31"),
    ("OPP-904", "ACC-003", "Renewal", "FY27 renewal", 96_000, "At risk", "2027-02-15"),
    ("OPP-905", "ACC-005", "Expansion", "Quality team rollout (35 seats)", 30_000, "Discovery", "2027-03-15"),
    ("OPP-906", "ACC-006", "Renewal", "FY27 renewal (downgrade requested)", 64_000, "Negotiation", "2027-01-15"),
    ("OPP-907", "ACC-009", "Renewal", "FY27 renewal", 28_000, "Verbal commit", "2027-02-28"),
    ("OPP-908", "ACC-012", "Renewal", "FY27 renewal", 104_000, "Commit", "2027-03-01"),
]


def month_starts(n: int) -> list[date]:
    out = []
    y, m = AS_OF.year, AS_OF.month
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(date(y, m, 1))
    return list(reversed(out))  # oldest first, last full month = Nov 2026


def build_usage(rng: random.Random) -> list[dict]:
    rows = []
    months = month_starts(12)
    for acct in ACCOUNTS:
        for i, month in enumerate(months):
            mult = acct["trend"][i]
            if mult is None:
                continue  # not a customer yet
            active = round(acct["base_users"] * mult * rng.uniform(0.98, 1.02))
            active = min(active, acct["seats"])
            sessions = round(active * rng.uniform(14, 20) * (0.8 + acct["feature_mix"]["dashboards"] / 5))
            row = {
                "account_id": acct["account_id"],
                "month": month.isoformat()[:7],
                "seats_purchased": acct["seats"],
                "monthly_active_users": active,
                "sessions": sessions,
            }
            for f in FEATURES:
                share = acct["feature_mix"][f]
                # storyline: Halcyon automation usage collapses after champion leaves
                if acct["account_id"] == "ACC-002" and f == "workflow_automation" and i >= 8:
                    share *= 0.4
                row[f"{f}_users"] = round(active * share * rng.uniform(0.95, 1.05))
            rows.append(row)
    return rows


def build_generic_tickets(rng: random.Random) -> list[tuple]:
    subjects = [
        ("How-to", "Question about filtering a dashboard by region"),
        ("How-to", "Scheduling a weekly PDF export"),
        ("Access", "Add new users to SSO group"),
        ("Integrations", "Warehouse connector credentials rotation"),
        ("Performance", "Report slow to load on Monday mornings"),
        ("Bug", "Chart legend overlaps on small screens"),
    ]
    story = {t[1] for t in STORY_TICKETS}
    rows, n = [], 6000
    for acct in ACCOUNTS:
        k = 2 if acct["account_id"] in story else rng.randint(1, 4)
        for _ in range(k):
            n += 1
            cat, subj = rng.choice(subjects)
            opened = AS_OF - timedelta(days=rng.randint(10, 170))
            closed = opened + timedelta(days=rng.randint(0, 4))
            rows.append((f"T-{n}", acct["account_id"], opened.isoformat(), closed.isoformat(), "P3", cat, subj, "closed", rng.choice([4, 4, 5, 5, 3])))
    return rows


def write_csv(path: Path, header: list[str], rows: list) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([r[h] for h in header] if isinstance(r, dict) else r)


def main() -> None:
    rng = random.Random(SEED)
    DATA_DIR.mkdir(exist_ok=True)

    acct_fields = ["account_id", "name", "industry", "segment", "arr", "seats", "plan", "start", "renewal", "csm", "region", "hq"]
    write_csv(DATA_DIR / "accounts.csv", acct_fields, [{k: a[k] for k in acct_fields} for a in ACCOUNTS])

    usage = build_usage(rng)
    write_csv(DATA_DIR / "usage_monthly.csv", list(usage[0].keys()), usage)

    write_csv(DATA_DIR / "contacts.csv",
              ["contact_id", "account_id", "name", "title", "sentiment", "role", "status", "last_touch"],
              [tuple("" if v is None else v for v in c) for c in CONTACTS])

    tickets = STORY_TICKETS + build_generic_tickets(rng)
    write_csv(DATA_DIR / "support_tickets.csv",
              ["ticket_id", "account_id", "opened", "closed", "priority", "category", "subject", "status", "csat"],
              [tuple("" if v is None else v for v in t) for t in tickets])

    write_csv(DATA_DIR / "nps_responses.csv", ["account_id", "respondent", "date", "score", "verbatim"], NPS)
    write_csv(DATA_DIR / "opportunities.csv",
              ["opportunity_id", "account_id", "type", "name", "arr_delta", "stage", "close_date"], OPPORTUNITIES)

    with (DATA_DIR / "activity_notes.jsonl").open("w") as f:
        for acct, d, typ, author, summary in NOTES:
            f.write(json.dumps({"account_id": acct, "date": d, "type": typ, "author": author, "summary": summary}) + "\n")

    meetings = [{"account_id": a["account_id"], **a["next_meeting"]} for a in ACCOUNTS if a["next_meeting"]]
    (DATA_DIR / "success_plans.json").write_text(json.dumps(SUCCESS_PLANS, indent=2) + "\n")
    (DATA_DIR / "meta.json").write_text(json.dumps({
        "vendor": "Orbitly (fictional)",
        "as_of": AS_OF.isoformat(),
        "fiscal_note": "Fiscal year = calendar year. 'This quarter' = Q4 2026; 'next 90 days' renewals = through 2027-03-08.",
        "upcoming_meetings": meetings,
        "disclaimer": "All companies, people and figures are synthetic and generated for demonstration.",
    }, indent=2) + "\n")
    print(f"Wrote synthetic data to {DATA_DIR}")


if __name__ == "__main__":
    main()
