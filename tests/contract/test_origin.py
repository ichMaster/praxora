"""The `Host` and `Origin` check (D-049; CONTRACTS.md §Conventions, the origin; ARCHITECTURE.md §Security).

Every `/api/*` route refuses a request whose `Host` is not the server's own address, or whose `Origin`, when
sent, is not its own page, with `403 forbidden_origin`, before the token is checked: a leaked token alone does
not let another site's page in; every socket refuses such a handshake with the close code 1008 before it is
accepted. Plan rows 11, 59, 60 and 76 of specification/implementation/v0.5-testing.md; row 33 of
v0.6-testing.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from starlette.websockets import WebSocketDisconnect

from tests.conftest import TEST_PORT
from tests.contract.test_shapes import assert_error, contract_codes

ROOT = Path(__file__).resolve().parents[2]

BODY = {"theme": "dark"}

FOREIGN_HOSTS = (
    "evil.example",
    f"evil.example:{TEST_PORT}",
    f"127.0.0.1:{TEST_PORT + 1}",
    f"localhost:{TEST_PORT + 1}",
    f"0.0.0.0:{TEST_PORT}",
    f"192.168.1.10:{TEST_PORT}",
)

FOREIGN_ORIGINS = (
    "http://evil.example",
    "null",
    f"http://127.0.0.1:{TEST_PORT + 1}",
    f"https://127.0.0.1:{TEST_PORT}",
    f"http://localhost:{TEST_PORT}.evil.example",
)


def test_every_api_route_refuses_another_host_or_origin_with_the_token(server):
    for method, path in server.routes():
        for host in FOREIGN_HOSTS:
            response = server.client.request(method, path, json=BODY, headers={"Host": host})
            assert_error(response, "forbidden_origin")
        for origin in FOREIGN_ORIGINS:
            response = server.client.request(method, path, json=BODY, headers={"Origin": origin})
            assert_error(response, "forbidden_origin")
    assert not (server.home / ".praxora").exists()


def test_another_origin_is_refused_before_the_token_check(server):
    for method, path in server.routes():
        other_host = {"Host": "evil.example"}
        assert_error(server.bare.request(method, path, json=BODY, headers=other_host), "forbidden_origin")
        foreign = {"Origin": "http://evil.example"}
        assert_error(server.bare.request(method, path, json=BODY, headers=foreign), "forbidden_origin")
        query = f"{path}?token={server.token}"
        assert_error(server.bare.request(method, query, json=BODY, headers=foreign), "forbidden_origin")


def test_the_servers_own_host_and_origin_are_accepted(server):
    for name in ("127.0.0.1", "localhost"):
        own = {"Host": f"{name}:{server.port}", "Origin": f"http://{name}:{server.port}"}
        assert server.client.get("/api/settings", headers=own).status_code == 200
        assert server.client.put("/api/settings", json=BODY, headers=own).status_code == 200
        assert server.client.get("/api/settings", headers={"Host": own["Host"]}).status_code == 200
        for method, path in server.routes():
            response = server.client.request(method, path, json=BODY, headers=own)
            assert response.status_code not in (401, 403), (method, path, response.text)


def test_every_socket_refuses_another_host_or_origin(server, projects_dir):
    projects_dir(repos=("stoa",))
    assert server.open("stoa").status_code == 200  # so a refusal is the origin's, not `no_project`'s
    protocols = ["praxora", server.token]
    sockets = server.sockets()
    assert "/ws/chat" in sockets
    for path in sockets:
        url = server.socket_url(path)
        foreign = [{"Host": host} for host in FOREIGN_HOSTS] + [{"Origin": o} for o in FOREIGN_ORIGINS]
        for headers in foreign:
            with pytest.raises(WebSocketDisconnect) as caught:
                with server.client.websocket_connect(url, subprotocols=protocols, headers=headers):
                    pass
            assert caught.value.code == 1008, (path, headers)
        own = {"Host": f"127.0.0.1:{server.port}", "Origin": f"http://127.0.0.1:{server.port}"}
        with server.client.websocket_connect(url, subprotocols=protocols, headers=own) as socket:
            assert socket.accepted_subprotocol == "praxora"
            assert json.loads(socket.receive_text())["type"] == "session"


def test_forbidden_origin_matches_its_contract(server):
    assert contract_codes()["forbidden_origin"] == 403
    response = server.client.get("/api/settings", headers={"Origin": "http://evil.example"})
    assert_error(response, "forbidden_origin")
    assert response.status_code == 403
    conventions = (ROOT / "specification" / "CONTRACTS.md").read_text(encoding="utf-8")
    assert "**The origin** (v0.5, D-049)" in conventions
