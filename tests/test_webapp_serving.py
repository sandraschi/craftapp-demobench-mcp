"""Serving the built webapp from the package (release bundle) and the open_ui operation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from democraft_mcp.api import create_app, web_dir
from democraft_mcp.server import craft


def _site(base):
    site = base / "site"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<html>demobench</html>", encoding="utf-8")
    (site / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (base / "secret.txt").write_text("outside", encoding="utf-8")
    return site


def test_without_a_webapp_unknown_paths_stay_404(monkeypatch):
    monkeypatch.setattr("democraft_mcp.api.web_dir", lambda: None)
    assert TestClient(create_app()).get("/craft/cad").status_code == 404


def test_webapp_is_served_with_spa_fallback(monkeypatch, tmp_path):
    site = _site(tmp_path)
    monkeypatch.setenv("DEMOCRAFT_WEB", str(site))
    assert web_dir() == site.resolve()
    client = TestClient(create_app())
    assert "demobench" in client.get("/").text
    assert "demobench" in client.get("/craft/cad").text  # deep link falls back to index.html
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/health").headers["content-type"].startswith("application/json")
    assert client.get("/api/does-not-exist").status_code == 404


def test_webapp_never_serves_files_outside_its_folder(monkeypatch, tmp_path):
    site = _site(tmp_path)
    monkeypatch.setenv("DEMOCRAFT_WEB", str(site))
    client = TestClient(create_app())
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"):
        assert "outside" not in client.get(path).text


def test_open_ui_says_so_when_there_is_no_webapp(monkeypatch):
    monkeypatch.setattr("democraft_mcp.api.web_dir", lambda: None)
    res = craft(operation="open_ui")
    assert res["success"] is False and res["error_type"] == "no_webapp"
