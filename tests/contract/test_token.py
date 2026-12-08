"""The launch token rule (ARCHITECTURE.md §Contracts; CONTRACTS.md §Conventions, the token).

Every `/api/*` route refuses a request without the token, with a wrong one, or with a token in its query
string; the static page needs none. The routes are read from the application, so a route a later phase adds is
covered without changing these tests. Plan rows 9, 58 and 62 of specification/implementation/v0.5-testing.md.
"""

from __future__ import annotations

from tests.contract.test_shapes import assert_error

#: A body for the routes that take one; the refusal comes before it is read.
BODY = {"theme": "dark"}


def test_every_api_route_refuses_a_request_without_the_token(server):
    routes = server.routes()
    assert ("GET", "/api/settings") in routes and ("PUT", "/api/settings") in routes
    for method, path in routes:
        assert_error(server.bare.request(method, path, json=BODY), "unauthorized")
        wrong = {"Authorization": "Bearer not-this-launchs-token"}
        assert_error(server.bare.request(method, path, json=BODY, headers=wrong), "unauthorized")
    assert_error(server.bare.get("/api/no-such-route"), "unauthorized")
    assert not (server.home / ".praxora").exists()


def test_every_api_route_refuses_the_token_in_a_query_string(server):
    for method, path in server.routes():
        for query in (f"token={server.token}", f"access_token={server.token}", f"t={server.token}"):
            with_header = server.client.request(method, f"{path}?{query}", json=BODY)
            assert_error(with_header, "unauthorized")
            assert server.token not in with_header.text
            assert_error(server.bare.request(method, f"{path}?{query}", json=BODY), "unauthorized")
    assert not (server.home / ".praxora").exists()


def test_the_page_is_served_without_the_token(server):
    for path in ("/", "/index.html", "/app.js", "/style.css", "/tokens.css", "/panels/projects.js"):
        response = server.bare.get(path)
        assert response.status_code == 200, path
    assert server.bare.get("/").headers["content-type"].startswith("text/html")
    for method, path in server.routes():
        assert server.bare.request(method, path, json=BODY).status_code == 401
