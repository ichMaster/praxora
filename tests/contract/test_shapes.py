"""The shapes of the routes and of the error body (specification/CONTRACTS.md §Conventions, §HTTP routes).

Plan rows 51 and 52 of specification/implementation/v0.5-testing.md; PRAX-018 adds the projects routes'.
"""

from __future__ import annotations

import re
from pathlib import Path

from starlette.testclient import TestClient

from app.server import errors, settings

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "specification" / "CONTRACTS.md"


def contract_codes() -> dict[str, int]:
    """The error codes of CONTRACTS.md §Conventions, each with its HTTP status."""
    text = CONTRACTS.read_text(encoding="utf-8")
    table = text.split("| Code | HTTP | When |", 1)[1].split("\n\n", 1)[0]
    return {code: int(status) for code, status in re.findall(r"^\s*\| `(\w+)` \| (\d{3}) \|", table, re.M)}


def assert_error(response, code: str) -> None:
    """The response is the error `code`: its status from the contract, and exactly the error body."""
    assert response.status_code == contract_codes()[code], (code, response.status_code, response.text)
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"].strip()


def test_the_error_codes_are_the_contracts():
    assert errors.STATUS == contract_codes()


def test_settings_match_their_contract(server):
    shown = server.client.get("/api/settings")
    assert shown.status_code == 200
    assert shown.json() == {"theme": "system"}
    for theme in ("light", "dark", "system"):
        kept = server.client.put("/api/settings", json={"theme": theme})
        assert kept.status_code == 200
        assert kept.json() == {"theme": theme}
        assert server.client.get("/api/settings").json() == {"theme": theme}
    assert set(settings.THEMES) == {"system", "light", "dark"}


def test_errors_have_the_error_body(server, monkeypatch):
    assert_error(server.bare.get("/api/settings"), "unauthorized")
    assert_error(server.client.get("/api/settings", headers={"Host": "evil.example"}), "forbidden_origin")
    assert_error(server.client.put("/api/settings", json={"theme": "purple"}), "bad_request")
    assert_error(server.client.post("/api/settings", json={}), "bad_request")
    assert_error(server.client.get("/api/no-such-route"), "not_found")

    def broken(_path):
        raise RuntimeError("a bug")

    monkeypatch.setattr(settings, "read", broken)
    quiet = TestClient(server.app, base_url=server.url, headers=server.auth(), raise_server_exceptions=False)
    with quiet as client:
        response = client.get("/api/settings")
    assert_error(response, "internal")
    assert "a bug" not in response.text
