"""The server's application (app/server/app.py): the page it serves and the headers it sends with it.

Plan row 72 of specification/implementation/v0.5-testing.md (the v0.1 review's finding 3).
"""

from __future__ import annotations

from starlette.testclient import TestClient

from app.server import settings

CSP = (
    "default-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data: blob:; "
    "style-src 'self' 'unsafe-inline'"
)


def test_the_page_is_served_with_the_csp(server):
    for path in ("/", "/index.html", "/app.js", "/style.css"):
        response = server.bare.get(path)
        assert response.status_code == 200, path
        assert response.headers["content-security-policy"] == CSP, path
        assert response.headers["x-content-type-options"] == "nosniff"
    assert "<div id=\"app\">" in server.bare.get("/").text


def test_a_refusal_carries_the_csp_too(server):
    response = server.bare.get("/api/settings")
    assert response.status_code == 401
    assert response.headers["content-security-policy"] == CSP


def test_an_internal_error_carries_the_headers_too(server, monkeypatch):
    # Code review v0.5 #5: Starlette answers an unexpected error outside the Headers middleware, so a 500
    # had no CSP, no nosniff and no no-store.
    def broken(_path):
        raise RuntimeError("a bug")

    monkeypatch.setattr(settings, "read", broken)
    quiet = TestClient(server.app, base_url=server.url, headers=server.auth(), raise_server_exceptions=False)
    with quiet as client:
        response = client.get("/api/settings")
    assert response.status_code == 500
    assert response.headers["content-security-policy"] == CSP
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_an_unknown_page_file_is_not_found(server):
    response = server.bare.get("/no-such-file.js")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_the_page_never_leaves_the_web_folder(server):
    for path in ("/../pyproject.toml", "/%2e%2e/pyproject.toml", "/..%2fpyproject.toml"):
        response = server.bare.get(path)
        assert response.status_code == 404, path
        assert "[project]" not in response.text
