"""The built web app is served by the same FastAPI process, with deep links falling back to index.html."""

import pytest
from fastapi.testclient import TestClient

from csm_copilot.api import create_app

INDEX = "<!doctype html><title>CSM Copilot</title><div id=root></div>"


@pytest.fixture()
def client(tmp_path):
    (tmp_path / "index.html").write_text(INDEX)
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('hi')")
    (tmp_path / "og.png").write_bytes(b"\x89PNG fake")
    return TestClient(create_app(static_dir=tmp_path))


def test_root_serves_the_app(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert r.text == INDEX


def test_deep_link_falls_back_to_the_app(client):
    r = client.get("/app/accounts/riverbend-health")
    assert r.status_code == 200
    assert r.text == INDEX


def test_assets_and_public_files_are_served(client):
    assert client.get("/assets/app.js").text == "console.log('hi')"
    assert client.get("/og.png").content == b"\x89PNG fake"


def test_unknown_api_path_is_json_404_not_html(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/json")


def test_missing_asset_is_404_not_the_app(client):
    assert client.get("/assets/missing.js").status_code == 404


def test_api_still_answers(client):
    assert client.get("/api/health").json() == {"status": "ok"}
