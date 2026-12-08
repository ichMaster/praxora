"""The shapes of the routes and of the error body (specification/CONTRACTS.md §Conventions, §HTTP routes).

Plan rows 51 and 52 of specification/implementation/v0.5-testing.md; PRAX-018 adds the projects routes';
row 36 of v0.6-testing.md the size limit of a request body.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from starlette.testclient import TestClient

from app.server import errors, limits, settings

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


# ── The projects routes (PRAX-018) ───────────────────────────────────────────────────────────────────

PROJECT_KEYS = {"name", "root", "branch", "head", "environment"}


def assert_project(body: dict, name: str, root: Path) -> None:
    """The `GET /api/project` object: exactly its keys, each of its type."""
    assert set(body) == PROJECT_KEYS
    assert body["name"] == name
    assert body["root"] == str(root) and Path(body["root"]).is_absolute()
    assert body["branch"] is None or isinstance(body["branch"], str)
    assert body["head"] is None or re.fullmatch(r"[0-9a-f]{40}", body["head"])
    assert body["environment"] is None


def test_get_projects_matches_its_contract(server, projects_dir):
    missing = server.client.get("/api/projects")
    assert missing.status_code == 200
    assert missing.json() == {
        "projects_dir": str(server.projects_dir),
        "exists": False,
        "environment": None,
        "open": None,
        "projects": [],
    }
    root = projects_dir(repos=("stoa", "lumi"), detached=("lumi",))
    shown = server.client.get("/api/projects").json()
    assert set(shown) == {"projects_dir", "exists", "environment", "open", "projects"}
    assert shown["projects_dir"] == str(root) and Path(shown["projects_dir"]).is_absolute()
    assert shown["exists"] is True
    assert shown["environment"] is None
    assert shown["open"] is None
    assert shown["projects"] == [{"name": "lumi", "branch": None}, {"name": "stoa", "branch": "main"}]
    server.open("stoa")
    assert server.client.get("/api/projects").json()["open"] == "stoa"


def test_clone_matches_its_contract(server, projects_dir, github_remote):
    projects_dir()
    clone = "/api/projects/clone"
    created = server.client.post(clone, json={"url": github_remote.https})
    assert created.status_code == 201
    assert created.json() == {"name": "sample", "branch": "main"}
    assert_error(server.client.post(clone, json={"url": github_remote.https}), "exists")
    assert_error(server.client.post(clone, json={"url": "https://gitlab.com/a/b"}), "bad_request")
    assert_error(server.client.post(clone, json={"url": "-u"}), "bad_request")
    assert_error(server.client.post(clone, json={}), "bad_request")
    assert_error(server.client.post(clone, content=b"not json"), "bad_request")
    failed = server.client.post(clone, json={"url": github_remote.missing})
    assert_error(failed, "git_failed")
    assert "no-such-repository" in failed.json()["error"]["message"]


def test_open_matches_its_contract(server, projects_dir):
    root = projects_dir(repos=("stoa", "kiln"))
    assert_error(server.open("lumi"), "not_found")
    assert_error(server.client.post("/api/projects/open", json={}), "bad_request")
    not_a_flag = {"name": "stoa", "confirm": "yes"}
    assert_error(server.client.post("/api/projects/open", json=not_a_flag), "bad_request")
    opened = server.open("stoa")
    assert opened.status_code == 200
    assert_project(opened.json(), "stoa", root / "stoa")
    assert opened.json() == server.client.get("/api/project").json()
    assert_error(server.open("kiln"), "project_open")
    assert_error(server.open("kiln", confirm=True), "project_open")


def test_get_project_matches_its_contract(server, projects_dir):
    root = projects_dir(repos=("stoa",))
    assert_error(server.client.get("/api/project"), "no_project")
    server.open("stoa")
    shown = server.client.get("/api/project")
    assert shown.status_code == 200
    assert_project(shown.json(), "stoa", root / "stoa")
    assert shown.json()["branch"] == "main"
    assert shown.json()["head"] is not None


def padded(body: dict, size: int) -> bytes:
    """`body` as JSON, padded with spaces to exactly `size` bytes: still valid JSON."""
    text = json.dumps(body).encode()
    assert len(text) <= size
    return text + b" " * (size - len(text))


def test_a_request_body_over_the_limit_is_refused_before_it_is_parsed(server, projects_dir):
    conventions = " ".join(CONTRACTS.read_text(encoding="utf-8").split())
    rule = "**The size limit** (v0.6; code review v0.5 #9). A JSON request body or a socket message over"
    assert f"{rule} 1 MiB" in conventions
    assert limits.LIMIT == 1_048_576 == 1 << 20
    assert contract_codes()["too_large"] == 413
    projects_dir(repos=("stoa",))
    routes = {
        ("PUT", "/api/settings"): {"theme": "dark"},
        ("POST", "/api/projects/open"): {"name": "stoa"},
        ("POST", "/api/projects/clone"): {"url": "https://github.com/a/b"},
    }
    json_type = {"Content-Type": "application/json"}
    for (method, path), body in routes.items():
        over = padded(body, limits.LIMIT + 1)
        assert_error(server.client.request(method, path, content=over, headers=json_type), "too_large")
        not_json = b"{" * (limits.LIMIT + 1)  # refused for its size, never parsed into bad_request
        assert_error(server.client.request(method, path, content=not_json, headers=json_type), "too_large")
        chunked = iter([b" " * limits.LIMIT, padded(body, 1 << 10)])  # no Content-Length: read to the limit
        assert_error(server.client.request(method, path, content=chunked, headers=json_type), "too_large")
    assert not (server.home / ".praxora").exists()
    assert server.client.get("/api/projects").json()["open"] is None
    at_limit = padded({"theme": "dark"}, limits.LIMIT)
    at = server.client.put("/api/settings", content=at_limit, headers=json_type)
    assert at.status_code == 200 and at.json() == {"theme": "dark"}
    opened = server.client.post("/api/projects/open", content=padded({"name": "stoa"}, limits.LIMIT))
    assert opened.status_code == 200
