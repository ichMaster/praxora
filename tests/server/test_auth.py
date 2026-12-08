"""The launch token and the `Host` and `Origin` check (app/server/auth.py), over plain headers: no server.

Plan rows 14–21 of specification/implementation/v0.5-testing.md. No socket exists before v0.6, so the socket's
checks are tested here, on the check function every socket will go through.
"""

from __future__ import annotations

import pytest

from app.server import auth

TOKEN = "launch-token-of-this-test-0123456789"
PORT = 50123
HOST = f"127.0.0.1:{PORT}"


def request(**headers: str) -> dict[str, str]:
    return {"host": HOST, **{name.replace("_", "-"): value for name, value in headers.items()}}


def code(refusal: object) -> str | None:
    return None if refusal is None else refusal.code  # type: ignore[attr-defined]


def test_the_token_in_the_authorization_header_is_accepted():
    assert auth.check_request(request(authorization=f"Bearer {TOKEN}"), "", TOKEN, PORT) is None
    assert auth.check_request(request(authorization=f"bearer  {TOKEN} "), "", TOKEN, PORT) is None


def test_the_token_in_the_websocket_subprotocol_is_accepted():
    headers = request(sec_websocket_protocol=f"praxora, {TOKEN}")
    assert auth.check_socket(headers, "", TOKEN, PORT) is None
    assert auth.check_socket(request(sec_websocket_protocol=f"{TOKEN},praxora"), "", TOKEN, PORT) is None
    assert auth.SUBPROTOCOL == "praxora"


@pytest.mark.parametrize(
    "headers",
    [
        request(),
        request(authorization=""),
        request(authorization=f"Basic {TOKEN}"),
        request(authorization=TOKEN),
        request(authorization="Bearer "),
        request(authorization="Bearer not-the-token"),
        request(authorization=f"Bearer {TOKEN}x"),
        request(authorization=f"Bearer {TOKEN[:-1]}"),
    ],
    ids=["none", "empty", "basic", "no-scheme", "empty-bearer", "wrong", "longer", "shorter"],
)
def test_a_missing_or_wrong_token_is_refused(headers):
    assert code(auth.check_request(headers, "", TOKEN, PORT)) == "unauthorized"


@pytest.mark.parametrize(
    "protocols", [None, "praxora", TOKEN, "praxora, not-the-token", "chat, other"],
    ids=["none", "no-token", "no-praxora", "wrong", "other"],
)
def test_a_missing_or_wrong_token_is_refused_on_a_socket(protocols):
    headers = request() if protocols is None else request(sec_websocket_protocol=protocols)
    assert code(auth.check_socket(headers, "", TOKEN, PORT)) == "unauthorized"


def test_two_tokens_are_not_chosen_between():
    headers = {"host": HOST, "authorization": [f"Bearer {TOKEN}", "Bearer other"]}
    assert code(auth.check_request(headers, "", TOKEN, PORT)) == "unauthorized"


@pytest.mark.parametrize(
    "query",
    [f"token={TOKEN}", f"access_token={TOKEN}", f"t={TOKEN}", "token=anything", f"a=1&b={TOKEN}"],
)
def test_a_token_in_the_query_string_is_refused(query):
    headers = request(authorization=f"Bearer {TOKEN}")
    assert code(auth.check_request(headers, query, TOKEN, PORT)) == "unauthorized"
    socket = request(sec_websocket_protocol=f"praxora, {TOKEN}")
    assert code(auth.check_socket(socket, query, TOKEN, PORT)) == "unauthorized"


@pytest.mark.parametrize(
    "host",
    ["evil.example", f"evil.example:{PORT}", "127.0.0.1", f"127.0.0.1:{PORT + 1}", f"0.0.0.0:{PORT}",
     f"[::1]:{PORT}", f"127.0.0.1.nip.io:{PORT}", ""],
)
def test_another_host_is_refused_on_a_route(host):
    headers = {"host": host, "authorization": f"Bearer {TOKEN}"}
    assert code(auth.check_request(headers, "", TOKEN, PORT)) == "forbidden_origin"


def test_a_missing_or_doubled_host_is_refused():
    no_host = {"authorization": f"Bearer {TOKEN}"}
    assert code(auth.check_request(no_host, "", TOKEN, PORT)) == "forbidden_origin"
    twice = {"host": [HOST, "evil.example"], "authorization": f"Bearer {TOKEN}"}
    assert code(auth.check_request(twice, "", TOKEN, PORT)) == "forbidden_origin"


@pytest.mark.parametrize(
    "origin",
    ["http://evil.example", "null", f"http://127.0.0.1:{PORT + 1}", f"https://127.0.0.1:{PORT}",
     f"http://127.0.0.1:{PORT}.evil.example", f"http://evil.example/?http://127.0.0.1:{PORT}", ""],
)
def test_another_origin_is_refused_on_a_route(origin):
    headers = request(authorization=f"Bearer {TOKEN}", origin=origin)
    assert code(auth.check_request(headers, "", TOKEN, PORT)) == "forbidden_origin"


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "evil.example", "sec-websocket-protocol": f"praxora, {TOKEN}"},
        {"host": HOST, "origin": "http://evil.example", "sec-websocket-protocol": f"praxora, {TOKEN}"},
        {"host": HOST, "origin": "null", "sec-websocket-protocol": f"praxora, {TOKEN}"},
    ],
    ids=["host", "origin", "null-origin"],
)
def test_another_host_or_origin_is_refused_on_a_socket(headers):
    assert code(auth.check_socket(headers, "", TOKEN, PORT)) == "forbidden_origin"


def test_the_origin_is_checked_before_the_token():
    headers = {"host": "evil.example"}
    assert code(auth.check_request(headers, f"token={TOKEN}", TOKEN, PORT)) == "forbidden_origin"
    assert code(auth.check_socket(headers, "", TOKEN, PORT)) == "forbidden_origin"


def test_a_request_without_origin_is_checked_by_the_token():
    assert auth.check_request(request(authorization=f"Bearer {TOKEN}"), "", TOKEN, PORT) is None
    assert code(auth.check_request(request(), "", TOKEN, PORT)) == "unauthorized"
    assert auth.check_socket(request(sec_websocket_protocol=f"praxora, {TOKEN}"), "", TOKEN, PORT) is None
    assert code(auth.check_socket(request(), "", TOKEN, PORT)) == "unauthorized"


@pytest.mark.parametrize("name", ["127.0.0.1", "localhost"])
def test_the_servers_own_names_are_accepted(name):
    headers = {"host": f"{name}:{PORT}", "origin": f"http://{name}:{PORT}"}
    headers["authorization"] = f"Bearer {TOKEN}"
    assert auth.check_request(headers, "", TOKEN, PORT) is None


def test_a_new_token_is_long_and_new_each_time():
    first, second = auth.new_token(), auth.new_token()
    assert first != second
    assert len(first) >= 40
    assert all(ch.isalnum() or ch in "-_" for ch in first)


@pytest.mark.parametrize(
    ("path", "guarded"),
    [("/api", True), ("/api/settings", True), ("//api/settings", True), ("/", False), ("/app.js", False),
     ("/apiary", False)],
)
def test_only_the_api_paths_are_guarded(path, guarded):
    assert auth.guarded(path) is guarded
