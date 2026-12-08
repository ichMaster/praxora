"""The rule until a project is open (CONTRACTS.md §Conventions, `no_project`; ARCHITECTURE.md §Components).

Before a project is open, every route and socket other than `GET /api/projects`, `POST /api/projects/clone`,
`POST /api/projects/open` and the settings routes answers `409 no_project`, `GET /api/project` included. The
routes are read from the application, so a route a later phase adds is held to the rule without changing this
test; the chat socket is accepted, gets one `no_project` error and is closed with 1008. Plan row 31 of
specification/implementation/v0.5-testing.md; row 32 of v0.6-testing.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route, WebSocketRoute
from starlette.testclient import TestClient
from starlette.websockets import WebSocket

from app.server import projects
from tests.contract.test_shapes import assert_error

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "specification" / "CONTRACTS.md"

#: A body for the routes that take one; the bodies' own checks are not what this test is about.
BODY = {"theme": "dark"}


def contract_exemptions() -> set[str]:
    """The routes CONTRACTS.md's `no_project` row names as answering before a project is open."""
    text = CONTRACTS.read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.strip().startswith("| `no_project` |"))
    listed, settings_routes, _ = row.partition("and the settings routes")
    assert settings_routes
    named = set(re.findall(r"`((?:GET|POST|PUT|DELETE) /api/[^`]+)`", listed))
    return named | {"GET /api/settings", "PUT /api/settings"}


def test_the_exempt_routes_are_the_contracts():
    assert projects.WITHOUT_PROJECT == contract_exemptions()


def test_routes_answer_no_project_before_a_project_is_open(server, projects_dir):
    projects_dir()
    names = {f"{method} {path}" for method, path in server.routes()}
    assert names >= projects.WITHOUT_PROJECT | {"GET /api/project"}
    for method, path in server.routes():
        response = server.client.request(method, path, json=BODY)
        if f"{method} {path}" in projects.WITHOUT_PROJECT:
            assert response.status_code != 409 or response.json()["error"]["code"] != "no_project", path
        else:
            assert_error(response, "no_project")
    assert_error(server.client.get("/api/project"), "no_project")

    assert server.open("stoa").status_code == 200
    assert server.client.get("/api/project").status_code == 200
    for method, path in server.routes():
        response = server.client.request(method, path, json=BODY)
        assert response.status_code != 409 or response.json()["error"]["code"] != "no_project", path


def test_no_project_comes_after_the_token(server):
    assert_error(server.bare.get("/api/project"), "unauthorized")
    foreign = {"Origin": "http://evil.example"}
    assert_error(server.client.get("/api/project", headers=foreign), "forbidden_origin")


def test_an_unknown_route_is_not_found_before_a_project_is_open(server):
    assert_error(server.client.get("/api/no-such-route"), "not_found")


def test_a_socket_before_a_project_is_open_gets_one_error_and_is_closed():
    """No socket exists in v0.5: the rule is checked on a small application with one, the way v0.6's chat
    socket will meet it (CONTRACTS.md §Conventions, Sockets: accepted, one `error`, closed with 1008)."""

    async def chat(socket: WebSocket) -> None:
        await socket.accept()
        await socket.send_text("served")
        await socket.close()

    async def free(_request) -> PlainTextResponse:
        return PlainTextResponse("free")

    inner = Starlette(routes=[WebSocketRoute("/ws/chat", chat), Route("/api/projects", free)])
    opened = projects.Opened()
    app = projects.NoProject(inner, routes=inner.router.routes, opened=opened)
    client = TestClient(app)

    with client.websocket_connect("/ws/chat", subprotocols=["praxora", "token"]) as socket:
        assert socket.accepted_subprotocol == "praxora"
        assert json.loads(socket.receive_text()) == {
            "type": "error",
            "code": "no_project",
            "message": socket_message(),
        }
        closed = socket.receive()
        assert closed["type"] == "websocket.close"
        assert closed["code"] == 1008
    assert client.get("/api/projects").text == "free"

    opened.root = Path("/projects/stoa")
    with client.websocket_connect("/ws/chat") as socket:
        assert socket.receive_text() == "served"


def test_the_chat_socket_before_a_project_is_open_gets_no_project(server, projects_dir, fake_sdk):
    projects_dir(repos=("stoa",))
    with server.chat() as socket:
        assert socket.session.accepted_subprotocol == "praxora"
        assert socket.receive() == {"type": "error", "code": "no_project", "message": socket_message()}
        assert socket.closed()[0] == 1008
    assert fake_sdk.clients == []
    assert server.open("stoa").status_code == 200
    with server.chat() as socket:
        assert socket.receive()["type"] == "session"


def socket_message() -> str:
    return "No project is open in this window yet; open one from the project list."
