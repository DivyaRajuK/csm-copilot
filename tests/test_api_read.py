"""The read-only JSON API: every number comes from the rules-based models, unchanged."""

import pytest
from fastapi.testclient import TestClient

from csm_copilot.api import create_app
from csm_copilot.api.views import slugify


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(static_dir=None))


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_meta(client):
    m = client.get("/api/meta").json()
    assert m["as_of"] == "2026-12-08" and m["vendor"].startswith("Orbitly")
    assert [e["id"] for e in m["engines"]] == ["claude", "gemini", "openai"]


def test_portfolio_numbers(client):
    p = client.get("/api/portfolio").json()
    assert p["total_arr"] == 1_534_000 and len(p["accounts"]) == 14
    risky = {a["name"] for a in p["accounts"] if a["at_risk"]}
    assert risky == {"Copperleaf Retail Group", "Halcyon Logistics", "Willow & Finch Legal",
                     "Juniper Ridge Credit Union", "Saltwater Media"}
    assert p["kpis"]["accounts_at_risk"]["value"] == 5
    assert {a["name"] for a in p["renewing"]} == {a["name"] for a in p["accounts"] if 0 <= a["days_to_renewal"] <= 90}
    assert all(r["gate"] in {"Ready", "Nurture"} for r in p["expansion"])
    assert p["kpis"]["expansion"]["sublabel"] == "new, $78,000 in CRM"
    assert sum(r["arr"] for r in p["arr_by_segment"]) == 1_534_000
    assert [r["tier"] for r in p["arr_by_tier"]] == sorted([r["tier"] for r in p["arr_by_tier"]], key=lambda t: -next(x["arr"] for x in p["arr_by_tier"] if x["tier"] == t))
    assert sum(r["arr"] for r in p["arr_by_tier"]) == 1_534_000


def test_trap_scores(client):
    by = {a["slug"]: a for a in client.get("/api/accounts").json()["accounts"]}
    assert (by["riverbend-health"]["score"], by["riverbend-health"]["tier"]) == (92, "Green")
    assert by["halcyon-logistics"]["score"] == 36
    assert (by["sable-creek-dental-partners"]["model"], by["sable-creek-dental-partners"]["score"]) == ("Launch health", 90)


def test_slug():
    assert slugify("Willow & Finch Legal") == "willow-finch-legal"
    assert slugify("  Riverbend Health ") == "riverbend-health"


def test_account_page(client):
    a = client.get("/api/accounts/riverbend-health").json()
    assert a["account"]["name"] == "Riverbend Health" and len(a["usage_12m"]) == 12
    assert a["expansion"]["gate"] == "Nurture"
    months = [u["month"] for u in a["usage_12m"]]
    assert months == sorted(months)
    pre = client.get("/api/accounts/copperleaf-retail-group").json()
    assert pre["score"]["model"] == "Launch health" and pre["milestones"] and "expansion" not in pre


def test_account_page_derived_numbers(client):
    a = client.get("/api/accounts/riverbend-health").json()
    nps = [r["score"] for r in a["nps"]]
    assert a["avg_nps"] == round(sum(nps) / len(nps), 1)
    latest = a["usage_12m"][-1]
    by = {f["area"]: f for f in a["feature_adoption"]}
    assert set(by) == {"dashboards", "workflow_automation", "integrations", "ai_insights", "mobile"}
    assert by["dashboards"]["label"] == "Dashboards" and by["dashboards"]["month"] == latest["month"]
    assert by["dashboards"]["share"] == round(latest["dashboards_users"] / latest["monthly_active_users"], 3)
    assert [f["share"] for f in a["feature_adoption"]] == sorted((f["share"] for f in a["feature_adoption"]), reverse=True)
    comps = {c["component"]: c for c in a["components"]}
    assert comps["adoption"]["max"] == 25 and sum(c["max"] for c in a["components"]) == 100
    assert sum(c["points"] for c in a["components"]) == a["score"]["score"]
    none = client.get("/api/accounts/sable-creek-dental-partners").json()
    assert none["avg_nps"] is None or isinstance(none["avg_nps"], float)


def test_unknown_account_404(client):
    r = client.get("/api/accounts/nope")
    assert r.status_code == 404 and "riverbend-health" in r.json()["detail"]["valid"]


def test_today(client):
    t = client.get("/api/today", params={"date": "2026-12-08"}).json()
    assert t["date"] == "2026-12-08" and sum(t["counts"].values()) == len(t["tasks"])
    assert client.get("/api/today", params={"date": "not-a-date"}).status_code == 422
    md = client.get("/api/today/markdown", params={"date": "2026-12-08"})
    assert md.headers["content-type"].startswith("text/markdown") and md.text.startswith("#")


def test_growth(client):
    gates = {r["name"]: r["gate"] for r in client.get("/api/growth/expansion").json()["rows"]}
    assert gates["Meridian Biotech"] == "Ready" and gates["Riverbend Health"] == "Nurture"
    assert client.get("/api/growth/advocates").json()["rows"]


def test_growth_totals_and_bench_summary(client):
    e = client.get("/api/growth/expansion").json()
    rows = e["rows"]
    t = e["totals"]
    assert t["ready"]["new_arr"] == sum(r["est_new_arr"] for r in rows if r["gate"] == "Ready")
    assert t["ready"]["accounts"] == sum(r["gate"] == "Ready" for r in rows)
    assert t["nurture"]["new_arr"] == sum(r["est_new_arr"] for r in rows if r["gate"] == "Nurture")
    assert t["crm_arr"] == sum(r["crm_arr"] for r in rows)
    bench = {r["name"]: r for r in client.get("/api/growth/advocates").json()["rows"]}
    m = bench["Meridian Biotech"]["summary"]
    assert (m["ask"], m["contact"], m["readiness"]) == ("Case study", "Ingrid Solberg", 100)
    assert m["guardrail"].startswith("Expansion deal OPP-905 is open")
    h = bench["Halcyon Logistics"]["summary"]
    assert (h["ask"], h["contact"], h["readiness"]) == ("Not now", None, 0)
    assert h["guardrail"] == "Account is Red and at risk"


def test_sources(client):
    t = client.get("/api/sources/T-5101").json()
    assert t["kind"] == "ticket" and t["record"]["ticket_id"] == "T-5101"
    n = client.get("/api/sources/note 2026-11-04", params={"account": "halcyon-logistics"}).json()
    assert n["kind"] == "note" and n["record"]["date"] == "2026-11-04"
    assert client.get("/api/sources/M-0401").json()["kind"] == "milestone"
    h = client.get("/api/sources/handoff CM-2", params={"account": "sable-creek-dental-partners"}).json()
    assert h["kind"] == "handoff" and h["record"]["id"] == "CM-2"
    assert client.get("/api/sources/ZZ-1").status_code == 404
    # Without an account (a portfolio-wide answer), a note or handoff resolves when only one account has it.
    n = client.get("/api/sources/note 2026-10-21").json()
    assert n["record"]["date"] == "2026-10-21" and n["account"] == {"name": "Riverbend Health", "slug": "riverbend-health"}
    h = client.get("/api/sources/handoff CM-2").json()
    assert h["record"]["id"] == "CM-2" and h["account"]["slug"] == "sable-creek-dental-partners"
    assert client.get("/api/sources/note 2026-11-20").status_code == 404  # several accounts have a note that day
