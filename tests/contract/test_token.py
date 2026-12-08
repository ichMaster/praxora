"""The launch token rule (ARCHITECTURE.md §Contracts; CONTRACTS.md §Conventions, the token).

Every `/api/*` route refuses a request without the token, with a wrong one, or with a token in its query
string; every socket refuses a handshake that does not offer `praxora` and this launch's token as its
subprotocols, or that carries a token in its address, with the close code 1008 before it is accepted; the
static page needs none. The routes and sockets are read from the application, so one a later phase adds is
covered without changing these tests. Plan rows 9, 58 and 62 of specification/implementation/v0.5-testing.md;
rows 19 and 34 of v0.6-testing.md.
"""

from __future__ import annotations

import pytest
from starlette.websockets import WebSocketDisconnect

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


def refused_handshake(server, path: str, *, subprotocols: list[str] | None, headers=None) -> int:
    """The close code of a socket refused before it was accepted (`WebSocketDisconnect` on connecting)."""
    url = server.socket_url(path)
    with pytest.raises(WebSocketDisconnect) as caught:
        with server.client.websocket_connect(url, subprotocols=subprotocols, headers=dict(headers or {})):
            pass
    return caught.value.code


def test_every_socket_refuses_a_handshake_without_the_token(server, projects_dir):
    projects_dir(repos=("stoa",))
    assert server.open("stoa").status_code == 200  # so a refusal is the token's, not `no_project`'s
    sockets = server.sockets()
    assert "/ws/chat" in sockets
    for path in sockets:
        for offered in (None, [], ["praxora"], ["praxora", "not-this-launchs-token"], [server.token]):
            assert refused_handshake(server, path, subprotocols=offered) == 1008, (path, offered)
        bearer = {"Authorization": f"Bearer {server.token}"}  # the HTTP header does not open a socket
        assert refused_handshake(server, path, subprotocols=["praxora"], headers=bearer) == 1008
    assert not (server.home / ".praxora").exists()


def test_every_socket_refuses_the_token_in_a_query_string(server, projects_dir):
    projects_dir(repos=("stoa",))
    assert server.open("stoa").status_code == 200
    for path in server.sockets():
        for query in (f"token={server.token}", f"access_token={server.token}", f"t={server.token}"):
            with_protocols = ["praxora", server.token]
            assert refused_handshake(server, f"{path}?{query}", subprotocols=with_protocols) == 1008
            assert refused_handshake(server, f"{path}?{query}", subprotocols=None) == 1008


def test_the_page_is_served_without_the_token(server):
    for path in ("/", "/index.html", "/app.js", "/style.css", "/tokens.css", "/panels/projects.js"):
        response = server.bare.get(path)
        assert response.status_code == 200, path
    assert server.bare.get("/").headers["content-type"].startswith("text/html")
    for method, path in server.routes():
        assert server.bare.request(method, path, json=BODY).status_code == 401
