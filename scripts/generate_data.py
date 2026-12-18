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
  * Copperleaf Retail     - implementation stalled: POS integration blocked on customer IT, go-live slipped
  * Sable Creek Dental    - (onboarding) sales promised an SMS integration that isn't on the roadmap
  * Lumen Ridge Insurance - (implementation) on schedule, but the exec sponsor has gone quiet and
                            the goals agreed at kickoff differ from what sales sold
  * Meridian Biotech      - strong adoption, new team asking for access
  * Kestrel Aerospace     - outgrowing its Growth plan; a quantified win that makes a case study
  * Larkspur University   - 40% of seats unused: redeploy before anyone sells more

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
    # --- Pre-go-live accounts (lifecycle add-on). No usage yet: trend is all None.
    dict(
        account_id="ACC-013", name="Sable Creek Dental Partners", industry="Healthcare (dental service organization)",
        segment="Mid-Market", arr=58_000, seats=90, plan="Growth", start="2026-12-01",
        renewal="2027-11-30", csm="You", region="US-Central", hq="Fictional, US",
        base_users=0, trend=[None] * 12, pre_live=True,
        feature_mix=dict(dashboards=0, workflow_automation=0, integrations=0, ai_insights=0, mobile=0),
        next_meeting=dict(type="Onboarding kickoff", date="2026-12-15", attendees=["C-1301", "C-1302"]),
    ),
    dict(
        account_id="ACC-014", name="Lumen Ridge Insurance", industry="Insurance (property & casualty)",
        segment="Enterprise", arr=168_000, seats=220, plan="Enterprise", start="2026-10-01",
        renewal="2027-09-30", csm="You", region="US-East", hq="Fictional, US",
        base_users=0, trend=[None] * 12, pre_live=True,
        feature_mix=dict(dashboards=0, workflow_automation=0, integrations=0, ai_insights=0, mobile=0),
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
    # Sable Creek Dental (onboarding). Note: no IT/Security contact yet.
    ("C-1301", "ACC-013", "Renee Okafor", "Chief Operating Officer", "Supporter", "Executive sponsor", "active", "2026-11-18"),
    ("C-1302", "ACC-013", "Marco Delgado", "Practice Operations Manager", "Champion", "Implementation lead", "active", "2026-12-03"),
    # Lumen Ridge Insurance (implementation)
    ("C-1401", "ACC-014", "Victor Han", "SVP, Claims", "Neutral", "Executive sponsor", "active", "2026-10-06"),
    ("C-1402", "ACC-014", "Nora Castellanos", "Director, Claims Operations", "Champion", "Implementation lead", "active", "2026-12-01"),
    ("C-1403", "ACC-014", "Ed Mbeki", "IT Integration Manager", "Supporter", "IT/Security", "active", "2026-12-01"),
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
    ("T-5455", "ACC-004", "2026-10-28", None, "P3", "Implementation", "POS export credentials not provisioned; POS integration on hold", "open", None),
    ("T-5502", "ACC-005", "2026-11-15", "2026-11-16", "P3", "Access", "Provision access for Quality team pilot (8 users)", "closed", 5),
    ("T-5605", "ACC-006", "2026-11-12", "2026-11-14", "P3", "Billing", "Asked for pricing on moving from Growth to Starter plan", "closed", 3),
    ("T-5701", "ACC-014", "2026-10-27", "2026-10-29", "P3", "Implementation", "SAML attribute mapping for claims adjuster groups", "closed", 5),
    ("T-5718", "ACC-014", "2026-11-20", "2026-11-25", "P3", "Implementation", "Claims system extract: date fields in local time", "closed", 4),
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
    ("ACC-013", "2026-11-20", "Sales handoff", "Account Executive", "Closed-won: 14 practices, 90 seats. Renee (COO) wants one view of chair utilization and no-shows across practices. Marco runs day-to-day. I told them SMS appointment reminders through their practice management system would be available in Q1."),
    ("ACC-013", "2026-12-03", "Email", "You", "Intro email with Marco. He's excited and asked when the SMS reminder integration turns on, since that's what sold Renee. Kickoff booked for 12/15 with Renee and Marco. No IT contact named yet for the practice management system connection."),
    ("ACC-014", "2026-10-06", "Kickoff", "You", "Implementation kickoff with Victor, Nora and Ed. Victor said the real priority is cutting claims cycle time by 15%, not the fraud-referral dashboards in the sales proposal. Agreed to revisit success criteria in writing; not yet done."),
    ("ACC-014", "2026-10-20", "Implementation sync", "Implementation Consultant", "SSO in progress with Ed. Nora attending. Victor sent regrets."),
    ("ACC-014", "2026-11-03", "Implementation sync", "Implementation Consultant", "SSO live (T-5701). Claims extract integration started. Victor did not attend; Nora says he's busy with year-end reserves."),
    ("ACC-014", "2026-11-17", "Implementation sync", "Implementation Consultant", "Claims integration nearly done (T-5718 fixed). Dashboards being built to the fraud-referral spec from the sales proposal. Victor absent again."),
    ("ACC-014", "2026-12-01", "Implementation sync", "You", "On schedule for 1/29 go-live. Nora asked whether the dashboards will show claims cycle time, because that's what Victor will judge it on. Current build is still the fraud-referral spec. Victor has not joined a sync since kickoff."),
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
    ("ACC-004", "2026-10-28", "Implementation sync", "Implementation Consultant", "POS integration blocked: Copperleaf IT has not provisioned the POS export credentials (T-5455). Hugo chased twice. Store rollout can't finish without POS sales data in the dashboards."),
    ("ACC-004", "2026-11-18", "Implementation sync", "You", "POS credentials still not provisioned. Copperleaf IT is in a holiday change freeze until 2027-01-06. Carla is aware but hasn't escalated to her CIO. Forecast go-live moved to 2027-02-12. Train-the-trainer planned for January."),
    ("ACC-005", "2026-11-20", "Call", "You", "Ingrid confirmed Quality team pilot (8 users) going well. Nadia Farouk (Head of Quality) wants a 35-seat rollout in Q1. Potential ~$30k expansion."),
    ("ACC-006", "2026-11-14", "Call", "You", "Jules and Mia (Finance): 20% tools budget cut for 2027. Asked about moving to Starter plan, which would drop workflow automation. Usage of automation is low (~18% of users) so they may not see value in it."),
    ("ACC-007", "2026-10-28", "QBR", "You", "Steady state. Shift-supervisor adoption strong. Rob interested in AI insights for predictive maintenance but no budget until FY27."),
    ("ACC-008", "2026-11-30", "Call", "You", "Sam noted the usual end-of-term dip. Planning spring admissions dashboards."),
    ("ACC-010", "2026-09-10", "QBR", "You", "Victor happy with grid dashboards. Has not attended last two check-ins; Kim Le is the day-to-day voice now."),
    ("ACC-011", "2026-08-12", "Call", "You", "Patrick asked what else the firm could use Orbitly for. Sent matter-profitability template. No reply since."),
    ("ACC-012", "2026-11-10", "Call", "You", "Aisha shared PO exception metrics: handling time down 52%. Open to being a reference customer."),
    ("ACC-010", "2026-12-01", "Call", "You", "Kim Le says Granite Peak closed its acquisition of Northfork Water (a small municipal water utility, ~45 analysts and operators). Kim wants Northfork on Orbitly grid dashboards next year and asked about better alerting. Victor still hasn't joined a check-in since September."),
    ("ACC-007", "2026-11-19", "Call", "You", "Erin says the second plant in Cedar Falls opens in Q2 2027 with about 60 shift supervisors and operators. Rob wants the same floor-tablet setup there. Budget for new tooling opens with FY27."),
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


# --------------------------------------------------------------------------
# Expansion and advocacy add-on.
# A fictional price book, who owns which add-on module, business units per
# account (the whitespace map), the log of past advocacy asks, and two
# per-record flags: contact willingness to advocate and logo rights.
# --------------------------------------------------------------------------
PRICE_BOOK = {
    "currency": "USD",
    "note": "Fictional Orbitly list prices for the demo. Per seat or per user, per year.",
    "plans": {
        "Starter": {"list_per_seat": 700, "limits": {"workflow_automation_users": 10, "ai_insights_users": 10},
                    "next_plan": "Growth"},
        "Growth": {"list_per_seat": 800, "limits": {"workflow_automation_users": 75, "ai_insights_users": 50},
                   "next_plan": "Enterprise"},
        "Enterprise": {"list_per_seat": 950, "limits": {}, "next_plan": None},
    },
    "modules": {
        "Workflow Automation Pro": {"per_user": 300, "feature": "workflow_automation",
                                    "keywords": ["workflow automation pro", "automate "]},
        "AI Insights Plus": {"per_user": 250, "feature": "ai_insights",
                             "keywords": ["alerting", "predictive", "ai insights for"]},
        "Frontline Mobile": {"per_user": 120, "feature": "mobile",
                             "keywords": ["floor tablet", "frontline"]},
    },
}

ENTITLEMENTS = [
    # (account, module, licensed_users)
    ("ACC-001", "Frontline Mobile", 80),
    ("ACC-002", "Workflow Automation Pro", 40),
    ("ACC-003", "AI Insights Plus", 20),
    ("ACC-005", "Workflow Automation Pro", 140),
    ("ACC-005", "AI Insights Plus", 130),
    ("ACC-008", "Frontline Mobile", 100),
    ("ACC-009", "Frontline Mobile", 30),
    ("ACC-010", "Workflow Automation Pro", 80),
    ("ACC-012", "AI Insights Plus", 40),
]

WHITESPACE = [
    # (account, business_unit, est_users, status, contact_id, source, opportunity_id)
    ("ACC-001", "Clinical operations (3 hospitals)", 210, "Using", "C-101", "", ""),
    ("ACC-001", "Revenue cycle", 40, "Interested", "C-102", "note 2026-11-25", "OPP-901"),
    ("ACC-005", "Lab operations", 200, "Using", "C-502", "", ""),
    ("ACC-005", "Quality", 35, "Piloting", "C-503", "note 2026-11-20", "OPP-905"),
    ("ACC-007", "Plant 1 floor operations", 90, "Using", "C-702", "", ""),
    ("ACC-007", "Plant 2 (Cedar Falls)", 60, "Interested", "C-701", "note 2026-11-19", ""),
    ("ACC-008", "Institutional research", 170, "Using", "C-802", "", ""),
    ("ACC-008", "Admissions", 40, "Interested", "C-801", "note 2026-11-30", ""),
    ("ACC-010", "Grid analytics", 160, "Using", "C-1002", "", ""),
    ("ACC-010", "Northfork Water (acquired)", 45, "Interested", "C-1002", "note 2026-12-01", ""),
    ("ACC-012", "Procurement", 110, "Using", "C-1201", "", ""),
    ("ACC-012", "Logistics", 25, "Not using", "", "", ""),
]

ADVOCACY = [
    # (ask_id, account, contact, ask_type, date, outcome, notes)
    ("ADV-01", "ACC-003", "C-303", "Review", "2025-11-10", "Completed", "Peer review site, 5 stars"),
    ("ADV-02", "ACC-005", "C-501", "Review", "2026-03-12", "Completed", "Peer review site, 5 stars"),
    ("ADV-03", "ACC-001", "C-101", "Reference call", "2026-05-14", "Completed", "Regional health system prospect, dashboards"),
    ("ADV-04", "ACC-005", "C-502", "Reference call", "2026-06-05", "Completed", "Pharma prospect, lab operations"),
    ("ADV-05", "ACC-012", "C-1201", "Reference call", "2026-08-20", "Completed", "Aerospace prospect, workflow automation"),
    ("ADV-06", "ACC-007", "C-701", "Case study", "2026-11-02", "Declined", "Not until the second plant is live"),
]

TASKS = [
    # Open CRM follow-ups the CSM logged after a call or email: the promises behind the activity notes.
    # (task_id, account, created, due, owner, action, source, status)
    ("TK-01", "ACC-014", "2026-10-06", "2026-10-13", "You", "Send Victor Han the revised success criteria in writing (claims cycle time -15%, not fraud-referral dashboards)", "note 2026-10-06", "Open"),
    ("TK-02", "ACC-002", "2026-11-04", "2026-11-11", "You", "Get a first meeting with interim VP Reggie Tan", "note 2026-11-04", "Open"),
    ("TK-03", "ACC-003", "2026-11-30", "2026-12-05", "You", "Send Owen Pratt the executive-level remediation plan he asked for", "note 2026-11-30", "Open"),
    ("TK-04", "ACC-001", "2026-11-18", "2026-12-08", "You", "Finish the ROI one-pager Dana wants to show CFO Gwen Halloway at the QBR", "note 2026-11-18", "Open"),
    ("TK-05", "ACC-001", "2026-12-02", "2026-12-09", "You", "Confirm the T-5101 fix path with Priya (Orbitly quarantine queue or upstream EHR fix)", "note 2026-12-02", "Open"),
    ("TK-06", "ACC-011", "2026-08-12", "2026-08-26", "You", "Follow up with Patrick Finch on the matter-profitability template", "note 2026-08-12", "Open"),
    ("TK-07", "ACC-013", "2026-12-03", "2026-12-12", "You", "Ask Renee Okafor to name an IT contact for the practice management system connection", "note 2026-12-03", "Open"),
    ("TK-08", "ACC-006", "2026-11-14", "2026-12-10", "You", "Send Jules and Mia a workflow automation value recap before they decide on the downgrade", "note 2026-11-14", "Open"),
    ("TK-09", "ACC-005", "2026-11-20", "2026-11-27", "You", "Introduce the AE to Nadia Farouk for the Quality team rollout", "note 2026-11-20", "Done"),
    ("TK-10", "ACC-004", "2026-11-18", "2026-12-15", "You", "Ask Carla Jimenez to escalate the POS credentials to her CIO before the change freeze ends", "note 2026-11-18", "Open"),
    ("TK-11", "ACC-003", "2026-12-04", "2026-12-18", "You", "Confirm the schema-change detector shipped and tell Sasha Kim", "note 2026-12-04", "Open"),
]

ADVOCATE = {  # contact -> Willing / Opted out; everyone else is "Not asked"
    "C-101": "Willing", "C-501": "Willing", "C-502": "Willing", "C-1201": "Willing",
    "C-103": "Opted out", "C-1001": "Opted out",
}

LOGO_RIGHTS = {  # account -> Yes / No / Ask legal; default "Ask legal"
    "ACC-001": "Yes", "ACC-005": "Yes", "ACC-009": "Yes", "ACC-008": "Yes",
    "ACC-007": "No", "ACC-003": "No",
}


# --------------------------------------------------------------------------
# Lifecycle add-on: onboarding and implementation.
# (account, stage, contract_signed, kickoff, baseline_go_live, forecast_go_live,
#  actual_go_live, first_value_target_days, first_value_date)
# Adoption accounts carry their historical launch dates, which gives a
# time-to-value benchmark real history.
# --------------------------------------------------------------------------
LIFECYCLE = [
    ("ACC-001", "Adoption", "2024-03-08", "2024-04-03", "2024-06-28", "2024-06-21", "2024-06-21", 60, "2024-05-20"),
    ("ACC-002", "Adoption", "2023-01-12", "2023-02-06", "2023-04-28", "2023-05-19", "2023-05-19", 60, "2023-04-10"),
    ("ACC-003", "Adoption", "2024-07-25", "2024-08-20", "2024-10-31", "2024-11-08", "2024-11-08", 60, "2024-10-15"),
    ("ACC-004", "Implementation", "2026-06-20", "2026-07-15", "2026-09-30", "2027-02-12", None, 45, "2026-09-02"),
    ("ACC-005", "Adoption", "2023-08-10", "2023-09-05", "2023-11-17", "2023-11-10", "2023-11-10", 60, "2023-10-20"),
    ("ACC-006", "Adoption", "2023-12-20", "2024-01-18", "2024-03-15", "2024-03-29", "2024-03-29", 45, "2024-03-01"),
    ("ACC-007", "Adoption", "2023-10-12", "2023-11-06", "2024-01-26", "2024-02-09", "2024-02-09", 60, "2024-01-12"),
    ("ACC-008", "Adoption", "2024-05-10", "2024-06-04", "2024-08-16", "2024-08-16", "2024-08-16", 60, "2024-07-26"),
    ("ACC-009", "Adoption", "2025-02-14", "2025-03-04", "2025-04-04", "2025-04-04", "2025-04-04", 30, "2025-03-28"),
    ("ACC-010", "Adoption", "2024-09-12", "2024-10-03", "2024-12-13", "2025-01-17", "2025-01-17", 60, "2024-12-06"),
    ("ACC-011", "Adoption", "2025-04-17", "2025-05-06", "2025-06-06", "2025-06-27", "2025-06-27", 30, "2025-06-20"),
    ("ACC-012", "Adoption", "2024-02-09", "2024-03-05", "2024-05-17", "2024-05-10", "2024-05-10", 60, "2024-04-22"),
    ("ACC-013", "Onboarding", "2026-11-20", "2026-12-15", "2027-02-26", "2027-02-26", None, 45, None),
    ("ACC-014", "Implementation", "2026-09-15", "2026-10-06", "2027-01-29", "2027-01-29", None, 60, None),
]

# (id, account, phase, name, owner_side, owner_contact, baseline_due, due, completed,
#  status, depends_on, blocker, blocked_since, is_first_value)
MILESTONES = [
    # Copperleaf: POS integration blocked on customer IT; rollout waits on it.
    ("M-0401", "ACC-004", "Onboarding", "Kickoff and success plan", "Orbitly", "You", "2026-07-15", "2026-07-15", "2026-07-15", "Done", None, None, None, 0),
    ("M-0402", "ACC-004", "Implementation", "SSO configured", "Customer", "Hugo Lindqvist", "2026-07-31", "2026-07-31", "2026-08-05", "Done", None, None, None, 0),
    ("M-0403", "ACC-004", "Implementation", "Pilot region dashboards live", "Orbitly", "Implementation Consultant", "2026-08-29", "2026-08-29", "2026-09-02", "Done", "M-0402", None, None, 1),
    ("M-0404", "ACC-004", "Implementation", "POS sales data integration", "Customer", "Copperleaf IT (no named owner)", "2026-08-15", "2027-01-16", None, "Blocked", "M-0402", "Customer IT has not provisioned POS export credentials; IT change freeze until 2027-01-06", "2026-10-28", 0),
    ("M-0405", "ACC-004", "Training", "Train-the-trainer program for regional leads", "Customer", "Carla Jimenez", "2026-09-15", "2027-01-22", None, "Not started", "M-0403", None, None, 0),
    ("M-0406", "ACC-004", "Rollout", "Rollout to all 150 store managers", "Customer", "Carla Jimenez", "2026-09-30", "2027-02-05", None, "In progress", "M-0404;M-0405", None, None, 0),
    ("M-0407", "ACC-004", "Go-live", "Go-live sign-off", "Orbitly", "You", "2026-09-30", "2027-02-12", None, "Not started", "M-0406", None, None, 0),
    # Sable Creek: nothing due yet; kickoff on 12/15.
    ("M-1301", "ACC-013", "Onboarding", "Kickoff call", "Orbitly", "You", "2026-12-15", "2026-12-15", None, "Not started", None, None, None, 0),
    ("M-1302", "ACC-013", "Onboarding", "Success criteria confirmed in writing", "Customer", "Renee Okafor", "2026-12-19", "2026-12-19", None, "Not started", "M-1301", None, None, 0),
    ("M-1303", "ACC-013", "Implementation", "Practice management system data connection", "Customer", None, "2027-01-15", "2027-01-15", None, "Not started", "M-1301", None, None, 0),
    ("M-1304", "ACC-013", "Implementation", "Chair utilization and no-show dashboards for 14 practices", "Orbitly", "Implementation Consultant", "2027-02-05", "2027-02-05", None, "Not started", "M-1303", None, None, 1),
    ("M-1305", "ACC-013", "Training", "Admin and practice manager training", "Orbitly", "Implementation Consultant", "2027-02-19", "2027-02-19", None, "Not started", "M-1304", None, None, 0),
    ("M-1306", "ACC-013", "Go-live", "Go-live sign-off", "Orbitly", "You", "2027-02-26", "2027-02-26", None, "Not started", "M-1305", None, None, 0),
    # Lumen Ridge: every milestone on time.
    ("M-1401", "ACC-014", "Onboarding", "Kickoff", "Orbitly", "You", "2026-10-06", "2026-10-06", "2026-10-06", "Done", None, None, None, 0),
    ("M-1402", "ACC-014", "Implementation", "SSO and user provisioning", "Customer", "Ed Mbeki", "2026-10-31", "2026-10-31", "2026-10-29", "Done", "M-1401", None, None, 0),
    ("M-1403", "ACC-014", "Implementation", "Claims system data integration", "Orbitly", "Implementation Consultant", "2026-11-27", "2026-11-27", "2026-11-25", "Done", "M-1402", None, None, 0),
    ("M-1404", "ACC-014", "Implementation", "Fraud-referral dashboards configured", "Orbitly", "Implementation Consultant", "2026-12-18", "2026-12-18", None, "In progress", "M-1403", None, None, 0),
    ("M-1405", "ACC-014", "Implementation", "Success metric baseline captured", "Customer", "Nora Castellanos", "2026-12-18", "2026-12-18", None, "Not started", "M-1403", None, None, 0),
    ("M-1406", "ACC-014", "Training", "Admin and adjuster lead training", "Orbitly", "Implementation Consultant", "2027-01-08", "2027-01-08", None, "Not started", "M-1404", None, None, 0),
    ("M-1407", "ACC-014", "Go-live", "UAT sign-off", "Customer", "Victor Han", "2027-01-22", "2027-01-22", None, "Not started", "M-1406", None, None, 0),
    ("M-1408", "ACC-014", "Go-live", "Go-live", "Orbitly", "You", "2027-01-29", "2027-01-29", None, "Not started", "M-1407", None, None, 1),
]

# What sales sold, as handed to CS. confirmed_at_kickoff: None = kickoff not held yet.
SALES_HANDOFF = {
    "ACC-004": {
        "account_executive": "Account Executive (Orbitly)",
        "closed_won": "2026-06-20",
        "why_they_bought": "Store operations had no shared view of sales and labor by region; managers worked from weekly spreadsheets.",
        "success_criteria": [
            {"id": "SC-1", "criterion": "All 150 store managers using regional dashboards by end of Q3 2026", "confirmed_at_kickoff": True},
            {"id": "SC-2", "criterion": "POS sales data refreshed daily in dashboards", "confirmed_at_kickoff": True},
        ],
        "use_cases": ["Regional sales and labor dashboards", "Store manager weekly review"],
        "technical_environment": "Cloud POS with nightly export; SSO via SAML; small central IT team",
        "commitments": [
            {"id": "CM-1", "commitment": "POS integration live in the first 30 days", "confirmed": True, "note": "Depends on customer IT providing export credentials."},
        ],
    },
    "ACC-013": {
        "account_executive": "Account Executive (Orbitly)",
        "closed_won": "2026-11-20",
        "why_they_bought": "14 practices with no shared view of chair utilization or no-shows; COO wants to cut no-shows before opening 3 new practices in 2027.",
        "success_criteria": [
            {"id": "SC-1", "criterion": "Chair utilization and no-show dashboards live for all 14 practices by end of February 2027", "confirmed_at_kickoff": None},
            {"id": "SC-2", "criterion": "No-show rate down from 12% to 8% within 6 months of go-live", "confirmed_at_kickoff": None},
        ],
        "use_cases": ["Practice performance dashboards", "No-show tracking", "Weekly practice manager review"],
        "technical_environment": "Cloud practice management system (fictional 'ChairSide PMS'); no named IT owner yet",
        "commitments": [
            {"id": "CM-1", "commitment": "Dashboards for all 14 practices by go-live", "confirmed": True, "note": "In the implementation plan."},
            {"id": "CM-2", "commitment": "SMS appointment reminders through the practice management system, available in Q1 2027", "confirmed": False, "note": "Not on the product roadmap. Orbitly has no SMS reminder integration planned."},
            {"id": "CM-3", "commitment": "20 hours of included training", "confirmed": True, "note": "On the order form."},
        ],
    },
    "ACC-014": {
        "account_executive": "Account Executive (Orbitly)",
        "closed_won": "2026-09-15",
        "why_they_bought": "Special investigations unit wanted faster fraud referrals from claims data.",
        "success_criteria": [
            {"id": "SC-1", "criterion": "Fraud-referral dashboards live for the special investigations unit", "confirmed_at_kickoff": False},
            {"id": "SC-2", "criterion": "Referral turnaround time down 25%", "confirmed_at_kickoff": False},
        ],
        "use_cases": ["Fraud-referral dashboards", "Claims data integration"],
        "technical_environment": "On-prem claims system with nightly extract; SSO via SAML; dedicated IT integration manager",
        "commitments": [
            {"id": "CM-1", "commitment": "Go-live by end of January 2027", "confirmed": True, "note": "In the implementation plan."},
        ],
    },
}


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
        if acct.get("pre_live"):
            continue  # not live yet: only hand-written implementation tickets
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
    write_csv(DATA_DIR / "accounts.csv", acct_fields + ["logo_rights"],
              [{**{k: a[k] for k in acct_fields}, "logo_rights": LOGO_RIGHTS.get(a["account_id"], "Ask legal")} for a in ACCOUNTS])

    usage = build_usage(rng)
    write_csv(DATA_DIR / "usage_monthly.csv", list(usage[0].keys()), usage)

    write_csv(DATA_DIR / "contacts.csv",
              ["contact_id", "account_id", "name", "title", "sentiment", "role", "status", "last_touch", "advocate"],
              [tuple("" if v is None else v for v in c) + (ADVOCATE.get(c[0], "Not asked"),) for c in CONTACTS])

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

    write_csv(DATA_DIR / "lifecycle.csv",
              ["account_id", "stage", "contract_signed", "kickoff", "baseline_go_live", "forecast_go_live",
               "actual_go_live", "first_value_target_days", "first_value_date"],
              [tuple("" if v is None else v for v in r) for r in LIFECYCLE])
    write_csv(DATA_DIR / "milestones.csv",
              ["milestone_id", "account_id", "phase", "name", "owner_side", "owner_contact", "baseline_due", "due",
               "completed", "status", "depends_on", "blocker", "blocked_since", "is_first_value"],
              [tuple("" if v is None else v for v in r) for r in MILESTONES])
    (DATA_DIR / "sales_handoff.json").write_text(json.dumps(SALES_HANDOFF, indent=2) + "\n")

    (DATA_DIR / "price_book.json").write_text(json.dumps(PRICE_BOOK, indent=2) + "\n")
    write_csv(DATA_DIR / "entitlements.csv", ["account_id", "module", "licensed_users"], ENTITLEMENTS)
    write_csv(DATA_DIR / "whitespace.csv",
              ["account_id", "business_unit", "est_users", "status", "contact_id", "source", "opportunity_id"], WHITESPACE)
    write_csv(DATA_DIR / "advocacy.csv",
              ["ask_id", "account_id", "contact_id", "ask_type", "date", "outcome", "notes"], ADVOCACY)

    write_csv(DATA_DIR / "tasks.csv",
              ["task_id", "account_id", "created", "due", "owner", "action", "source", "status"], TASKS)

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
