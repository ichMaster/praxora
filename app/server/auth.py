"""The launch token and the `Host` and `Origin` check (ARCHITECTURE.md §Contracts, the token rule; D-049).

- **The token** is generated at each launch (`new_token`) and held in memory only. A route takes it from the
  `Authorization: Bearer` header, a socket from its subprotocols, `["praxora", <token>]`. A request without
  it, with a wrong one, or with a token in its query string gets `401 unauthorized`.
- **The `Host` and `Origin` check** comes first: the `Host` must be `127.0.0.1:<port>` or `localhost:<port>`,
  and an `Origin`, when the client sends one, `http://127.0.0.1:<port>` or `http://localhost:<port>`; anything
  else gets `403 forbidden_origin`, the token notwithstanding. A client that sends no `Origin` is checked by
  its token alone.

`check_request` and `check_socket` are pure: plain headers in, the refusal (or None) out. `Guard` applies
them to every `/api/*` request and every socket before any route runs; the static page needs neither.
"""

from __future__ import annotations

import hmac
import secrets
from collections.abc import Iterable, Mapping
from urllib.parse import parse_qsl, unquote_plus

from starlette.types import ASGIApp, Receive, Scope, Send

from app.server.errors import ApiError, error_response

#: The names the server answers to, each with its port.
LOCAL_NAMES = ("127.0.0.1", "localhost")

#: The subprotocol a socket offers beside its token, and the one the server answers with.
SUBPROTOCOL = "praxora"

#: Query parameters that carry a token in other servers' conventions; refused here, whatever their value.
QUERY_NAMES = ("token", "access_token")

Headers = Mapping[str, str | list[str]]


def new_token() -> str:
    """A new launch token: 32 random bytes, URL-safe."""
    return secrets.token_urlsafe(32)


def own_hosts(port: int) -> frozenset[str]:
    return frozenset(f"{name}:{port}" for name in LOCAL_NAMES)


def own_origins(port: int) -> frozenset[str]:
    return frozenset(f"http://{host}" for host in own_hosts(port))


def single(headers: Headers, name: str) -> tuple[str | None, bool]:
    """The header `name` (lower case) and whether it was sent more than once: a second copy of the `Host`,
    the `Origin`, the token or the subprotocols is refused, never chosen between."""
    value = headers.get(name)
    if isinstance(value, list):
        return (value[0] if value else None), len(value) > 1
    return value, False


def same(given: str, token: str) -> bool:
    """Whether `given` is the token, compared in constant time."""
    return hmac.compare_digest(given.encode("utf-8", "replace"), token.encode("utf-8"))


def check_origin(headers: Headers, port: int) -> ApiError | None:
    """`forbidden_origin` unless the `Host` is the server's own address and the `Origin`, if any, its page."""
    host, twice = single(headers, "host")
    if twice or host not in own_hosts(port):
        return ApiError("forbidden_origin", "Praxora answers only at its own address, on 127.0.0.1.")
    origin, twice = single(headers, "origin")
    if twice or (origin is not None and origin not in own_origins(port)):
        return ApiError("forbidden_origin", "Praxora answers only its own page, not another site's.")
    return None


def token_in_query(query: str, token: str) -> bool:
    """Whether the query string carries a token: a parameter named like one, or the token itself."""
    for name, value in parse_qsl(query, keep_blank_values=True):
        if name.lower() in QUERY_NAMES or same(value, token):
            return True
    return bool(token) and token in unquote_plus(query)


def bearer(headers: Headers) -> str | None:
    """The token of the `Authorization: Bearer <token>` header, or None."""
    value, twice = single(headers, "authorization")
    if twice or value is None:
        return None
    scheme, _, given = value.strip().partition(" ")
    return given.strip() if scheme.lower() == "bearer" and given.strip() else None


def offered(headers: Headers) -> list[str]:
    """The subprotocols a socket's handshake offers, in order."""
    value, twice = single(headers, "sec-websocket-protocol")
    if twice or value is None:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def unauthorized(why: str) -> ApiError:
    return ApiError("unauthorized", why)


def check_request(headers: Headers, query: str, token: str, port: int) -> ApiError | None:
    """The refusal of an `/api/*` request, or None when it may go on."""
    refusal = check_origin(headers, port)
    if refusal is not None:
        return refusal
    if token_in_query(query, token):
        return unauthorized("The token goes in the Authorization header, never in the address.")
    given = bearer(headers)
    if given is None:
        return unauthorized("This request carries no token; open Praxora from its window or browser link.")
    if not same(given, token):
        return unauthorized("This request's token is not this launch's; open Praxora from its window again.")
    return None


def check_socket(headers: Headers, query: str, token: str, port: int) -> ApiError | None:
    """The refusal of a socket's handshake, or None when the server may accept it with `SUBPROTOCOL`."""
    refusal = check_origin(headers, port)
    if refusal is not None:
        return refusal
    if token_in_query(query, token):
        return unauthorized("The token goes in the subprotocols, never in the address.")
    protocols = offered(headers)
    if SUBPROTOCOL not in protocols:
        return unauthorized("A socket offers the subprotocols praxora and its token.")
    if not any(same(given, token) for given in protocols if given != SUBPROTOCOL):
        return unauthorized("This socket's token is not this launch's; open Praxora from its window again.")
    return None


def scope_headers(raw: Iterable[tuple[bytes, bytes]]) -> dict[str, str | list[str]]:
    """An ASGI scope's headers by lower-case name; a header sent more than once keeps every value."""
    headers: dict[str, str | list[str]] = {}
    for name, value in raw:
        key = name.decode("latin-1").lower()
        text = value.decode("latin-1")
        if key in headers:
            kept = headers[key]
            headers[key] = [*kept, text] if isinstance(kept, list) else [kept, text]
        else:
            headers[key] = text
    return headers


def guarded(path: str) -> bool:
    """Whether an HTTP path is an `/api/*` route's: those need the token; the static page does not."""
    path = "/" + path.lstrip("/")
    return path == "/api" or path.startswith("/api/")


class Guard:
    """Refuses, before any route runs, an `/api/*` request or a socket from another host or origin, or
    without this launch's token."""

    def __init__(self, app: ASGIApp, *, token: str, port: int) -> None:
        self.app = app
        self.token = token
        self.port = port

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        kind = scope["type"]
        if kind == "http" and guarded(scope.get("path", "")):
            refusal = check_request(self.headers(scope), self.query(scope), self.token, self.port)
            if refusal is not None:
                await error_response(refusal.code, refusal.message)(scope, receive, send)
                return
        elif kind == "websocket":
            refusal = check_socket(self.headers(scope), self.query(scope), self.token, self.port)
            if refusal is not None:
                await send({"type": "websocket.close", "code": 1008})
                return
        await self.app(scope, receive, send)

    @staticmethod
    def headers(scope: Scope) -> dict[str, str | list[str]]:
        return scope_headers(scope.get("headers", []))

    @staticmethod
    def query(scope: Scope) -> str:
        return scope.get("query_string", b"").decode("latin-1")
